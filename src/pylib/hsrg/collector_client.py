import asyncio
from typing import Union, final

from bleak import BleakScanner, BleakGATTCharacteristic, BLEDevice
from paho.mqtt import client as paho_mqtt_client

from .. import Mqtt, binary
from ..ble import OpUuid, BleClient
from ..logger import get_logger
from ..scheduler import start_schedule
from .collector import parser, PacketType, Packet


log = get_logger()


UUID_COLLECTOR = OpUuid(
    service="6e400001-b5a3-f393-e0a9-e50e24dcca9e",
    read="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
    write="6e400002-b5a3-f393-e0a9-e50e24dcca9e",
    notify="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
)
""" 采集器的UUID """


class CollectorClient(BleClient):
    """
    采集器蓝牙客户端
    """

    def __init__(self, device: Union[BLEDevice, str], timeout=3.0):
        super().__init__(uuid=UUID_COLLECTOR, address_or_ble_device=device, timeout=timeout)
        self.pkg_cache = {}  # 包拼接

    def on_connected(self):
        """ 设备已连接 """
        log.debug(f"{self.address}, on_connected...")
        ...

    def on_characteristic_changed(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        """ 设备数据改变 """

        log.debug(f"{self.address}, on_characteristic_changed, {characteristic.uuid}, data[{len(value)}]")

        type = parser.get_packet_type(value)
        if not type.is_data():
            # 不是数据包，不需要拼接
            self.on_data(ch=characteristic, data=value, type=type, hp=None)
            ...

        sn = parser.get_sn(data=value, start=9)
        psn = value[13] & 0xff
        cp = None
        if sn in self.pkg_cache:
            cp = self.pkg_cache[sn]
        if not cp:
            cp = {}
            self.pkg_cache[sn] = cp

        try:
            # log.info(f"sn: {sn}, psn: {psn}, len: {len(cp)}, data[{len(data)}]: {binary.bytes_to_hex(data)}")
            cp[psn] = value

            if len(cp) >= 4:
                self.pkg_cache[sn] = None
                try:
                    cp[-1].cancel()
                except:
                    ...
                pkg0 = cp[0] if 0 in cp else None
                pkg1 = cp[1] if 1 in cp else None
                pkg2 = cp[2] if 2 in cp else None
                pkg3 = cp[3] if 3 in cp else None
                data = parser.joint(pkg0=pkg0, pkg1=pkg1, pkg2=pkg2, pkg3=pkg3)
                hp = parser.parse_packet(data)
                self.on_data(ch=characteristic, data=data, type=type, hp=hp)

            # 调度监听
            if -1 not in cp:
                def _job():
                    self.pkg_cache[sn] = None
                    log.info(f"sn: {sn}, 数据包超时: {cp}")
                    ...

                cp[-1] = start_schedule(delay=1.0, job=_job)
            ...

        except Exception as e:
            log.exception(e)
        ...

    def on_disconnected(self, auto=False):
        """ 设备已断开 """
        log.debug(f"{self.address}, on_disconnected, auto: {auto} ...")
        ...

    def on_data(self, ch: BleakGATTCharacteristic, data: list[int] | bytearray, type: PacketType, hp: Packet):
        log.debug(f"{self.address}, on_data, ch: {ch.uuid},  data[{len(data)}], ")
        if type.is_data():
            log.info(f"date: {hp.deviceDate}, sn: {hp.packageSn}, hp ==>: {vars(hp)}")
        ...


def auto_connect(mac: str, timeout=3.0):
    async def run(mac: str):
        device = None
        while not device:
            try:
                device = await BleakScanner.find_device_by_address(device_identifier=mac,
                                                                   cb=dict(use_bdaddr=None),
                                                                   timeout=10.0)
            except Exception as e:
                log.exception(e)

        client = CollectorClient(device=device, timeout=timeout)

        async def connect():
            while True:
                try:
                    if await client.connect():
                        break
                except Exception as e:
                    log.exception(e)

        await connect()
        for ch in client.get_characteristics():
            log.info(f"{ch}")

        while True:
            if not client.is_connected:
                await connect()
            await asyncio.sleep(0.050)  # 休眠50毫秒

    asyncio.run(run(mac))  # 连接


collector_topic_publish: str = '/iot/collector/publish/'
collector_topic_subscribe: str = '/iot/collector/subscribe/'


class CollectorMqtt(Mqtt):
    def __init__(self,
                 host: str,
                 port: int = 2883,
                 reconnect_on_failure=True,
                 forever=True,
                 publish_topic: str = collector_topic_publish,
                 subscribe_topic: str = f'{collector_topic_subscribe}/+',
                 on_feedback_handle = None):
        """
        采集器的MQTT客户端
        :param host: MQTT主机地址
        :param port: MQTT主机端口
        :param reconnect_on_failure: 是否失败重试
        :param forever: 是否一致连接
        :param publish_topic: 发布的主题
        :param subscribe_topic: 订阅的主题
        :param on_feedback_handle: 反馈响应 def handle(msg: client.MQTTMessage): ...
        """
        super().__init__(host=host, port=port, reconnect_on_failure=reconnect_on_failure, forever=forever)

        self.publish_topic = publish_topic
        self.subscribe_topic = subscribe_topic
        if on_feedback_handle is not None:
            self.on_feedback_handle = on_feedback_handle

        self.on_connect = lambda c, userdata, flags, code: self.on_connected_subscribe(self.subscribe_topic) # 订阅主题
        self.on_message = lambda c, userdata, msg: self.on_feedback_handle(msg)  # 解析数据，打印
        self.connect_start(new_thread=True)
        ...

    def on_connected_subscribe(self, topic: str):
        if topic is not None and len(topic.strip()) > 0:
            self.subscribe(topic)

    def on_feedback_handle(self, msg: paho_mqtt_client.MQTTMessage):
        log.warn(f'mqtt msg.payload[{len(msg.payload)}] --> {binary.bytes_to_hex(msg.payload)}')

    def send(self, deviceId: str, data: list[int] | bytearray):
        self.publish(f'{self.publish_topic}{deviceId}', data)


# if __name__ == '__main__':
#     print("\n")
# 
#     auto_connect('C0:66:B5:54:8D:CC')
# 
#     ...
