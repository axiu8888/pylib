from __future__ import annotations

import logging
from typing import Union, Optional, override

from bleak import BleakGATTCharacteristic, BLEDevice, WinRTClientArgs, BaseBleakClient

from .collector import PacketType, CollectorDecoder, CombinePacket
from .. import utils, BleClientListener
from ..ble import OpUuid, BleClient
from ..logger import get_logger

log = get_logger()

UUID_COLLECTOR = OpUuid(
    service="6e400001-b5a3-f393-e0a9-e50e24dcca9e",
    read="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
    write="6e400002-b5a3-f393-e0a9-e50e24dcca9e",
    notify="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
)
""" 采集器的UUID """


class CollectorClientListener(BleClientListener):

    def __init__(
            self,
            on_connected=None,
            on_notify_enable=None,
            on_characteristic_changed=None,
            on_disconnected=None,
            on_data=None,
            on_discard=None,
    ):
        super().__init__(
            on_connected=on_connected,
            on_notify_enable=on_notify_enable,
            on_characteristic_changed=on_characteristic_changed,
            on_disconnected=on_disconnected,
        )
        if on_data:
            self.on_data = on_data
        if on_discard:
            self.on_discard = on_discard
        pass

    def on_data(
            self,
            client: CollectorClient,
            data: list[int] | bytearray,
            device_id: str,
            type: PacketType,
    ):
        pass

    def on_discard(
            self, client: CollectorClient, device_id: str, discard: CombinePacket
    ):
        pass


class CollectorClient(BleClient):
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
    :param kwargs:
    """

    def __init__(
            self,
            address_or_ble_device: Optional[Union[BLEDevice, str]],
            timeout: float = 5.0,
            auto_reconnect: bool = False,
            reconnect_interval: float = 30.0,
            pair: bool = False,
            winrt: WinRTClientArgs = {},
            backend: Optional[type[BaseBleakClient]] = None,
            listener: Optional[CollectorClientListener] = None,
            **kwargs,
    ):
        super().__init__(
            uuid=UUID_COLLECTOR,
            address_or_ble_device=address_or_ble_device,
            timeout=timeout,
            auto_reconnect=auto_reconnect,
            reconnect_interval=reconnect_interval,
            pair=pair,
            winrt=winrt,
            backend=backend,
            listener=listener,
            **kwargs,
        )
        self.decoder = CollectorDecoder()
        self.decoder.on_data = self.on_data
        self.decoder.on_discard = self.on_discard
        ...

    def on_connected(self):
        super().on_connected()
        self.decoder.clear()
        ...

    @override
    def on_characteristic_changed(
            self, characteristic: BleakGATTCharacteristic, value: bytearray
    ):
        """设备数据改变"""
        super().on_characteristic_changed(characteristic, value)
        self.decoder.handle(value)  # 解析并处理
        ...

    def on_data(self, data: list[int] | bytearray, device_id: str, type: PacketType):
        if log.isEnabledFor(logging.DEBUG):
            log.debug(
                f"{self.device_address}, on_data, deviceId: {device_id}, data[{len(data) if data else 0}], type: {type}"
            )
        if self.listener:
            utils.try_catch(
                self.listener.on_data,
                self.__log_exp__,
                client=self,
                data=data,
                device_id=device_id,
                type=type,
            )
        ...

    def on_discard(self, device_id: str, discard: CombinePacket):
        if log.isEnabledFor(logging.DEBUG):
            log.debug(
                f"{self.device_address}, on_discard, deviceId: {device_id}, discard: {discard}"
            )
        if self.listener:
            utils.try_catch(
                self.listener.on_discard,
                self.__log_exp__,
                client=self,
                device_id=device_id,
                discard=discard,
            )
        ...


collector_topic_publish: str = "/iot/collector/publish/"
collector_topic_subscribe: str = "/iot/collector/subscribe/"
