import asyncio
import platform
import threading
import time
from abc import ABC
from typing import Callable, Union, Optional, Type

from bleak import BleakScanner, BleakClient, BleakGATTCharacteristic, BLEDevice, AdvertisementData, BaseBleakClient

from . import looper
from .core import utils, dateutils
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
                 auto_connect: bool = False,
                 timeout: float = 10.0,
                 pair: bool = False,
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
        :param timeout: 连接超时
        :param pair: 是否配对
        :param auto_connect: 是否断开后自动连接
        :param on_connected_callback: (client: BleClient)
        :param on_characteristic_changed_callback: (client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray)
        :param on_disconnected_callback: (client: BleClient, auto: bool = False)
        """

        super().__init__(address_or_ble_device=address_or_ble_device,
                         services=[uuid.service],
                         timeout=timeout,
                         pair=pair,
                         disconnected_callback=self.__disconnected_callback,
                         winrt=winrt,
                         backend=backend,
                         **kwargs,
                         )
        self.uuid = uuid
        self.auto_connect = auto_connect
        if on_connected_callback: self.on_connected_callback = on_connected_callback
        if on_characteristic_changed_callback: self.on_characteristic_changed_callback = on_characteristic_changed_callback
        if on_disconnected_callback: self.on_disconnected_callback = on_disconnected_callback

        self.__services__ = [uuid.service]


        def initializer(device: BLEDevice):
            from bleak import get_platform_client_backend_type
            from bleak import normalize_uuid_str
            import functools

            PlatformBleakClient = (
                get_platform_client_backend_type() if backend is None else backend
            )

            self._backend = PlatformBleakClient(
                device,
                disconnected_callback=(
                    None
                    if self.__disconnected_callback is None
                    else functools.partial(self.__disconnected_callback, self)
                ),
                services=(
                    None if self.__services__ is None else set(map(normalize_uuid_str, self.__services__))
                ),
                timeout=timeout,
                winrt=winrt,
                **kwargs,
            )

        self.__initializer__ = initializer
        self.__connecting_thread__: threading.Thread = None #当前正在连接中的线程
        self.__auto_disconnected__ = False
        ...

    def __notification_handler(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        try:
            self.on_characteristic_changed(characteristic=characteristic, value=value)
            if self.on_characteristic_changed_callback:
                self.on_characteristic_changed_callback(client=self, characteristic=characteristic, value=value)
        except Exception as e:
            log.exception(e)

    def __disconnected_callback(self, client: BleakClient):
        try:
            self.__auto_disconnected__ = True
            self.on_disconnected(auto=True)
            if self.on_disconnected_callback:
                self.on_disconnected_callback(client=self, auto=True)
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

    async def __connect__(self, **kwargs):
        if self.is_connected:
            return True
        await super().connect(**kwargs)
        result = self.is_connected
        if result:
            try:
                self.on_connected()
                if self._backend.__class__.__name__ == "BleakClientBlueZDBus":
                    await self._backend._acquire_mtu()
            except Exception as e:
                log.exception(e)
            for i in range(10):
                try:
                    await self.enable_notify(notification=True)  # 通知
                    break
                except Exception as e:
                    log.exception(e)
                except OSError as e:
                    self.__initializer__(device=self._backend.device)
        return result

    async def connect(self, device: BLEDevice = None, auto_connect: bool = None, **kwargs) -> bool:
        """ 连接 """
        if self.is_connected:
            if not device and device.address.lower() == self.address.lower():
                raise Exception(f"当前客户端已连接设备【{self.address}】，请先断开后再连接【{device.address}】")
            return True
        if device is not None:
            self._backend.address = device.address
            # self._backend.name = device.name

        if auto_connect is not None:
            self.auto_connect = auto_connect

        def local_run():
            async def async_run():
                while self.__connecting_thread__ is None:
                    await asyncio.sleep(0.001) #等待1毫秒
                while self.__connecting_thread__ is not None:
                    try:
                        if self.is_connected:
                            await asyncio.sleep(5)
                            continue

                        try:
                            if self.__auto_disconnected__:
                                self.__initializer__()
                                ...
                        except Exception as e:
                            ...
                        await self.__connect__()
                    except Exception as e:
                        log.exception(e)
                        await asyncio.sleep(5)
                self.__connecting_thread__ = None
            looper.asyncio_run(async_run)
            ...
        self.__connecting_thread__ = looper.start_thread(target=local_run, daemon=True)
        return True

    async def disconnect(self, **kwargs) -> bool:
        """ 断开 """
        self.__connecting_thread__ = None
        self.__auto_disconnected__ = False
        if not self.is_connected:
            return True
        await super().disconnect()
        try:
            self.on_disconnected(auto=False)
        except Exception as e:
            log.exception(e)
        return True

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


class BleScanner(object):
    """
    蓝牙扫描
    :param on_scan: 扫描打设备 callback(devices: list[(BLEDevice, AdvertisementData)])
    :param on_error: 出现错误 callback(err: Exception)
    :param on_cancel: 取消扫描 callback(auto: bool), auto为是否自动停止
    :param name_filers: 名称过滤
    :param mac_filters: MAC地址过滤
    :param timeout: 每次扫描超时时长
    :param scan_duration: 扫描持续时间，-1为不自动结束
    """

    __nextId__ = 0

    def __init__(self,
                 on_scan: Callable[[(BLEDevice, AdvertisementData)], None],
                 on_error: Callable[[Exception], None],
                 on_cancel: Callable[[bool], None],
                 name_filers: list[str] = None,
                 mac_filters: list[str] = None,
                 timeout = 2.0,
                 scan_duration = -1,
                 ):
        self.name_filers = name_filers
        self.mac_filters = mac_filters
        self.on_scan = on_scan
        self.on_error = on_error
        self.on_cancel = on_cancel
        self.timeout = timeout
        self.scan_duration = scan_duration

        self.__running__ = False
        self.__job__ = None
        ...

    @staticmethod
    def __next_id__():
        BleScanner.__nextId__ = BleScanner.__nextId__ + 1
        return BleScanner.__nextId__

    async def __run__(self):
        try:
            devices: list[(BLEDevice, AdvertisementData)] = await bt_scan(timeout=self.timeout)
            new_devices = []
            for value in devices:
                device: BLEDevice = value[0]
                # adv: AdvertisementData = value[1]
                filter1 = True
                filter2 = True
                if self.name_filers is not None and len(self.name_filers) > 0:
                    filter1 = False
                    for nf in self.name_filers:
                        if device.name and nf in device.name:
                            filter1 = True
                            break
                if self.mac_filters is not None and len(self.mac_filters) > 0:
                    filter2 = False
                    for mf in self.mac_filters:
                        if device.address.lower() == mf.lower():
                            filter2 = True
                            break
                if filter1 and filter2:
                    new_devices.append(value)
            if len(new_devices) > 0:
                self.on_scan(new_devices)
        except Exception as e:
            if self.on_error:
                self.on_error(e)
            else:
                log.exception(e)
            ...

    def __cancel__(self, auto = False):
        if self.__job__:
            looper.cancel_job(self.__job__)
        if self.__running__:
            self.__running__ = False
            utils.exec_fun(self.on_cancel, None, auto)

    def start(self):
        if self.__running__:
            return

        start_at = dateutils.now()
        self.__running__ = True
        def __scan__():
            if self.__running__:
                if 0 < self.scan_duration <= dateutils.now() - start_at:
                    self.__cancel__(auto = True)
                else:
                    asyncio.run(self.__run__())#扫描
            else:
                self.__cancel__(auto = False)
        self.__job__ = looper.every(interval=1, unit=looper.Unit.second, job=__scan__)
        ...

    def stop(self):
        self.__cancel__(auto=False)
        ...


async def bt_scan(timeout=2.0) -> list[(BLEDevice, AdvertisementData)]:
    """
    开始扫描蓝牙
    :param timeout: 超时时长(秒)
    :return: 返回扫描到的设备
    :raise: Exception("蓝牙不可用")
    """
    try:
        devices: dict[str:(BLEDevice, AdvertisementData)] = await BleakScanner().discover(timeout=timeout, return_adv=True)
        return [(devices[mac][0], devices[mac][1]) for mac in devices]
    except OSError as e:
        raise Exception(f"bt scan error: {e.strerror}")


UUID_COLLECTOR = OpUuid(
    service="6e400001-b5a3-f393-e0a9-e50e24dcca9e",
    read="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
    write="6e400002-b5a3-f393-e0a9-e50e24dcca9e",
    notify="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
)
""" 采集器UUID """
