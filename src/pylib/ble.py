from __future__ import annotations

import abc
import logging
from typing import Callable, Union, Optional, Iterable, Any, Type, TypeVar

from bleak import (
    BLEDevice,
    AdvertisementData,
    BleakScanner,
    BleakClient,
    WinRTClientArgs,
    BaseBleakClient,
    BleakGATTCharacteristic,
)

from . import logger, looper, utils, dateutils, binary

log = logger.get_logger()


def is_debug():
    return log.isEnabledFor(logging.DEBUG)


async def bt_scan(timeout=2.0) -> list[(BLEDevice, AdvertisementData)]:
    """
    开始扫描蓝牙
    :param timeout: 超时时长(秒)
    :return: 返回扫描到的设备
    :raise: Exception("蓝牙不可用")
    """
    try:
        devices = await BleakScanner().discover(timeout=timeout, return_adv=True)
        return [(devices[mac][0], devices[mac][1]) for mac in devices]
    except OSError as e:
        raise Exception(f"bt scan error: {e.strerror}")


__bt_scan_looper__: looper.Looper = looper.Looper("BtScanLooper")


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

    def __init__(
        self,
        on_scan: Callable[[(BLEDevice, AdvertisementData)], None],
        on_error: Callable[[Exception], None],
        on_cancel: Callable[[bool], None],
        name_filers: list[str] = None,
        mac_filters: list[str] = None,
        timeout=2.0,
        interval: int = 2,
        scan_duration=-1,
        my_looper: looper.Looper = None,
    ):
        self.name_filers = name_filers
        self.mac_filters = mac_filters
        self.on_scan = on_scan
        self.on_error = on_error
        self.on_cancel = on_cancel
        self.timeout = timeout
        self.interval = interval
        self.scan_duration = scan_duration

        self.my_looper = my_looper or __bt_scan_looper__
        self.in_loop = __bt_scan_looper__.run
        self.__job__: looper.ScheduledFuture[object] = None
        self.__running__ = False
        ...

    async def __run__(self):
        try:
            values = await bt_scan(timeout=self.timeout)
            new_devices = []
            for value in values:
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

    @property
    def is_scanning(self):
        return self.__running__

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
                    self.in_loop(self.__run__())  # 扫描
            else:
                self.__cancel__(auto=False)

        self.__job__ = looper.executor.schedule_at_fixed_rate(
            __scan__,
            initial_delay=0,
            period=self.interval,
            unit=looper.TimeUnit.SECONDS,
        )
        ...

    def stop(self):
        self.__cancel__(auto=False)
        ...


###########################################################################################################
###########################################################################################################
###########################################################################################################


class OpUuid(object):
    def __init__(
        self,
        service: str = None,
        read: str = None,
        write: str = None,
        notify: str = None,
    ):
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
        pass


__bt_client_looper__: looper.Looper = looper.Looper(name="BtClientLooper", daemon=True)

L = TypeVar(
    "L", bound="BleClientListener"
)  # 定义一个类型变量T，绑定到类A（或它的子类）
BC = TypeVar("BC", bound="BleClient")  # 定义一个类型变量T，绑定到类A（或它的子类）


class BleClientListener(abc.ABC):

    def __init__(
        self,
        on_connected=None,
        on_notify_enable=None,
        on_characteristic_changed=None,
        on_disconnected=None,
    ):
        if on_connected:
            self.on_connected = on_connected
        if on_notify_enable:
            self.on_notify_enable = on_notify_enable
        if on_characteristic_changed:
            self.on_characteristic_changed = on_characteristic_changed
        if on_disconnected:
            self.on_disconnected = on_disconnected
        ...

    def on_connected(self, client: BC): ...

    def on_notify_enable(self, client: BC): ...

    def on_characteristic_changed(
        self, client: BC, characteristic: BleakGATTCharacteristic, value: bytearray
    ): ...

    def on_disconnected(self, client: BC, auto: bool = False): ...


class BleClient(object):
    """
    创建蓝牙客户端
    :param address_or_ble_device: BLEDevice or str
    :param uuid: OpUuid
    :param timeout: 连接超时时长，不宜太短，否则很容易失败
    :param auto_reconnect: 是否自动重连
    :param reconnect_interval: 自动重连间隔
    :param pair: 是否配置
    :param winrt:
    :param backend: 后台真正的客户端
    :param listener: 监听
    :param looper: 线程循环
    :param kwargs:
    """

    def __init__(
        self,
        address_or_ble_device: Optional[Union[BLEDevice, str]],
        uuid: OpUuid,
        *,
        timeout: float = 5.0,
        auto_reconnect: bool = False,
        reconnect_interval: float = 30.0,
        pair: bool = False,
        winrt: WinRTClientArgs = {},
        backend: Optional[type[BaseBleakClient]] = None,
        listener: Optional[L] = None,
        my_looper: looper.Looper = None,
        **kwargs: Any,
    ) -> None:
        self.address_or_ble_device = address_or_ble_device
        self.uuid = uuid
        self.auto_reconnect = auto_reconnect
        self.reconnect_interval = reconnect_interval
        self.listener = listener
        self.client: BleakClient = None

        self.my_looper = my_looper or __bt_client_looper__
        self.in_loop = __bt_client_looper__.run
        self.__future__: looper.ScheduledFuture[object] = None
        self.__trying__: bool = False

        def new_client():
            return self.new_client(
                address_or_ble_device=self.address_or_ble_device,
                services=[uuid.service],
                timeout=timeout,
                pair=pair,
                winrt=winrt,
                backend=backend,
                **kwargs,
            )

        self.__new_client__ = new_client
        pass

    def new_client(
        self,
        address_or_ble_device: Union[BLEDevice, str],
        services: Optional[Iterable[str]] = None,
        *,
        timeout: float = 10.0,
        pair: bool = False,
        winrt={},
        backend: Optional[Type[BaseBleakClient]] = None,
        **kwargs,
    ):
        return BleakClient(
            address_or_ble_device=address_or_ble_device,
            services=services,
            timeout=timeout,
            pair=pair,
            disconnected_callback=self.__disconnected_callback__,
            winrt=winrt,
            backend=backend,
            **kwargs,
        )

    def __log_exp__(self, e: Exception):
        log.exception(e)

    def __on_connected__(self):
        utils.try_catch(self.on_connected, self.__log_exp__)
        if self.listener:
            utils.try_catch(self.listener.on_connected, self.__log_exp__, client=self)

    def __on_notify_enable__(self):
        utils.try_catch(self.on_notify_enable, self.__log_exp__)
        if self.listener:
            utils.try_catch(
                self.listener.on_notify_enable, self.__log_exp__, client=self
            )

    def __notification_handler__(
        self, characteristic: BleakGATTCharacteristic, value: bytearray
    ):
        utils.try_catch(
            self.on_characteristic_changed,
            self.__log_exp__,
            characteristic=characteristic,
            value=value,
        )
        if self.listener:
            utils.try_catch(
                self.listener.on_characteristic_changed,
                self.__log_exp__,
                client=self,
                characteristic=characteristic,
                value=value,
            )

    def __disconnected_callback__(self, client: BleakClient):
        self.__auto_disconnected__ = True
        if not self.auto_reconnect:
            self.__connecting_thread__ = None  # 中止连接的循环
        utils.try_catch(self.on_disconnected, self.__log_exp__, auto=True)
        if self.listener:
            utils.try_catch(
                self.listener.on_disconnected, self.__log_exp__, client=self, auto=True
            )
        self.client = None  # 断开后重置此值

    @property
    def is_connected(self):
        return self.client and self.client.is_connected

    @property
    def device_address(self) -> str:
        """设备MAC地址"""
        return self.client.address if self.client else None

    @property
    def device_name(self) -> str:
        """设备名"""
        return self.client.name if self.client else None

    @property
    def mtu_size(self) -> int:
        return self.client.mtu_size if self.client else None

    async def __connect__(self):
        """连接"""
        if self.is_connected or self.__trying__:
            return True
        try:
            self.__trying__ = True
            await self.client.connect()
            result = self.is_connected
            if result:
                self.__on_connected__()
                try:
                    await self.enable_notify(notification=True)  # 通知
                except Exception as e:
                    log.warning("OSError: %s", e)
                    utils.try_catch(
                        lambda: self.in_loop(self.client.disconnect()), throw=False
                    )
                    self.client = self.__new_client__()
                    return False
                self.__on_notify_enable__()
        except Exception as e:
            self.__log_exp__(e)
        finally:
            self.__trying__ = False
        return False

    def connect(
        self,
        device: BLEDevice = None,
        auto_reconnect: bool = None,
        reconnect_interval: float = 20.0,
        **kwargs,
    ) -> None:
        """连接"""
        if self.is_connected:
            if device:
                if device.address.lower() == self.device_address.lower():
                    return None
                else:
                    raise Exception(
                        f"当前客户端已连接设备【{self.device_address}】，请先断开后再连接【{device.address}】"
                    )
            return None
        if self.auto_reconnect and self.address_or_ble_device == device:
            return None
        if device is not None:
            self.address_or_ble_device = device
        if auto_reconnect is not None:
            self.auto_reconnect = auto_reconnect

        def connect_now():
            if self.client is None:
                self.client = self.__new_client__()
            else:
                utils.try_catch(lambda: self.in_loop(self.client.disconnect()))
            self.in_loop(self.__connect__())  # 连接
            pass

        if self.auto_reconnect and self.__future__ is None:

            def __auto_connect__():
                if self.auto_reconnect:
                    if self.is_connected:
                        return
                    utils.try_catch(connect_now, throw=False)
                else:
                    self.__cancel_future__()
                pass

            self.__future__ = looper.executor.schedule_at_fixed_rate(
                __auto_connect__,
                0,
                self.reconnect_interval,
                looper.TimeUnit.SECONDS,
            )
        else:
            connect_now()
        pass

    def __cancel_future__(self):
        if self.__future__:
            self.__future__.cancel(True)
            self.__future__ = None

    def disconnect(self) -> None:
        """断开"""
        self.__cancel_future__()
        if not self.is_connected:
            return None
        try:
            if self.client:
                self.in_loop(self.client.disconnect())
            self.on_disconnected(auto=False)
        except Exception as e:
            self.__log_exp__(e)
        pass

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

    async def write(
        self, data: list[int] | bytearray | bytes, characteristic: str = None
    ):
        characteristic = characteristic if characteristic else self.uuid.write
        if is_debug():
            log.debug(
                f"[{self.device_address}] write, {characteristic}, data[{len(data)}]"
            )
        data = binary.as_buffer(data)
        return await self.client.write_gatt_char(
            char_specifier=characteristic, data=data, response=True
        )

    async def write_no_response(
        self, data: list[int] | bytearray | bytes, characteristic: str = None
    ):
        characteristic = characteristic if characteristic else self.uuid.write
        if is_debug():
            log.debug(
                f"[{self.device_address}] write_no_response, {characteristic}, data[{len(data)}]"
            )
        data = binary.as_buffer(data)
        return await self.client.write_gatt_char(
            char_specifier=characteristic, data=data, response=False
        )

    async def read(self, characteristic: str = None):
        characteristic = characteristic if characteristic else self.uuid.read
        if is_debug():
            log.debug(f"[{self.device_address}] read, {characteristic}")
        return await self.client.read_gatt_char(char_specifier=characteristic)

    async def enable_notify(
        self, characteristic: str = None, notification: bool = True
    ):
        characteristic = characteristic if characteristic else self.uuid.notify
        if is_debug():
            log.debug(f"[{self.device_address}] enable_notify, {characteristic}")
        if notification:
            return await self.client.start_notify(
                char_specifier=characteristic, callback=self.__notification_handler__
            )  # 开启通知
        else:
            # 停止通知
            return await self.client.stop_notify(char_specifier=characteristic)

    def send(self, cmd: bytes | bytearray | list[int], uuid: str = None):
        """
        发送指令
        :param cmd: 指令
        :return: 返回future
        """
        return self.in_loop(self.write_no_response(cmd, characteristic=uuid))

    def on_connected(self):
        """已连接"""
        if is_debug():
            log.debug(f"{self.device_address}, on_connected")
        ...

    def on_notify_enable(self):
        """开启通知"""
        if is_debug():
            log.debug(f"{self.device_address}, on_connected")
        ...

    def on_characteristic_changed(
        self, characteristic: BleakGATTCharacteristic, value: bytearray
    ):
        """
        接收到蓝牙数据
        :param characteristic: 特征对象
        :param value: 接收的字节数组
        """
        if is_debug():
            log.debug(
                f"{self.device_address}, on_characteristic_changed, ch_uuid: {characteristic.uuid}, value[{len(value)}]"
            )
        ...

    def on_disconnected(self, auto=False):
        """
        断开连接
        :param auto: 是否为自动断开
        """
        if is_debug():
            log.debug(f"{self.device_address}, on_disconnected, auto: {auto}")
        ...
