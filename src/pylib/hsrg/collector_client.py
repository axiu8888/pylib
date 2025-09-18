import datetime
from typing import Union

from bleak import BleakGATTCharacteristic, BLEDevice
from paho.mqtt import client as paho_mqtt_client

from .collector import parser, PacketType
from .. import Mqtt, binary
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


class CollectorClient(BleClient):
    """
    采集器蓝牙客户端
    :param device: 设备
    :param timeout: 超时
    :param on_connected_callback: 连接 (client: BleClient)
    :param on_characteristic_changed_callback: 接收到蓝牙数据 (client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray)
    :param on_disconnected_callback: 断开 (client: BleClient, auto: bool = False)
    :param on_data_callback: 接收到完整数据 (client: BleClient, ch: BleakGATTCharacteristic, data: list[int] | bytearray, device_id: str, type: PacketType)
    :param on_discard_callback: 丢包 (client: BleClient, device_id: str, discard: CombinePacket)
    """
    def __init__(self,
                 device: Union[BLEDevice, str],
                 auto_connect: bool = False,
                 timeout=3.0,
                 pair: bool = False,
                 on_connected_callback=None,
                 on_characteristic_changed_callback=None,
                 on_disconnected_callback=None,
                 on_data_callback=None,
                 on_discard_callback=None,
                 **kwargs,
                 ):
        """
        :param device: 设备
        :param timeout: 超时
        :param pair: 是否配对
        :param on_connected_callback: 连接 (client: BleClient)
        :param on_characteristic_changed_callback: 接收到蓝牙数据 (client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray)
        :param on_disconnected_callback: 断开 (client: BleClient, auto: bool = False)
        :param on_data_callback: 接收到完整数据 (client: BleClient, ch: BleakGATTCharacteristic, data: list[int] | bytearray, device_id: str, type: PacketType)
        :param on_discard_callback: 丢包 (client: BleClient, device_id: str, discard: CombinePacket)
        """
        super().__init__(uuid=UUID_COLLECTOR,
                         address_or_ble_device=device,
                         auto_connect=auto_connect,
                         timeout=timeout,
                         pair=pair,
                         on_connected_callback=on_connected_callback,
                         on_characteristic_changed_callback=on_characteristic_changed_callback,
                         on_disconnected_callback=on_disconnected_callback,
                         **kwargs,
                         )
        self.jointer = PacketJointer()  # 包拼接
        self.on_data_callback = on_data_callback
        self.on_discard_callback = on_discard_callback
        ...

    def on_characteristic_changed(self, characteristic: BleakGATTCharacteristic, value: bytearray):
        """ 设备数据改变 """
        log.debug(f"{self.address}, on_characteristic_changed, {characteristic.uuid}, data[{len(value)}]")
        try:
            device_id = parser.get_device_id(value)
            type = parser.get_packet_type(value)
            if not type.is_data():
                self.on_data(ch=characteristic, data=value, device_id=device_id, type=type)
                return
            cp = self.jointer.add(data=value)
            if cp is not None:
                data = cp.joint(useXyz16G=True)
                self.on_data(ch=characteristic, data=data, device_id=device_id, type=type)
            discards = self.jointer.pop_discard()
            if discards is not None and len(discards) > 0:
                for discard in discards:
                    self.on_discard(device_id=device_id, discard=discard)
            ...
        except Exception as e:
            log.exception(e)
        if self.on_characteristic_changed_callback:
            self.on_characteristic_changed_callback(characteristic, value)
        ...

    def on_disconnected(self, auto=False):
        """ 设备已断开 """
        log.debug(f"{self.address}, on_disconnected, auto: {auto} ...")
        self.jointer.clear()
        ...

    def on_data(self, ch: BleakGATTCharacteristic, data: list[int] | bytearray, device_id: str, type: PacketType):
        log.debug(f"{self.address}, on_data, ch: {ch.uuid}, deviceId: {device_id}, data[{len(data)}], type: {type}")
        if self.on_data_callback:
            self.on_data_callback(client=self, ch=ch, data=data, device_id=device_id, type=type)
        ...

    def on_discard(self, device_id: str, discard: object):
        log.debug(f"{self.address}, on_discard, deviceId: {device_id}, discard: {discard}")
        if self.on_discard_callback:
            self.on_discard_callback(client=self, device_id=device_id, discard=discard)
        ...


class CombinePacket(object):

    def __init__(self, sn: int, type: PacketType):
        self.sn = sn
        self.type: PacketType = type
        self.pkg0: bytes | bytearray | list[int] = None
        self.pkg1: bytes | bytearray | list[int] = None
        self.pkg2: bytes | bytearray | list[int] = None
        self.pkg3: bytes | bytearray | list[int] = None

        self.rcv_at = datetime.datetime.now().timestamp()
        ...

    def verify(self):
        """
        判断是否符合
        :return:
        """
        cp = self
        size = 0
        size += 1 if cp.pkg0 else 0
        size += 1 if cp.pkg1 else 0
        size += 1 if cp.pkg2 else 0
        size += 1 if cp.pkg3 else 0
        if not cp.type.is_realtime():
          return cp.pkg0 and size >= 3 # 不是实时包
        if cp.pkg2:
          # 包数量，默认是3个(197/191//188)，流速仪是4个(197/191//188/140)，新版的三轴是4个(197/191/165/138)
          if len(cp.pkg2) == 165 and cp.pkg3 and len(cp.pkg3) == 138:
              return size >= 4
          return len(cp.pkg2) == 188# 实时包
        return False

    def is_timeout(self):
        return datetime.datetime.now().timestamp() - self.rcv_at > 1.0

    def is_xyz16G(self):
        return self.pkg2 and self.pkg3 and len(self.pkg2) == 165 and len(self.pkg3) == 138

    def joint(self, useXyz16G: bool = False):
        """
        拼接数据
        :param useXyz16G: 是否使用16G协议的数据
        :return: 返回拼接后的字节数据
        """
        if self.is_xyz16G():
            return self.joint3() if useXyz16G else self.joint2()
        return self.joint1()

    def joint1(self):
        """
        拼接数据包
        包数量，默认是3个(197/191#188)，流速仪是4个(197/191#188/140)，新版的三轴是4个(197/191/165/138)
        :return: 返回拼接的数据包
        """
        cp = self
        pkg0 = cp.pkg0
        pkg1 = cp.pkg1
        pkg2 = cp.pkg2
        pkg3 = cp.pkg3

        realtime: bool = cp.type.is_realtime()
        packet = bytearray([0] * (670 if realtime and pkg3 else 545))
        # 包头(2) + 长度(2) + 设备ID(4) + 包类型(1) + 包序号(4) ==>: 13
        binary.arraycopy(pkg0, 0, packet, 0, 13)  # total(0, 13]
        # 长度
        length = binary.number_to_bytes(len(packet) - 2, byte_size=2)
        binary.arraycopy(length, 0, packet, 2, len(length))
        # 设置类型
        if realtime:
            packet[8] = 0xF3 if pkg3 else 0x03

        # 时间(4), (14, 19)    p(13, 18) pkg0.length =>: 197
        binary.arraycopy(pkg0, 14, packet, 13, 6)  # 14 + 6 = 20
        # 数据, pkg0(19, 69)(胸呼吸波型)   p(19, 118) pkg0.length =>: 197
        binary.arraycopy(pkg0, 20, packet, 19, 50)  # 20 + 50 = 70
        # 数据, pkg0(70, 195)    p(119, 245) pkg0.length =>: 197
        binary.arraycopy(pkg0, 70, packet, 119, 126)  # 119 + 126 = 245
        # 数据, pkg1(14, 189) pkg1.length =>: 191
        binary.arraycopy(pkg1, 14, packet, 245, 190 - 14)  # 245 + 125 = 370
        # 数据, pkg0(140, 189)(腹呼吸波型)   p(69, 118) pkg0.length =>: 197
        binary.arraycopy(pkg1, 140, packet, 69, 50)  # 140 + 50 = 190
        # 空出一个字节
        # 370
        # 数据, pkg2(14, 187) pkg0.length =>: 188
        binary.arraycopy(pkg2, 14, packet, 371, 187 - 14)  # 371 + 173 = 544

        # 拷贝流速仪数据
        if realtime and pkg3:
            # 数据, pkg3(14, 139) pkg0.length =>: 140
            binary.arraycopy(pkg3, 14, packet, 544, 139 - 14)  # 544 + 125 = 669

        # 设置校验和(545/670)
        return parser.set_check_sum(packet)

    def joint2(self):
        """
        拼接数据包
        包数量，默认是3个(197/191#188)，流速仪是4个(197/191#188/140)，新版的三轴是4个(197/191/165/138)
        :return: 返回拼接的数据包
    	"""
        cp = self
        pkg0 = cp.pkg0
        pkg1 = cp.pkg1
        pkg2 = cp.pkg2
        pkg3 = cp.pkg3

        packet = bytearray([0] * 545)  # 545是原始字节的数据，150是新的三轴数据
        # 包头(2) + 长度(2) + 设备ID(4) + 包类型(1) + 包序号(4) ==>: 13
        binary.arraycopy(src=pkg0, src_pos=0, dest=packet, dest_pos=0, size=13)  # total(0, 13]
        # 长度
        length = binary.number_to_bytes(num=len(packet) - 2, byte_size=2)
        binary.arraycopy(src=length, src_pos=0, dest=packet, dest_pos=2, size=len(length))
        # packet[8] = 0x03 # 设置类型
        # 时间(4), (14, 19)    p(13, 18) pkg0.length =>: 197
        binary.arraycopy(pkg0, 14, packet, 13, 6)  # 14 + 6 = 20
        # 数据, pkg0(19, 69)(胸呼吸波型)   p(19, 118) pkg0.length =>: 197
        binary.arraycopy(pkg0, 20, packet, 19, 50)  # 20 + 50 = 70
        # 数据, pkg0(70, 195)    p(119, 245) pkg0.length =>: 197
        binary.arraycopy(pkg0, 70, packet, 119, 126)  # 119 + 126 = 245
        # 数据, pkg1(14, 189) pkg1.length =>: 191
        binary.arraycopy(pkg1, 14, packet, 245, 190 - 14)  # 245 + 125 = 370
        # 数据, pkg0(140, 189)(腹呼吸波型)   p(69, 118) pkg0.length =>: 197
        binary.arraycopy(pkg1, 140, packet, 69, 50)  # 140 + 50 = 190
        # 空出一个字节
        # 370
        # 371~466 是三轴数据，空出来
        # 数据, pkg3(14, 187) pkg0.length =>: 188
        binary.arraycopy(pkg3, 60, packet, 467, 77)  # 544
        # 处理三轴的数据
        bitMove = 0
        xHighPos = 371
        xLowPos = 378
        yHighPos = 403
        yLowPos = 410
        zHighPos = 435
        zLowPos = 442
        x_arr = [0] * 25
        y_arr = [0] * 25
        z_arr = [0] * 25
        for i in range(0, 50, 2):
            rx = binary.bytes_to_number(data=[pkg2[14 + i], pkg2[14 + i + 1]])
            ry = binary.bytes_to_number(data=[pkg2[14 + i + 50], pkg2[14 + i + 50 + 1]])
            rz = binary.bytes_to_number(data=[pkg2[14 + i + 100], pkg2[14 + i + 100 + 1]])

            x = binary.number_to_bytes(num=rx >> 6, byte_size=2)
            y = binary.number_to_bytes(num=ry >> 6, byte_size=2)
            z = binary.number_to_bytes(num=rz >> 6, byte_size=2)

            x_arr[int(i / 2)] = binary.bytes_to_number(data=x)
            y_arr[int(i / 2)] = binary.bytes_to_number(data=y)
            z_arr[int(i / 2)] = binary.bytes_to_number(data=z)
            packet[xHighPos] = (packet[xHighPos] | (((x[0] & 0xFF) << bitMove))) & 0xFF
            packet[xLowPos + int(i / 2)] = x[1]
            packet[yHighPos] = (packet[yHighPos] | (((y[0] & 0xFF) << bitMove))) & 0xFF
            packet[yLowPos + int(i / 2)] = y[1]
            packet[zHighPos] = (packet[zHighPos] | (((z[0] & 0xFF) << bitMove))) & 0xFF
            packet[zLowPos + int(i / 2)] = z[1]

            bitMove += 2
            if (int(i / 2) + 1) % 4 == 0:
                xHighPos += 1
                yHighPos += 1
                zHighPos += 1
                bitMove = 0

        # 设置校验和(545/670/670)
        return parser.set_check_sum(packet)

    def joint3(self):
        """
        拼接数据包
        包数量，默认是3个(197/191#188)，流速仪是4个(197/191#188/140)，新版的三轴是4个(197/191/165/138)
        :return: 返回拼接的数据包
        """
        cp = self
        pkg0 = cp.pkg0
        pkg1 = cp.pkg1
        pkg2 = cp.pkg2
        pkg3 = cp.pkg3

        packet = bytearray([0] * (545 + 150))  # 545是原始字节的数据，150是新的三轴数据
        # 包头(2) + 长度(2) + 设备ID(4) + 包类型(1) + 包序号(4) ==>: 13
        binary.arraycopy(pkg0, 0, packet, 0, 13)  # total(0, 13]
        # 长度
        length = binary.number_to_bytes(num=len(packet) - 2, byte_size=2)
        binary.arraycopy(length, 0, packet, 2, 2)
        # packet[8] = 0x03 # 设置类型
        # 时间(4), (14, 19)    p(13, 18) pkg0.length =>: 197
        binary.arraycopy(pkg0, 14, packet, 13, 6)  # 14 + 6 = 20
        # 数据, pkg0(19, 69)(胸呼吸波型)   p(19, 118) pkg0.length =>: 197
        binary.arraycopy(pkg0, 20, packet, 19, 50)  # 20 + 50 = 70
        # 数据, pkg0(70, 195)    p(119, 245) pkg0.length =>: 197
        binary.arraycopy(pkg0, 70, packet, 119, 126)  # 119 + 126 = 245
        # 数据, pkg1(14, 189) pkg1.length =>: 191
        binary.arraycopy(pkg1, 14, packet, 245, 190 - 14)  # 245 + 125 = 370
        # 数据, pkg0(140, 189)(腹呼吸波型)   p(69, 118) pkg0.length =>: 197
        binary.arraycopy(pkg1, 140, packet, 69, 50)  # 140 + 50 = 190
        # 空出一个字节
        # 370
        # 371~466 是三轴数据，空出来
        # 数据, pkg3(14, 187) pkg0.length =>: 188
        binary.arraycopy(pkg3, 60, packet, 467, 77)  # 544
        # 处理三轴的数据
        binary.arraycopy(pkg2, 14, packet, 544, 150)
        # 设置校验和(545/670/670)
        return parser.set_check_sum(packet)


class PacketJointer(object):

    def __init__(self):
        self.packets = {}

    def clear(self):
        self.packets = {}

    def obtain(self, sn: int, type: PacketType):
        cp = self.packets[sn] if sn in self.packets else None
        if cp is None:
            cp = CombinePacket(sn=sn, type=type)
            self.packets[sn] = cp
        return cp

    def add(self, data: bytes | bytearray | list[int]):
        # type = data[8] & 0xFF
        cp = self.obtain(sn=parser.get_sn(data), type=parser.get_packet_type(data))
        lsn = data[13] & 0xFF
        if lsn == 0:
            cp.pkg0 = data
        elif lsn == 1:
            cp.pkg1 = data
        elif lsn == 2:
            cp.pkg2 = data
        elif lsn == 3:
            cp.pkg3 = data
        return cp if cp.verify() else None

    def pop_discard(self, timeout: float = 1.0):
        """
        丢弃超时的数据
        :param timeout: 超时时长，默认1秒
        :return: 返回超时的数据
        """
        return [cp for cp in self.packets.values() if datetime.datetime.now().timestamp() - cp.rcv_at >= timeout]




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
        ...

    def on_feedback_handle(self, msg: paho_mqtt_client.MQTTMessage):
        log.warn(f'mqtt msg.payload[{len(msg.payload)}] --> {binary.bytes_to_hex(msg.payload)}')
        ...

    def send(self, device_id: str, data: bytearray | bytes):
        self.publish(f'{self.publish_topic}{device_id}', data)
        ...


# if __name__ == '__main__':
#     print("\n")
#     auto_connect('C0:66:B5:54:8D:CC')
#     ...
