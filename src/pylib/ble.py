import abc
import asyncio
import logging
import platform
import time
from abc import ABC
from typing import Callable, Union, Optional, Type, Iterable

from bleak import BleakScanner, BleakClient, BleakGATTCharacteristic, BLEDevice, AdvertisementData, BaseBleakClient

from . import thread_pool
from .thread_pool import executor, TimeUnit, Looper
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



__btClientLooper__: Looper = executor.new_looper(f'BtClient-Looper')

class BleClient(abc.ABC):
    """
    蓝牙客户端
    :param uuid: 操作的UUID
    :param address_or_ble_device: MAC地址或设备
    :param auto_connect: 是否断开后自动连接
    :param timeout: 连接超时
    :param pair: 是否配对
    :param on_connected_callback: (client: BleClient)
    :param on_notify_enable_callback: (client: BleClient)
    :param on_characteristic_changed_callback: (client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray)
    :param on_disconnected_callback: (client: BleClient, auto: bool = False)
    """

    def __init__(self,
                 uuid: OpUuid,
                 address_or_ble_device: Union[BLEDevice, str],
                 *,
                 auto_connect: bool = False,
                 timeout: float = 5.0,#连接超时
                 pair: bool = False,
                 winrt={},
                 backend: Optional[Type[BaseBleakClient]] = None,
                 on_connected_callback=None,
                 on_notify_enable_callback=None,
                 on_characteristic_changed_callback=None,
                 on_disconnected_callback = None,
                 looper: Optional[Looper] = None,
                 **kwargs,
                 ):
        self.address_or_ble_device = address_or_ble_device
        self.uuid = uuid
        self.auto_connect = auto_connect
        self.on_connected_callback = on_connected_callback
        self.on_notify_enable_callback = on_notify_enable_callback
        self.on_characteristic_changed_callback = on_characteristic_changed_callback
        self.on_disconnected_callback = on_disconnected_callback

        self.__auto_disconnected__ = False
        self.client: BleakClient = None
        self.__future__: executor.ScheduledFuture = None
        self.looper: Looper = __btClientLooper__ if looper is None else looper
        pass

        def __new_client__():
            log.info(f"address_or_ble_device: {address_or_ble_device}"
                     f", uuid: {uuid}"
                     f", timeout: {timeout}"
                     f", pair: {pair}"
                     f", winrt: {winrt}"
                     f", backend: {backend}")
            return self.new_client(address_or_ble_device=self.address_or_ble_device,
                                   services=[uuid.service],
                                   timeout=timeout,
                                   pair=pair,
                                   winrt=winrt,
                                   backend=backend,
                                   **kwargs,
                                   )
        self.__new_client__ = __new_client__
        # self.client: BleakClient = __new_client__()
        ...

    def new_client(self,
                   address_or_ble_device: Union[BLEDevice, str],
                   services: Optional[Iterable[str]] = None,
                   *,
                   timeout: float = 10.0,
                   pair: bool = False,
                   winrt={},
                   backend: Optional[Type[BaseBleakClient]] = None,
                   **kwargs):
        return BleakClient(address_or_ble_device=address_or_ble_device,
                           services=services,
                           timeout=timeout,
                           pair=pair,
                           disconnected_callback=self.__disconnected_callback__,
                           winrt=winrt,
                           backend=backend,
                           **kwargs,
                           )

    def __log_exception__(self, e: Exception):
        log.exception(e)

    def __on_connected__(self):
        utils.try_catch(self.on_connected, self.__log_exception__)
        if self.on_connected_callback: utils.try_catch(self.on_connected_callback, self.__log_exception__, client=self)

    def __on_notify_enable__(self):
        utils.try_catch(self.on_notify_enable, self.__log_exception__)
        if self.on_notify_enable_callback: utils.try_catch(self.on_notify_enable_callback, self.__log_exception__, client=self)

    def __notification_handler__(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        utils.try_catch(self.on_characteristic_changed, self.__log_exception__, characteristic=characteristic, value=value)
        if self.on_characteristic_changed_callback:
            utils.try_catch(self.on_characteristic_changed_callback, self.__log_exception__, client=self, characteristic=characteristic, value=value)

    def __disconnected_callback__(self, client: BleakClient):
        self.__auto_disconnected__ = True
        if not self.auto_connect: self.__connecting_thread__ = None #中止连接的循环
        utils.try_catch(self.on_disconnected, self.__log_exception__, auto=True)
        if self.on_disconnected_callback: utils.try_catch(self.on_disconnected_callback, self.__log_exception__, client=self, auto=True)

    @property
    def is_connected(self):
        return self.client and self.client.is_connected

    @property
    def device_address(self) -> str:
        """ 设备MAC地址 """
        return self.client.address if self.client else None

    @property
    def device_name(self) -> str:
        """ 设备名 """
        return self.client.name if self.client else None

    @property
    def mtu_size(self) -> int:
        return self.client.mtu_size if self.client else None

    async def __connect__(self):
        if self.is_connected: return
        at = dateutils.now()
        try:
            await self.client.connect()
        except Exception as e:
            log.error(f"连接超时, 耗时 -->: {dateutils.now() - at}")
            raise e
        result = self.is_connected
        if result:
            self.__on_connected__()
            for i in range(10):
                try:
                    await self.enable_notify(notification=True)  # 通知
                    self.__on_notify_enable__()
                    break
                except Exception as e:
                    log.exception(e)
        ...

    def connect(self, device: BLEDevice = None, auto_connect: bool = None, **kwargs) -> bool:
        """ 连接 """
        if self.is_connected:
            if device:
                if device.address.lower() == self.device_address.lower(): return True
                else: raise Exception(f"当前客户端已连接设备【{self.device_address}】，请先断开后再连接【{device.address}】")
            return True
        if device is not None: self.address_or_ble_device = device
        if auto_connect is not None: self.auto_connect = auto_connect

        async def local_run():
            try:
                if self.is_connected:
                    return
                if self.__auto_disconnected__ or not self.client:
                    self.client = self.__new_client__()
                await self.__connect__()
            except Exception as e:
                # log.warn(f"connect error: [{self.address_or_ble_device}], {e}")
                log.warn("----------------------------------------------------------")
                log.exception(e)
                log.error(f"address_or_ble_device -->: {self.address_or_ble_device}")
                log.warn("----------------------------------------------------------")
                if self.client: self.looper.run(self.client.disconnect())
                self.client = self.__new_client__()
                # log.exception(e)
            if not self.auto_connect and self.__future__:
                self.__future__.cancel()
                self.__future__ = None
            ...
        if self.__future__ is None:
            self.__future__ = executor.schedule_at_fixed_rate(lambda: self.looper.run(local_run()), initial_delay=0, period=0, unit=TimeUnit.second)
        return True

    def disconnect(self) -> bool:
        """ 断开 """
        if self.__future__:
            self.__future__.cancel(True)
            self.__future__ = None
        if not self.is_connected: return True
        try:
            if self.client: self.looper.run(self.client.disconnect())
            self.__auto_disconnected__ = False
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
        for bgs in self.client.services:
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
        if log.isEnabledFor(logging.DEBUG): log.debug(f"[{self.device_address}] write, {characteristic}, data[{len(data)}]")
        return await self.client.write_gatt_char(char_specifier=characteristic, data=data, response=True)

    async def write_no_response(self, data: list[int] | bytearray | bytes, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.write
        if log.isEnabledFor(logging.DEBUG): log.debug(f"[{self.device_address}] write_no_response, {characteristic}, data[{len(data)}]")
        await self.client.write_gatt_char(char_specifier=characteristic, data=data, response=False)
        return True

    async def read(self, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.read
        if log.isEnabledFor(logging.DEBUG): log.debug(f"[{self.device_address}] read, {characteristic}")
        return await self.client.read_gatt_char(char_specifier=characteristic)

    async def enable_notify(self, characteristic: str = None, notification: bool = True):
        characteristic = characteristic if characteristic else self.uuid.notify
        if log.isEnabledFor(logging.DEBUG): log.debug(f"[{self.device_address}] enable_notify, {characteristic}")
        if notification:
            return await self.client.start_notify(char_specifier=characteristic,
                                                  callback=self.__notification_handler__)  # 开启通知
        else:
            return await self.client.stop_notify(char_specifier=characteristic)  # 停止通知

    def on_connected(self):
        """ 已连接 """
        if log.isEnabledFor(logging.DEBUG): log.debug(f"{self.device_address}, on_connected")
        ...

    def on_notify_enable(self):
        """ 开启通知 """
        if log.isEnabledFor(logging.DEBUG): log.debug(f"{self.device_address}, on_connected")
        ...

    def on_characteristic_changed(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        """
        接收到蓝牙数据
        :param characteristic: 特征对象
        :param value: 接收的字节数组
        """
        if log.isEnabledFor(logging.DEBUG): log.debug(f"{self.device_address}, on_characteristic_changed, ch_uuid: {characteristic.uuid}, value[{len(value)}]")
        ...

    def on_disconnected(self, auto=False):
        """
        断开连接
        :param auto: 是否为自动断开
        """
        if log.isEnabledFor(logging.DEBUG): log.debug(f"{self.device_address}, on_disconnected, auto: {auto}")
        ...


__btScannLooper__: Looper = executor.new_looper(f'BtScanner-Looper')

class BleScanner:
    """
    蓝牙扫描
    :param on_scan: 扫描打设备 callback(devices: list[(BLEDevice, AdvertisementData)])
    :param on_error: 出现错误 callback(err: Exception)
    :param on_cancel: 取消扫描 callback(auto: bool), auto为是否自动停止
    :param name_filers: 名称过滤
    :param mac_filters: MAC地址过滤
    :param interval: 扫描间隔
    :param timeout: 每次扫描超时时长
    :param scan_duration: 扫描持续时间，<=0为不自动结束
    """
    def __init__(self,
                 on_scan: Callable[[(BLEDevice, AdvertisementData)], None],
                 on_error: Callable[[Exception], None],
                 on_cancel: Callable[[bool], None],
                 name_filers: list[str] = None,
                 mac_filters: list[str] = None,
                 timeout = 2.0,
                 interval: int = 2,
                 scan_duration = -1,
                 looper: Looper = None
                 ):
        self.name_filers = name_filers
        self.mac_filters = mac_filters
        self.on_scan = on_scan
        self.on_error = on_error
        self.on_cancel = on_cancel
        self.timeout = timeout
        self.interval = interval
        self.scan_duration = scan_duration

        self.looper: Looper = __btScannLooper__ if looper is None else looper
        self.__job__: thread_pool.ScheduledFuture[object] = None
        self.__running__ = False
        ...

    __nextId__ = 0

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

    def __cancel__(self, auto=False):
        if self.__job__:
            self.__job__.cancel(True)
            self.__job__ = None
        if self.__running__:
            self.__running__ = False
            utils.try_catch(self.on_cancel, auto=auto)

    def start(self):
        if self.__running__:
            return

        start_at = dateutils.now()
        self.__running__ = True

        def __scan__():
            if self.__running__:
                if 0 < self.scan_duration <= dateutils.now() - start_at:
                    self.__cancel__(auto=True)
                else:
                    self.looper.run(self.__run__())  # 扫描
            else:
                self.__cancel__(auto=False)

        self.__job__ = executor.schedule_at_fixed_rate(__scan__, initial_delay=0, period=self.interval, unit=TimeUnit.second)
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
        devices: dict[str:(BLEDevice, AdvertisementData)] = await BleakScanner().discover(timeout=timeout,
                                                                                          return_adv=True)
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
