import asyncio
import platform
import time
from abc import ABC
from typing import Union, Optional, Type

from bleak import BleakScanner, BleakClient, BleakGATTCharacteristic, BLEDevice, AdvertisementData, BaseBleakClient

from .logger import get_logger

log = get_logger()


def is_bt_enabled() -> bool:
    """
    蓝牙是否已开启
    :return:
    """
    sys_name = platform.system().lower()
    if sys_name == 'windows':
        try:
            import subprocess
            result = subprocess.run(args=["powershell", "-Command", "(Get-Service -Name bthserv).Status"],
                                    capture_output=True,
                                    text=True)
            if "Running" in result.stdout:
                return True
            else:
                return False
        except Exception as e:
            return False
    elif sys_name == 'linux':
        import subprocess
        try:
            result = subprocess.run(["hciconfig", "hci0"], capture_output=True, text=True)
            return "UP" in result.stdout
        except Exception as e:
            return False
    elif sys_name == 'darwin':
        import subprocess
        try:
            result = subprocess.run(["blueutil", "--power"], capture_output=True, text=True)
            return "1" in result.stdout
        except Exception as e:
            return False
    else:
        raise Exception("不支持的系统")




def start_scan(handle=None):
    """
    开启扫描
    :param handle(device: BLEDevice, adv: AdvertisementData): 处理数据
    :return:
    """
    async def run():
        """
        扫描蓝牙设备
        """
        devices: dict[str:(BLEDevice, AdvertisementData)] = await BleakScanner.discover(timeout=2.0, return_adv=True)
        for mac in devices:
            value = devices[mac]
            device: BLEDevice = value[0]
            adv: AdvertisementData = value[1]
            if handle:
                handle(device, adv)
            else:
                log.debug(f"found device: [{device.address}, {device.name}], {adv}")

    while True:
        asyncio.get_event_loop().run_until_complete(run())
        time.sleep(0.5)


class OpUuid(ABC):
    def __init__(self, service: str = None, read: str = None, write: str = None, notify: str = None):
        """
        初始化
        :param service: 服务UUID
        :param read: 读取的UUID
        :param write: 写入的UUID
        :param notify: 通知的UUID
        """
        self.service = service
        self.read = read
        self.write = write
        self.notify = notify


class BleClient(BleakClient):
    """
    蓝牙客户端
    """
    def __init__(self,
                 uuid: OpUuid,
                 address_or_ble_device: Union[BLEDevice, str],
                 *,
                 timeout: float = 10.0,
                 winrt={},
                 on_connected_callback=None,
                 on_characteristic_changed_callback=None,
                 on_disconnected_callback=None,
                 backend: Optional[Type[BaseBleakClient]] = None,
                 **kwargs,
                 ):
        """
        蓝牙客户端
        :param uuid: 操作的UUID
        :param address: MAC地址
        :param device_id: 设备ID
        :param device_name: 设备名称
        :param device_type: 设备类型
        :param on_connected_callback: (client: BleClient)
        :param on_characteristic_changed_callback: (client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray)
        :param on_disconnected_callback: (client: BleClient, auto: bool = False)
        """

        super().__init__(address_or_ble_device=address_or_ble_device,
                         services=[uuid.service],
                         timeout=timeout,
                         disconnected_callback=self.__disconnected_callback,
                         winrt=winrt,
                         backend=backend,
                         **kwargs,
                         )
        self.uuid = uuid
        self.on_connected_callback = on_connected_callback
        self.on_characteristic_changed_callback = on_characteristic_changed_callback
        self.on_disconnected_callback = on_disconnected_callback

    def __notification_handler(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        self.on_characteristic_changed(characteristic=characteristic, value=value)
        if self.on_characteristic_changed_callback:
            self.on_characteristic_changed(client=self, characteristic=characteristic, value=value)

    def __disconnected_callback(self, client: BleakClient):
        try:
            self.on_disconnected(auto=True)
            if self.on_disconnected_callback:
                self.on_disconnected_callback(cleint=self, auto=True)
        except Exception as e:
            log.exception(e)
        ...

    def on_connected(self):
        log.debug(f"{self.address}, on_connected")
        ...

    def on_characteristic_changed(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        log.debug(f"{self.address}, on_characteristic_changed, ch_uuid: {characteristic.uuid}, value[{len(value)}]")
        ...

    def on_disconnected(self, auto=False):
        """
        断开连接
        :param auto: 是否为自动断开
        """
        log.debug(f"{self.address}, on_disconnected, auto: {auto}")
        ...

    async def connect(self, **kwargs) -> bool:
        """ 连接 """
        if self.is_connected:
            return True
        v = await super().connect()
        if v:
            try:
                self.on_connected()
                if self._backend.__class__.__name__ == "BleakClientBlueZDBus":
                    await self._backend._acquire_mtu()
            except Exception as e:
                log.exception(e)
            try:
                await self.enable_notify(notification=True)  # 通知
            except Exception as e:
                log.exception(e)
        return v

    async def disconnect(self, **kwargs) -> bool:
        """ 断开 """
        v = await super().disconnect()
        try:
            if v:
                self.on_disconnected(auto=False)
        except Exception as e:
            log.exception(e)
        return v

    def get_service(self, service: str = None):
        """
        获取服务对象
        :param service: 服务UUID
        :return: 返回服务对象
        """
        if not service:
            raise Exception("service 不能为空!")
        for bgs in self.services:
            if bgs.uuid == service:
                return bgs
        return None

    def get_characteristics(self, service: str = None):
        """
        获取服务的所有特征对象
        :param service: 服务UUID
        :return: 返回特征对象集合
        """
        service = service if service else self.uuid.service
        bgs = self.get_service(service)
        return bgs.characteristics if bgs else None

    def get_characteristic(self, service: str = None, characteristic: str = None):
        """
        获取特征对象
        :param service: 服务UUID
        :param characteristic: 特征UUID
        :return: 返回特征对象
        """
        bgs = self.get_service(service)
        for bgc in bgs.characteristics:
            if bgc.uuid == characteristic:
                return bgc
        return None

    async def write(self, data: list[int] | bytearray | bytes, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.write
        log.debug(f"[{self.address}] write, {characteristic}, data[{len(data)}]")
        return await self.write_gatt_char(char_specifier=characteristic, data=data, response=True)

    async def write_no_response(self, data: list[int] | bytearray | bytes, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.write
        log.debug(f"[{self.address}] write_no_response, {characteristic}, data[{len(data)}]")
        await self.write_gatt_char(char_specifier=characteristic, data=data, response=False)
        return True

    async def read(self, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.read
        log.debug(f"[{self.address}] read, {characteristic}")
        return await self.read_gatt_char(char_specifier=characteristic)

    async def enable_notify(self, characteristic: str = None, notification: bool = True):
        characteristic = characteristic if characteristic else self.uuid.notify
        log.debug(f"[{self.address}] enable_notify, {characteristic}")
        if notification:
            return await self.start_notify(char_specifier=characteristic, callback=self.__notification_handler)  # 开启通知
        else:
            return await self.stop_notify(char_specifier=characteristic)  # 停止通知


UUID_COLLECTOR = OpUuid(
    service="6e400001-b5a3-f393-e0a9-e50e24dcca9e",
    read="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
    write="6e400002-b5a3-f393-e0a9-e50e24dcca9e",
    notify="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
)
""" 采集器UUID """
