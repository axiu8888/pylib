"""
采集器解析
"""

from __future__ import annotations

import binascii
import datetime
import json
import logging
import math
import os
from enum import Enum

from .. import logger, binary, dateutils, net, looper, singleton

log = logger.get_logger()


class PacketType(Enum):
    """
    数据包类型
    """

    register = 0x01 & 0xFF  # 注册
    realtime = 0x03 & 0xFF  # 实时数据
    realtime2 = 0xF3 & 0xFF  # 肺康复的数据包，包含流速仪数据
    realtime3 = 0x04 & 0xFF  # 实时数据
    fast_upload = 0x10 & 0xFF  # 集中上传通用数据包
    feedback_fast_upload = 0x43 & 0xFF  # 集中上传通用数据包 = 响应)
    packet_retry = 0x08 & 0xFF  # 丢包重传
    feedback_packet_retry = 0x83 & 0xFF  # 丢包重传 = 响应)
    feedback_set_time = 0x09 & 0xFF  # 设置时间反馈
    feedback_delete_log = 0x0A & 0xFF  # 删除日志文件反馈 10
    feedback_switch_status = 0x0B & 0xFF  # 状态开关提示
    unregister = 0x0C & 0xFF  # 收到注销反馈包
    feedback_bluetooth = 0x0D & 0xFF  # 蓝牙配置反馈
    feedback_realtime = 0x04 & 0xFF  # 实时数据反馈
    blood_pressure_measure = 0x0E & 0xFF  # 开始测量血压
    blood_pressure_data = 0x0F & 0xFF  # 血压采集数据包
    _5bl1_feedback = 0x10 & 0xFF  # 5bl1 采集控制指令反馈
    _5bl1_heartbeat = 0x11 & 0xFF  # 5bl1 设备心跳
    feedback_upgrade = 0x20 & 0xFF  # 固件升级
    simulate = 0xEE & 0xFF  # 模拟程序
    unknown = 0  # 未知

    @property
    def is_realtime(self):
        """检查是否为实时数据类型"""
        return (
            True
            if (
                self == PacketType.realtime
                or self == PacketType.realtime2
                or self == PacketType.realtime3
                or self == PacketType.simulate
            )
            else False
        )

    @property
    def is_data(self):
        """检查是否为数据类型"""
        if self.is_realtime:
            return True
        return (
            True
            if self == PacketType.feedback_packet_retry
            or self == PacketType.feedback_fast_upload
            else False
        )


class Packet:
    """解析后的数据包"""

    packetLength: int
    """包长度"""

    type: int
    """包类型"""

    packetType: PacketType
    """包类型"""

    deviceId: str
    """设备ID，16进制的设备ID，参考{@link #deviceCode}"""

    deviceCode: int
    """设备号，4个字节的设备编码，参考{@link #deviceId}"""

    versionName: str
    """版本名"""

    versionCode: int
    """版本号：整形的数值"""

    realtime: bool
    """是否实时数据包"""

    packageSn: int
    """包序号"""

    deviceDate: str
    """设备时间"""

    time: int
    """设备时间戳 秒"""

    ecgList: list[int]
    """心电信号"""

    xList: list[int]
    """三轴：X轴"""

    yList: list[int]
    """三轴：Y轴"""

    zList: list[int]
    """三轴：Z轴"""

    rawRespList: list[int]
    """呼吸list"""

    rawAbdominalRespList: list[int]
    """腹呼吸list"""

    spo2List: list[int]
    """血氧list"""

    temperatureTime: str
    """体温计时间"""

    temperature: int
    """体温"""

    pulseRate: int
    """脉率"""

    deviceOverload: int
    """设备功耗过高标识"""

    respConnState: int
    """胸呼吸连接状态"""

    abdominalConnState: int
    """腹呼吸连接状态"""

    spo2Signal: int
    """血氧信号强度"""

    respRatio: int
    """胸呼吸系数"""

    abdominalRatio: int
    """腹呼吸系数"""

    spo2: int
    """血氧饱和度"""

    powerOn: int
    """开机数据包 1：开机数据包 0：非开机数据包"""

    calibrationTime: int
    """时间校准参数，如果为1则需要发送时间校准指令"""

    elecMmhgConnState: int
    """电子血压计连接状态"""

    spo2ConnState: int
    """血氧设备连接状态 0正常 1告警"""

    temperatureConnState: int
    """体温设备连接状态"""

    spo2ProbeConnState: int
    """血氧设备探头连接状态"""

    ecgConnState: int
    """心电导联脱落状态"""

    flowmeterConnState: int
    """流速仪连接断开标识"""

    flowmeterBatteryAlarm: int
    """流速仪电量低告警"""

    deviceOuterBatteryAlarm: int
    """外部电池电量低告警"""

    temperatureBatteryAlarm: int
    """蓝牙体温计电池电量低告警"""

    spo2BatteryAlarm: int
    """蓝牙血氧电池电量告警"""

    elecMmhgBatteryAlarm: int
    """蓝牙血压计电池电量低告警"""

    """----------------开关  0-关 1-开"""

    flowmeterSwitch: int
    """流速计开关"""

    elecMmhgSwitch: int
    """血压计开关"""

    spo2Switch: int
    """蓝牙血氧计开关"""

    temperatureSwitch: int
    """蓝牙体温计开关"""

    batteryLowLightSwitch: int
    """锂电池电量低绿闪开关"""

    batteryLowShockSwitch: int
    """锂电池电量低震动开关"""

    bluetoothLightSwitch: int
    """蓝牙设备电量低绿闪"""

    bluetoothConnSwitch: int
    """蓝牙设备连接断开蓝闪"""

    """----------------电量------------------"""

    deviceBattery: int
    """设备电量"""

    temperatureBattery: int
    """体温计电量"""

    spo2Battery: int
    """血氧电量"""

    deviceOuterBattery: int
    """设备外部电池电量"""

    elecMmhgBattery: int
    """电子血压计电量"""

    flowmeterBattery: int
    """流速计电量"""

    wifiSignal: int
    """wifi信号强度"""

    apMac: str
    """设备连接wifi热点的mac"""

    flowmeter: bool
    """是否启用肺康复的设备"""

    breath: list[int]
    """是否是呼气"""

    realtimeFlowVelocity: list[int]
    """实时流速"""

    realtimeVolume: list[int]
    """实时容积"""

    batteryLevelGridCount: int
    """电池电量格数"""

    carepatchTemperature: int
    """质子体温"""

    carepatchSn: int
    """质子体温包序号"""

    def __init__(self):
        pass


class ZCenterPacket(object):
    """中央台数据包"""

    head: str
    """包头"""

    packageType: int
    """类型"""

    length: int
    """长度"""

    orderNum: int
    """床号"""

    deviceId: str
    """设备ID"""

    packageSn: int
    """包序号"""

    respList: list[int]
    """胸呼吸波形"""

    abdominalList: list[int]
    """腹呼吸波形"""

    ecgList: list[int]
    """心电波形"""

    spo2List: list[int]
    """血氧波形"""

    hr: int
    """心率"""

    rr: int
    """呼吸率"""

    pulseRate: int
    """脉率"""

    temperature: int
    """体温"""

    spo2: int
    """血氧"""

    outBattery: int
    """外部电池电量"""

    connAbnormal: int
    """连接异常"""

    signalAbnormal: int
    """signal异常"""

    otherAbnormal: int
    """其他异常"""

    gesture: int
    """体位"""

    wifiSignal: int
    """wifi信号"""

    calibration: int
    """肺康复，是否校准,用于在pad端显示校准过的还是呼吸波形"""

    eiRatio: int
    """实时呼吸比"""

    caRatio: int
    """实时胸腹呼吸共享比"""

    tidalVolumeList: list[int]
    """潮气量"""

    hrAlarm: int
    """
    心率告警, [631]
     * NORMAL_SINUS_RHYTHM = prepare_1, // 窦性心律
     * SINUS_TACHYCARDIA = prepare_2, // 窦性心动过速
     * SINUS_BRADYCARDIA = 3, // 窦性心动过缓
     * SUPRAVENTRICULAR_PREMATURE_CONTRACTION = 4, // 室上性期前收缩
     * PAC_BIGEMINY = 5, // 室上性期前收缩二联律
     * PAC_TRIGEMINY = 6, // 室上性期前收缩三联律
     * PAIR_PAC = 7, // 成对室上性期前收缩
     * SHORT_TUN = 8, // 短阵室上性心动过速
     * ATRIAL_FIBRILLATION = 9, // 心房颤动
     * ATRIAL_FLUTTER = 10, // 心房扑动
     * PREMATURE_VENTRICULAR_CONTRACTION = 11, // 室性期前收缩
     * PVC_BIGEMINY = 12, // 室性期前收缩二联律
     * PVC_TRIGEMINY = 13, // 室性期前收缩三联律
     * PAIR_PVC = 14, // 成对室性期前收缩
     * VENTRICULAR_TACHYCARDIA = 15, // 室性心动过速
     * VENTRICULAR_FIBRILLATION = 16, // 室颤
     * LONG_RR_INTERVAL = 17, // 长RR间期
     * BEAT_STOP = 18, // 停搏
    """

    acceleration: int
    """加速度"""

    step: int
    """步数"""

    sportTrends: int
    """运动趋势"""

    time: int
    """时间 秒"""

    bpTime: int
    """血压时间"""

    systolic: int
    """收缩压"""

    diastolic: int
    """舒张压"""

    volume: int
    """volume"""

    circle: int
    """是否加圈：0-否、1-是"""

    spo2Battery: int
    """血氧电池电量"""

    chbr: list[int]
    """过滤后的胸呼吸"""
    abbr: list[int]
    """过滤后的腹呼吸"""
    x: list[int]
    """x轴波形"""
    y: list[int]
    """y轴波形"""
    z: list[int]
    """z轴波形"""

    def __init__(self):
        pass


_HEAD = (0x55, 0xAA)
"""包头"""

_WAVE_BIT = (0b00000011, 0b00001100, 0b00110000, 0b11000000)
"""波形高位需要相 & 的位"""

_MOVE = (0, 2, 4, 6)
"""移位"""

_batteryLevelCache = dict()
"""电池电量"""

_temperatureSnCache = dict()
"""体温序号缓存"""


class BatteryLevel(Enum):
    """电池电量"""

    COLLECTOR_INNER = 0
    """采集器内部电池"""

    COLLECTOR_OUTER = 1
    """采集器外部电池"""

    THERMOMETER = 2
    """体温计电池"""

    OXIMETER = 3
    """血氧计电池"""

    SPHYGMOMANOMETER = 4
    """血压计电池"""

    FLOWMETER = 5
    """流速仪电池"""

    UNKNOWN = 0xFF
    """流速仪电池"""

    pass


@singleton
class Parser:
    def is_head(self, data: list[int] | bytearray | bytes, start: int = 0):
        """是否为数据头"""
        return data[start] == _HEAD[0] and data[start + 1] == _HEAD[1]

    def length(self, data: list[int] | bytearray | bytes, start=2):
        """长度，除包头外的剩余字节"""
        return binary.bytes_to_number(data, start, 2)

    def is_collector_length(self, data: list[int] | bytearray | bytes, start=0):
        """是否为采集器的数据长度"""
        return (2 + self.length(data, start)) == len(data)

    def check_sum(self, data: list[int] | bytearray | bytes, start=0, length=None):
        """计算校验和"""
        v = 0
        length = len(data) - 1 if length is None else length
        for i in range(start, start + length):
            v = (v + data[i]) & 0xFF
        return v

    def set_check_sum(self, data: list[int] | bytearray | bytes, start=0):
        """计算校验和"""
        data[len(data) - 1] = self.check_sum(
            data=data, start=start, length=len(data) - 1
        )
        return data

    def verify(self, data: list[int] | bytearray | bytes, start=0, checksum=False):
        """验证UDP数据"""
        sum_result = True
        if checksum:
            sum_result = (
                self.check_sum(data, start) == data[min(start + 545 - 1, len(data) - 1)]
            )
        return (
            self.is_head(data, start)
            and self.is_collector_length(data, start + 2)
            and sum_result
        )

    def get_device_id(self, data: list[int] | bytearray | bytes, start=4, size=4):
        """解析设备ID"""
        return binary.bytes_to_hex(data[4:8])

    def get_packet_type(self, data: list[int] | bytearray | bytes, start=8):
        """解析数据包类型"""
        try:
            return PacketType(data[start] & 0xFF)
        except:
            return PacketType.unknown

    def parse_header(self, data: list[int] | bytearray | bytes):
        """
        解析文件头
        :param data: 文件头的字节数据
        :return: 返回解析的对象
        """
        try:
            head_str = data.decode("utf-8") if isinstance(data, bytes) else data
        except:
            head_str = data.decode("ISO-8859-1")
        if "SensEcho" in head_str:
            array = head_str.rstrip().split("_")
            return dict(
                manufacturer=array[0],  # 厂商名
                deviceName=array[1],  # 设备名称
                firmwareVersion=array[3].split(":")[1],  # 固件版本
                hardwareVersion=array[4].split(":")[1],  # 硬件版本
                deviceId=array[5].split(":")[1],  # 设备ID
                resp=array[6].split(":")[1],  # 呼吸位数和采样率
                ecg=array[7].split(":")[1],  # 心电位数和采样率
                axes=array[8].split(":")[1],  # 三轴位数和采样率
                spo2=array[9].split(":")[1],  # 血氧位数和采样率
            )
        return None

    def get_sn(self, data: list[int] | bytearray, start: int = None):
        """解析包序号"""
        start = 9 if not start and self.is_head(data) else 0 if not start else start
        return binary.bytes_to_number(data, start, 4)

    def get_time(self, data: list[int] | bytearray, start: int = None, size=4):
        """解析时间"""
        start = 13 if not start and self.is_head(data) else 0 if not start else start
        timestamp = binary.bytes_to_number(data, start, 4) * 1.0
        if size == 6:
            timestamp = timestamp + binary.bytes_to_number[data, start + 4, 2] * 0.001
        return timestamp

    def __right_move(self, b, move: int):
        """
        右移
        :param b: 字节
        :param move: 右移的位数
        :return: 返回右移的结果
        """
        value = b
        if move == 0:
            value = b & 0b00000001
        elif move == 1:
            value = b & 0b00000010
        elif move == 2:
            value = b & 0b00000100
        elif move == 3:
            value = b & 0b00001000
        elif move == 4:
            value = b & 0b00010000
        elif move == 5:
            value = b & 0b00100000
        elif move == 6:
            value = b & 0b01000000
        elif move == 7:
            value = b & 0b10000000
        return value >> move

    def parse_packet(
        self, data: list[int] | bytearray, start=0, device_id: str = None
    ) -> Packet:
        if not isinstance(start, int):
            raise ValueError("start must be int")
        if not isinstance(device_id, str):
            if device_id:
                raise ValueError("device_id must be string")
            else:
                device_id = self.get_device_id(data, start=start + 4)
        """
        解析数据包
        :param data: 数据
        :param start: 开始的位置
        :param device_id: 设备ID
        :return: 返回解析后的包对象
        """
        start = (
            start + 9 if self.verify(data=data, start=start, checksum=False) else start
        )

        pkt: Packet = Packet()
        pkt.deviceId = device_id
        pkt.deviceCode = (
            binary.hex_to_number(device_id)
            if device_id is not None and isinstance(device_id, str)
            else 0
        )
        pkt.packetType = (
            self.get_packet_type(data, 8) if start == 9 else PacketType.realtime
        )
        # 包序号: (0 ~ 3)
        pkt.packageSn = self.get_sn(data, start)
        # 获取设备时间: (4 ~ 9)
        pkt.time = self.get_time(data, start + 4)
        pkt.deviceDate = dateutils.fmt(pkt.time)

        # 解析波形数据
        # 胸呼吸波形: (10 ~ 59) => 50
        pkt.rawRespList = self.parse_array(data, start + 10, start + 60, 2)
        # 腹呼吸波形: (60 ~ 109) => 50
        pkt.rawAbdominalRespList = self.parse_array(data, start + 60, start + 110, 2)
        # 心电波形: (110 ~ 361) => [4 * (50 + 13) = 252]
        pkt.ecgList = self.parse_wave(4, 50, 13, data, start + 110)
        # 加速度波形数据 (362, 456) => 96
        # X轴 (362, 393) => [25 + 7 = 32]
        pkt.xList = self.parse_wave(1, 25, 7, data, start + 362)
        # Y轴 (394, 425) => [25 + 7 = 32]
        pkt.yList = self.parse_wave(1, 25, 7, data, start + 394)
        # Z轴 (426, 457) => [25 + 7 = 32]
        pkt.zList = self.parse_wave(1, 25, 7, data, start + 426)
        # 血氧波形: (458, 507) => 50
        pkt.spo2List = self.parse_spo2_array(
            data=data, start=start + 458, end=start + 508
        )

        # 包含流速仪数据: (544, 668)
        pkt.flowmeter = (data[start + 8] & 0xFF) == 0xF3 and len(data) > (544 + 50)
        if pkt.flowmeter:
            # 流速仪第0组数据 (544, 549]
            # 25组，
            # 第一组:
            # 吹气或呼吸(0/1)，1个字节(544)
            # 实时流速值 ml/s，2个字节(545, 547]
            # 实时容积 ml，2个字节(547, 549]
            pkt.breathList = [0] * 25
            pkt.flowVelocityList = [0] * 25
            pkt.volumeList = [0] * 25
            j = start + 544
            for i in range(25):
                pkt.breathList[i] = data[i + j] & 0xFF
                pkt.flowVelocityList[i] = binary.bytes_to_number(
                    [data[i + j + 1], data[i + j + 2]]
                )
                pkt.volumeList[i] = binary.bytes_to_number(
                    [data[i + j + 3], data[i + j + 4]]
                )
                j += 5

        # 体温时间: (508, 511)
        pkt.temperatureTime = self.get_time(data, 508 + start, 4) * 1000

        # 参数高位：(512)
        param_high = data[512 + start]
        # 设备功耗过高标志       (5)
        pkt.deviceOverload = self.__right_move(param_high, 5)
        # 胸呼吸连接标志( 0 连接 (6)
        pkt.respConnState = self.__right_move(param_high, 6)
        # 腹呼吸连接标志( 0 连接 (7)
        pkt.abdominalConnState = self.__right_move(param_high, 7)
        # 血氧信号强度(513)
        pkt.spo2Signal = data[513 + start]
        # 胸呼吸系数(514)
        pkt.respRatio = data[513 + start]
        # 腹呼吸系数(515)
        pkt.abdominalRatio = data[515 + start] & 0xFF
        # 体温(516)
        pkt.temperature = (self.__right_move(param_high, 2) << 8) | (
            data[516 + start] & 0xFF
        )
        # 血氧饱和度(517)
        pkt.spo2 = data[517 + start]

        # 设备状态: (518)   ... 0 为正常; / 1 为告警;
        # 开机标志在开机第一包数据该位置 1, 其他数据包该位置 0;
        # 时间设置标志开机置 1,在接收到时间设备指令后置 0
        device_state = data[518 + start]
        # 心电导联脱落状态
        pkt.ecgConnState = self.__right_move(device_state, 0)
        # 血氧探头脱落标志
        pkt.spo2ProbeConnState = self.__right_move(device_state, 1)
        # 体温连接断开标志
        pkt.temperatureConnState = self.__right_move(device_state, 2)
        # 血氧连接断开标志
        pkt.spo2ConnState = self.__right_move(device_state, 3)
        # 血压连接断开标志
        pkt.elecMmhgConnState = self.__right_move(device_state, 4)
        # 流速仪连接断开标志
        pkt.flowmeterConnState = self.__right_move(device_state, 5)
        # 时间设置标志
        pkt.calibrationTime = self.__right_move(device_state, 6)
        # 开机标志
        pkt.powerOn = self.__right_move(device_state, 7)

        # 电量提示：(519)   0 为正常; 1 为告警
        battery_hint = data[519 + start]
        # 外部电池电量低
        pkt.deviceOuterBatteryAlarm = self.__right_move(battery_hint, 0)
        # 蓝牙体温计电量低
        pkt.temperatureBatteryAlarm = self.__right_move(battery_hint, 1)
        # 蓝牙血氧电量低
        pkt.spo2BatteryAlarm = self.__right_move(battery_hint, 2)
        # 蓝牙血压计电量低
        pkt.elecMmhgBatteryAlarm = self.__right_move(battery_hint, 3)
        # 流速仪电量低
        pkt.flowmeterBatteryAlarm = self.__right_move(battery_hint, 4)

        # 状态开关: (520)，0为关; 1为开
        switch_state = data[520 + start]
        # 蓝牙连接断开蓝闪
        pkt.bluetoothConnSwitch = self.__right_move(switch_state, 0)
        # 锂电池电量低绿闪
        pkt.batteryLowLightSwitch = self.__right_move(switch_state, 1)
        # 锂电池电量低震动
        pkt.batteryLowShockSwitch = self.__right_move(switch_state, 2)
        # 蓝牙设备电量低绿闪
        pkt.bluetoothLightSwitch = self.__right_move(switch_state, 3)
        # 蓝牙体温计开关位
        pkt.temperatureSwitch = self.__right_move(switch_state, 4)
        # 蓝牙血氧计开关位
        pkt.spo2Switch = self.__right_move(switch_state, 5)
        # 蓝牙血压计开关位
        pkt.elecMmhgSwitch = self.__right_move(switch_state, 6)
        # 蓝牙流速仪开关位
        pkt.flowmeterSwitch = self.__right_move(switch_state, 7)

        # 电量: (521)
        try:
            battery_type = BatteryLevel(data[521 + start])
        except:
            battery_type = BatteryLevel.UNKNOWN

        battery = _batteryLevelCache.get(device_id)
        if battery is None:
            battery = dict()
            _batteryLevelCache[device_id] = battery
        if (
            battery_type != BatteryLevel.COLLECTOR_INNER
            and battery_type != BatteryLevel.COLLECTOR_OUTER
        ):
            battery[battery_type.name] = data[522 + start] & 0xFF
        else:
            power = math.floor(
                ((((data[522 + start] & 0xFF) - 15) * 5 + 3200 - 3300) / (4050 - 3300))
                * 100
            )
            battery[battery_type.name] = max(min(power, 100), 0)
        # 0：内部电池
        pkt.deviceBattery = battery.get(BatteryLevel.COLLECTOR_INNER.name, None)
        # 1：外部电池
        pkt.deviceOuterBattery = battery.get(BatteryLevel.COLLECTOR_OUTER.name, None)
        # 2：体温计电池
        pkt.temperatureBattery = battery.get(BatteryLevel.THERMOMETER.name, None)
        # 3：血氧计电池
        pkt.spo2Battery = battery.get(BatteryLevel.OXIMETER.name, None)
        # 4：血压计电池
        pkt.elecMmhgBattery = battery.get(BatteryLevel.SPHYGMOMANOMETER.name, None)
        # 5：流速仪
        pkt.flowmeterBattery = battery.get(BatteryLevel.FLOWMETER.name, None)

        # WiFi信号强度(523)
        pkt.wifiSignal = -(data[523 + start] & 0xFF)
        # 脉率 (524)
        pkt.pulseRate = (self.__right_move(param_high, 1) << 8) | (
            data[524 + start] & 0xFF
        )

        pkt.temperature = (
            0
            if pkt.temperatureSwitch != 1 or pkt.temperatureConnState != 1
            else pkt.pulseRate
        )

        # AP MAC (525, 529)
        ap_mac = data[525 + start : 525 + start + 5]
        if device_id is not None and device_id.startswith("11"):
            # 体温数据
            temperature_sn = ap_mac[2] & 0xFF
            old_temperature_sn = _temperatureSnCache.get(device_id)
            pkt.carepatchSn = temperature_sn
            if old_temperature_sn is not None:
                if temperature_sn != old_temperature_sn:
                    temperature = ((ap_mac[0] & 0xFF) << 8) | (ap_mac[1] & 0xFF)
                    pkt.carepatchTemperature = temperature
                    _temperatureSnCache[device_id] = temperature_sn
                else:
                    pkt.carepatchTemperature = None
            else:
                pkt.carepatchTemperature = None
                _temperatureSnCache[device_id] = temperature_sn
        # pkt.setTemperature = 0
        else:
            pkt.apMac = ap_mac.hex()

        # 电池电量格数
        pkt.batteryLevelGridCount = data[534 + start] & 0xFF

        # 版本号 (530)
        version = data[530 + start]
        if version != 0:
            # 高位
            high = (version & 0b11100000) >> 5
            # 中位
            middle = (version & 0b00011100) >> 2
            # 低位
            low = version & 0b00000011
            # 固件版本
            pkt.versionCode = (high << 5) | (middle << 2) | low
            pkt.versionName = f"{high}.{middle}.{low}"

        return pkt

    def parse_spo2_array(self, data: list[int] | bytearray, start: int, end: int):
        """
        解析血氧
        """
        return [data[i] & 0b01111111 for i in range(start, end)]

    def parse_array(
        self, data: list[int] | bytearray, start: int, end: int, byte_size: int
    ) -> list:
        """解析数组"""
        arr_len = int((end - start) / byte_size)
        if byte_size == 1:
            return [data[start + i] & 0xFF for i in range(arr_len)]
        else:
            return [
                binary.bytes_to_number(
                    data[start + i * byte_size : start + (i + 1) * byte_size]
                )
                for i in range(arr_len)
            ]

    def parse_wave(
        self, group: int, wave_len: int, high_len: int, data: list, start: int
    ) -> list:
        """解析波形数组"""
        return [
            self.calculate(wave_len, high_len, data, start, n, j)
            for n in range(group)
            for j in range(wave_len)
        ]

    def calculate(self, wave_len, high_len, data, start, group, index):
        # 数据范围是“左开右闭”，以心电波形数据为例，其他同理
        # ============================================
        # 心电波形: (119, 371] == >: 252
        # ============================================
        # 心电波形1(高位)(119, 132] == >: 13
        # 心电波形1(低位)(132, 182] == >: 50
        # ============================================
        # 心电波形2(高位)   (182, 195]   ==>: 13
        # 心电波形2(低位)   (195, 245]   ==>: 50
        # ============================================
        # 心电波形3(高位)   (245, 258]   ==>: 13
        # 心电波形3(低位)   (258, 308]   ==>: 50
        # ============================================
        # 心电波形4(高位)   (308, 321]   ==>: 13
        # 心电波形4(低位)   (321, 371]   ==>: 50
        # ============================================
        # 4 * 63 ==>: 252
        # ============================================
        # 1个字节有8位
        # 每个波形的高位占2两位，如下标为119的字节值，8位分别为(132 ~ 136] 4个波形提供高位
        # ============================================
        # 以波形1为例：(119, 182]
        # 假如下标119的值为：55，即：‭0011 0111‬，第0个波形值取(0, 2]的2位(11)
        # 假如下标119的值为：55，即：‭0011 0111‬，第1个波形值取(2, 4]的2位(01)
        # 假如下标119的值为：55，即：‭0011 0111‬，第2个波形值取(4, 6]的2位(11)
        # 假如下标119的值为：55，即：‭0011 0111‬，第3个波形值取(6, 8]的2位(00)

        # 则，(((data[119] & (0000 0011)) >>> 0) << 8) | (data[132] & 0xFF)
        # 则，(((data[119] & (0000 1100)) >>> 2) << 8) | (data[133] & 0xFF)
        # 则，(((data[119] & (0011 0000)) >>> 4) << 8) | (data[134] & 0xFF)
        # 则，(((data[119] & (1100 0000)) >>> 6) << 8) | (data[135] & 0xFF)

        # 共有4组，每组占63个字节，n记录是第几组，假如第0组的第9个值，
        # 即，
        # 高位为：data[(n * 63) + (i / 4) + start]  ==>: data[(0 * 63) + (8 / 4) + 119] = data[121]
        # (data[121] & WAVE_BIT[i % 4]) >>> MOVE[i % 4]
        #
        # 低位为：data[(n * 63) + 13 + start]  ==>: data[(0 * 63) + 13 + 119] = data[132]
        # (data[132] & 0xFF)

        # 高位 | 低位  ==> 波形值

        size = wave_len + high_len
        try:
            high = (
                (
                    (data[group * size + int(index / 4) + start] & 0xFF)
                    & _WAVE_BIT[index % 4]
                )
                >> _MOVE[index % 4]
            ) << 8
            low = data[group * size + high_len + index + start] & 0xFF
            return high | low
        except Exception as e:
            print(e)

    def convert_to_udp(
        self, device_id: str, src: list[int], start=0, packet_sn=0, timestamp=0
    ) -> bytearray:
        """
        转换成UDP数据包
        :param device_id: 设备ID，字节数组或字符串
        :param src: 数据(576字节)
        :param start: 开始读取的位置
        :param packet_sn: 包序号
        :param timestamp: 时间
        :return: 返回转换后的UDP数据包
        """
        dest = bytearray([0] * 545)
        # 包头
        dest[0] = 0x55
        dest[1] = 0xAA
        # 长度, 543
        dest[2] = 0x02
        dest[3] = 0x1F

        # 拷贝设备ID, 4 ~ 7
        # device_id =
        if isinstance(device_id, str):
            device_id = binascii.unhexlify(device_id)
        binary.arraycopy(device_id, 0, dest, 4, 4)

        # 类型
        dest[8] = 0x03

        # len: 2(head) + 2(length) + 4(deviceId) + 1(type) + 1(checkSum)
        binary.arraycopy(src, start, dest, 9, min(535, len(src) - start))

        if packet_sn > 0:
            # 包序号
            binary.arraycopy(
                binary.number_to_bytes(num=packet_sn, byte_size=4), 0, dest, 9, 4
            )

        if timestamp > 0:
            # 修改时间
            binary.arraycopy(
                binary.number_to_bytes(num=int(timestamp / 1000), byte_size=4),
                0,
                dest,
                13,
                4,
            )

        # 校验和
        dest[len(dest) - 1] = self.check_sum(dest)

        return dest

    def joint(
        self,
        pkg0: list[int] = None,
        pkg1: list[int] = None,
        pkg2: list[int] = None,
        pkg3: list[int] = None,
    ) -> list[int]:
        """
        拼包
        :param pkg0: 小包1
        :param pkg1: 小包2
        :param pkg2: 小包3
        :param pkg3: 小包4  已废弃
        :return:
        """
        if not pkg0 or not pkg1 or not pkg2:
            return None
        type = parser.get_packet_type(pkg0)
        data = [0] * 545
        # 包头(2) + 长度(2) + 设备ID(4) + 包类型(1) + 包序号(4) ==>: 13
        binary.arraycopy(pkg0, 0, data, 0, 13)  # total(0, 13]
        # 长度
        length = binary.number_to_bytes(num=len(data) - 2, byte_size=2)
        binary.arraycopy(length, 0, data, 2, len(length))
        # 设置类型
        data[8] = 0xF3 if type == 0x03 and pkg3 else 0x03
        # 时间(4), (14, 19)    p(13, 18) segment1.length =>: 197
        binary.arraycopy(pkg0, 14, data, 13, 6)  # 14 + 6 = 20
        # 数据, segment1(19, 69)(呼吸波型)   p(19, 118) segment1.length =>: 197
        binary.arraycopy(pkg0, 20, data, 19, 50)  # 20 + 50 = 70
        # 数据, segment1(70, 195)    p(119, 245) segment1.length =>: 197
        binary.arraycopy(pkg0, 70, data, 119, 126)  # 119 + 126 = 245
        # 数据, segment2(14, 189) segment2.length =>: 191
        binary.arraycopy(pkg1, 14, data, 245, 190 - 14)  # 245 + 125 = 370
        # 数据, segment1(140, 189)(腹呼吸波型)   p(69, 118) segment1.length =>: 197
        binary.arraycopy(pkg1, 140, data, 69, 50)  # 140 + 50 = 190
        # 空出一个字节
        # 370
        # 数据, segment3(14, 187) segment1.length =>: 188
        binary.arraycopy(pkg2, 14, data, 371, 187 - 14)  # 371 + 173 = 544

        # 拷贝流速仪数据
        if type == 0x03 and pkg3:
            # 数据, segment4(14, 139) segment1.length =>: 140
            binary.arraycopy(pkg3, 14, data, 544, 139 - 14)  # 544 + 125 = 669
        # 设置校验和(545/670)
        data[len(data) - 1] = parser.check_sum(data)

        return data

    def parse_zcenter(self, data: list) -> ZCenterPacket:
        """
        解析中央数据包
        :param data: 数据
        """
        try:
            if len(data) <= 20:
                return None

            zp = ZCenterPacket()
            zp.head = binary.bytes_to_hex(data[0:2])  # 包头
            zp.packageType = data[2] & 0xFF  # 类型
            zp.length = binary.bytes_to_number(data=data[3:5])  # 长度
            zp.orderNum = data[5] & 0xFF  # 床号
            zp.deviceId = binary.bytes_to_hex(data=data[6 : 6 + 4])  # 设备ID
            zp.packageSn = binary.bytes_to_number(data=data[10 : 10 + 4])  # 包序号
            zp.respList = binary.bytes_to_number_array(data=data[14 : 14 + 50], bit=16)
            zp.abdominalList = binary.bytes_to_number_array(
                data=data[64 : 64 + 50], bit=16
            )
            zp.ecgList = binary.bytes_to_number_array(
                data=data[114 : 114 + 400], bit=16
            )
            zp.spo2List = binary.bytes_to_number_array(data[514 : 514 + 50], bit=8)
            zp.hr = binary.bytes_to_number(data=data[564 : 564 + 2])
            zp.rr = data[566] & 0xFF
            zp.pulseRate = binary.bytes_to_number(data=data[567 : 567 + 2])
            zp.temperature = binary.bytes_to_number(data=data[569 : 569 + 2]) / 10.0
            zp.spo2 = data[571] & 0xFF
            zp.outBattery = data[572] & 0xFF
            zp.connAbnormal = data[573] & 0xFF
            zp.signalAbnormal = data[574] & 0xFF
            zp.otherAbnormal = data[575] & 0xFF
            zp.gesture = data[576] & 0xFF
            zp.wifiSignal = data[577] & 0xFF
            zp.calibration = data[578] & 0xFF
            zp.eiRatio = data[579] & 0xFF
            zp.caRatio = data[580] & 0xFF
            zp.tidalVolumeList = binary.bytes_to_number_array(
                data=data[581 : 581 + 50], bit=16
            )
            zp.hrAlarm = data[631] & 0xFF
            zp.acceleration = binary.bytes_to_number(data=data[632 : 632 + 2])
            zp.step = data[634] & 0xFF
            zp.sportTrends = data[635] & 0xFF
            zp.time = binary.bytes_to_number(data=data[636 : 636 + 4]) * 1.0
            zp.bpTime = binary.bytes_to_number(data=data[640 : 640 + 4])
            zp.systolic = binary.bytes_to_number(data=data[644 : 644 + 2])
            zp.diastolic = binary.bytes_to_number(data=data[646 : 646 + 2])
            zp.volume = binary.bytes_to_number(data=data[648 : 648 + 2])
            zp.circle = data[650] & 0xFF
            zp.spo2Battery = data[651] & 0xFF

            if len(data) >= 651 + 200:
                zp.chbr = binary.bytes_to_number_array(
                    data=data[652 : 652 + 100], bit=32, signed=True
                )
                zp.abbr = binary.bytes_to_number_array(
                    data=data[652 + 100 : 652 + 200], bit=32, signed=True
                )

            if len(data) >= 651 + 200:
                zp.x = binary.bytes_to_number_array(
                    data=data[852 : 852 + 50], bit=16, signed=False
                )
                zp.y = binary.bytes_to_number_array(
                    data=data[852 + 50 : 852 + 100], bit=16, signed=False
                )
                zp.z = binary.bytes_to_number_array(
                    data=data[852 + 100 : 852 + 150], bit=16, signed=False
                )

            return zp
        except Exception as e:
            logging.exception(e)

    def get_packet_size(self, file_path: str, raise_exception=False):
        """
        读取数据包长度

        Args:
            file_path: 文件路径
            raise_exception: 是否抛出异常

        Returns:
            返回读取的长度，如果无法获取则返回-1
        """
        try:
            file_size = os.path.getsize(file_path)

            # 检查576字节位置的数据包
            if file_size >= 576 * 3 and self._is_sorted_sn(file_path, 576, file_size):
                return 576

            # 检查676字节位置的数据包
            if file_size >= 676 * 3 and self._is_sorted_sn(file_path, 676, file_size):
                return 676

            return -1  # 无法获取长度

        except Exception as e:
            if raise_exception:
                raise Exception(str(e)) from e
            return -1

    def _is_sorted_sn(self, file_path: str, packet_size, file_size):
        """
        判断序列号是否按顺序排列

        Args:
            file_path: 文件路径
            packet_size: 数据包大小
            file_size: 文件总大小

        Returns:
            返回是否匹配
        """
        try:
            with open(file_path, "rb") as f:
                # 读取第一个数据包的前4个字节
                f.seek(packet_size)
                buf1 = f.read(4)
                if len(buf1) != 4:
                    return False
                sn1 = binary.bytes_to_number(buf1[0:4])

                # 读取第二个数据包的前4个字节
                f.seek(packet_size * 2)
                buf2 = f.read(4)
                if len(buf2) != 4:
                    return False
                sn2 = binary.bytes_to_number(buf2[0:4])

                # 读取第三个数据包的前4个字节
                f.seek(packet_size * 3)
                buf3 = f.read(4)
                if len(buf3) != 4:
                    return False
                sn3 = binary.bytes_to_number(buf3[0:4])

                return sn1 + 1 == sn2 and sn2 + 1 == sn3

        except Exception:
            return False

    def parse_che(
        self, che_file: str, start_sn: int = 0, end_sn: int = -1, handle=None
    ):
        """
        解析CHE
        :param che_file: CHE文件
        :param start_sn: 开始的包序号
        :param end_sn: 结束的包序号
        :param handle: 处理函数  def handle(hp: Packet, index: int, total: int): print(f"{hp}, {index} {total}")
        """
        pkgLen = self.get_packet_size(file_path=che_file, raise_exception=True)
        with open(che_file, "rb+") as f:
            che_header = parser.parse_header(f.read(pkgLen))
            che_header = {"deviceId": "01000001"} if che_header is None else che_header
            total = int(os.path.getsize(f.name) / pkgLen) - 1
            end_sn = end_sn if end_sn > start_sn else total
            for i in range(total):
                data = f.read(pkgLen)
                if start_sn <= i <= end_sn:
                    hp: Packet = parser.parse_packet(
                        data=data, device_id=che_header["deviceId"]
                    )
                    handle(hp, i, total)
                elif i > end_sn:
                    return

    def get_first_last_package(self, che_file: str):
        """
        获取CHE的第一个包和最后一个包
        :param che_file: CHE文件
        :return: 返回第一个包和最后一个包
        """
        pkgLen = self.get_packet_size(file_path=che_file, raise_exception=True)
        with open(che_file, "rb+") as f:
            che_header = parser.parse_header(f.read(pkgLen))
            che_header = {"deviceId": "01000001"} if che_header is None else che_header
            arr = []
            first: Packet = parser.parse_packet(
                data=f.read(pkgLen), device_id=che_header["deviceId"]
            )
            arr.append(first)
            f.seek((int(os.path.getsize(f.name) / pkgLen) - 1) * pkgLen)
            last: Packet = parser.parse_packet(
                data=f.read(pkgLen), device_id=che_header["deviceId"]
            )
            arr.append(last)
            return arr

    def get_first_package(self, che_file: str):
        """
        获取第一个包
        :param che_file: CHE文件
        :return: 返回CHE的第一个包
        """
        return self.get_first_last_package(che_file)[0]

    def get_last_package(self, che_file: str):
        """
        获取最后一个包
        :param che_file: CHE文件
        :return: 返回CHE的最后一个包
        """
        return self.get_first_last_package(che_file)[1]


class AlarmStatus:
    """异常状态"""

    @staticmethod
    def isEcgFallOff(zp: ZCenterPacket) -> bool:
        """心电导联状态"""
        return (zp.connAbnormal & 0b00000001) > 0

    @staticmethod
    def isSpo2FallOff(zp: ZCenterPacket) -> bool:
        """血氧连接脱落报警"""
        return (zp.connAbnormal & 0b00000010) > 0

    @staticmethod
    def getHrAlarm(zp: ZCenterPacket) -> int:
        """心率报警  0：无  1：低 2：高"""
        return zp.signalAbnormal & 0b00000011

    @staticmethod
    def getRrAlarm(zp: Packet) -> int:
        """呼吸率报警：0：无 1：低 2：高"""
        return (zp.signalAbnormal & 0b00001100) >> 2

    @staticmethod
    def getPlusRateAlarm(zp: Packet) -> int:
        """脉率率报警：0：无 1：低 2：高"""
        return (zp.signalAbnormal & 0b00110000) >> 4

    @staticmethod
    def getTemperatureAlarm(zp: Packet) -> int:
        """体温报警：0：无 1：低 2：高"""
        return (zp.signalAbnormal & 0b11000000) >> 6

    @staticmethod
    def isSpo2Alarm(zp: ZCenterPacket) -> bool:
        """血氧异常报警"""
        return (zp.otherAbnormal & 0b00000011) > 0

    @staticmethod
    def isDeviceOutBatteryAlarm(zp: ZCenterPacket) -> bool:
        """外部电池异常报警"""
        return (zp.otherAbnormal & 0b00001100) > 0

    @staticmethod
    def isSpo2BatteryAlarm(zp: ZCenterPacket) -> bool:
        return (zp.otherAbnormal & 0b11000000) > 0


# class CollectorDevice:
#     """采集器设备"""
#
#     def __init__(self, device_id, mac_address, ble_name):
#         self.device_id = device_id
#         self.mac_address = mac_address
#         self.ble_name = ble_name
#         self.last_sn = None
#         self.active_time = datetime.datetime.now()
#
#     def refresh_psn(self, sn):
#         """刷新包序号"""
#         self.last_sn = sn
#         self.active_time = datetime.datetime.now()


parser = Parser()
"""采集器解析器"""


class CmdGenerator:
    """指令生成器"""

    def generate(
        self, device_id: str | list[int] | bytes | bytearray, type: int, size: int
    ):
        """
        封装指令
        :param device_id: 设备ID
        :param type: 指令类型
        :param size: 总长度 -> 2包头 + 2长度 + 4设备ID + 1类型 + N payload + 1校验和
        :return:
        """
        cmd = [0] * size
        cmd[0] = 0x55
        cmd[1] = 0xAA
        cmd[2] = (size - 2) >> 8
        cmd[3] = size - 2
        # 4 ~ 7
        device_id = (
            binary.hex_to_bytes(device_id) if isinstance(device_id, str) else device_id
        )
        binary.arraycopy(device_id, 0, cmd, 4, 4)
        cmd[8] = type
        return cmd

    def wrap(
        self,
        device_id: str | list[int] | bytes,
        type: int,
        payload: list[int] | bytes | bytearray,
    ):
        """
        包装指令
        :param device_id: 设备ID
        :param type: 指令类型
        :param payload: 数据
        :return: 返回指令
        """
        cmd = self.generate(device_id, type, 10 + len(payload))
        binary.arraycopy(payload, 0, cmd, 9, len(payload))
        return parser.set_check_sum(cmd)

    def sync_time(self, device_id: str, timestamp: float = None):
        """
        时间同步
        :param device_id: 设备ID
        :param timestamp: 时间戳
        :return: 返回指令
        """
        timestamp = timestamp if timestamp else datetime.datetime.now().timestamp()
        time_bytes = binary.number_to_bytes(num=int(timestamp), byte_size=4)
        return self.wrap(device_id, 0x09, time_bytes)

    def delete(self, device_id: str):
        """
        删除存储的CHE
        :param device_id: 设备ID
        :return: 返回指令
        """
        return self.wrap(device_id, 0x0A, [0] * 4)

    def device_info(self, device_id: str):
        """
        设备信息
        :param device_id: 设备ID
        :return: 返回指令
        """
        return self.wrap(device_id, 0x11, binary.to_bytes(device_id))


cmdGenerator = CmdGenerator()
""" 指令生成器 """


########################################################################################################################
########################################################################################################################
########################################################################################################################


class Decoder:

    def __init__(self):
        self.buf: list[int] = []
        self.jointer = PacketJointer()
        pass

    def resolve(self, value: bytes | bytearray | list[int]) -> list[list[int]] | None:
        if value is None or len(value) == 0:
            return None
        buf = self.buf
        if len(buf) == 0 and parser.verify(value, checksum=True):
            return [value]  # 没有缓存，直接返回
        buf.extend(value)

        result: list[list[int]] = []
        max_retry = 100
        while len(buf) > 14 and max_retry > 0:
            max_retry -= 1
            if parser.is_head(buf):
                length = parser.length(buf) + 2
                if len(buf) < length:
                    return result  # 数据不足
                data = buf[:length]
                if parser.verify(value, checksum=True):
                    result.append(data)
                    del buf[:length]
                else:
                    del buf[:2]  # 删除包头
            else:
                del buf[0]
        return result

    def handle(self, value: bytes | bytearray | list[int]) -> None:
        try:
            result = self.resolve(value)
            if result and len(result) > 0:
                for packet in result:
                    device_id = parser.get_device_id(packet)
                    type = parser.get_packet_type(packet)
                    if type.is_data:
                        cp = self.jointer.add(data=packet)
                        if cp is not None:
                            data = cp.joint(useXyz16G=True)
                            self.on_data(data=data, device_id=device_id, type=type)
                        discards = self.jointer.pop_discard()
                        if discards is not None and len(discards) > 0:
                            for discard in discards:
                                self.on_discard(device_id=device_id, discard=discard)
                    else:
                        self.on_data(data=packet, device_id=device_id, type=type)
        except Exception as e:
            log.exception(e)

    def clear(self):
        del self.buf[:]
        self.jointer.clear()
        pass

    def on_data(self, data: list[int] | bytearray, device_id: str, type: PacketType):
        pass

    def on_discard(self, device_id: str, discard: CombinePacket):
        pass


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
        if not cp.type.is_realtime:
            return cp.pkg0 and size >= 3  # 不是实时包
        if cp.pkg0 and cp.pkg2:
            # 包数量，默认是3个(197/191//188)，流速仪是4个(197/191//188/140)，新版的三轴是4个(197/191/165/138)
            if len(cp.pkg2) == 165 and cp.pkg3 and len(cp.pkg3) == 138:
                return size >= 4
            return len(cp.pkg2) == 188  # 实时包
        return False

    def is_timeout(self):
        return datetime.datetime.now().timestamp() - self.rcv_at > 1.0

    def is_xyz16G(self):
        return (
            self.pkg2 and self.pkg3 and len(self.pkg2) == 165 and len(self.pkg3) == 138
        )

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

        if pkg0 is None:
            return None

        realtime: bool = cp.type.is_realtime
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
        binary.arraycopy(
            src=pkg0, src_pos=0, dest=packet, dest_pos=0, size=13
        )  # total(0, 13]
        # 长度
        length = binary.number_to_bytes(num=len(packet) - 2, byte_size=2)
        binary.arraycopy(
            src=length, src_pos=0, dest=packet, dest_pos=2, size=len(length)
        )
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
            rz = binary.bytes_to_number(
                data=[pkg2[14 + i + 100], pkg2[14 + i + 100 + 1]]
            )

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

    def lost_status(self):
        status = [self.sn, self.type]
        status.extend(
            [
                "NULL" if p is None else p[13]
                for p in [self.pkg0, self.pkg1, self.pkg2, self.pkg3]
            ]
        )
        return status


class PacketJointer(object):

    def __init__(self):
        self.packets: dict[int, CombinePacket] = dict()

    def clear(self):
        self.packets = dict()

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
        return self.packets.pop(cp.sn) if cp.verify() else None

    def pop_discard(self, timeout: float = 1.0):
        """
        丢弃超时的数据
        :param timeout: 超时时长，默认1秒
        :return: 返回超时的数据
        """
        discards = [
            cp
            for cp in self.packets.values()
            if datetime.datetime.now().timestamp() - cp.rcv_at >= timeout
        ]
        for d in discards:
            if d.sn in self.packets:
                del self.packets[d.sn]
        return discards


########################################################################################################################
########################################################################################################################
########################################################################################################################


class ZCenterClient(net.Udp):
    """中央台数据包"""

    def __init__(self, local_addr="", port=0, on_message=None, allowNone=False):
        """
        @param local_addr: 本地地址
        @param port: 监听的端口
        @param on_message: 接收消息，参数(zp, address, data)
        """
        super().__init__(local_addr=local_addr, port=port)
        self.remote = None
        self.device_patients = dict({})  # 设备和患者
        self.ward_code = None  # 病区号
        self.type = types[0]  # 类型、默认是患者

        def handle(data, address):
            if on_message is not None:
                zp = parser.parse_zcenter(data)
                if allowNone or zp:
                    on_message(zp, address, data)

        self.on_message = handle

    def send_at_time(self, remote=None):
        """按时发送数据"""
        remote = remote if remote is not None else self.remote
        if remote is None:
            raise Exception("remote不能为空!")

        def schedule_send():
            try:
                self.send(data=self.get_heartbeat(), address=remote)
            except Exception as e:
                log.exception(e)

        # 每秒执行一次
        looper.executor.schedule_at_fixed_rate(
            command=schedule_send,
            initial_delay=0,
            period=1,
            unit=looper.TimeUnit.SECONDS,
        )

    def get_heartbeat(self):
        hb_bytes = json.dumps(
            Heartbeat(
                type=self.type[2],
                person_id=(
                    list(self.device_patients.values())
                    if self.type[0] == "患者"
                    else []
                ),
                ward_code=self.ward_code if self.type[0] == "病区" else None,
                fkf=(
                    list(self.device_patients.values())
                    if self.type[0] == "肺康复"
                    else []
                ),
                breathing_training=(
                    list(self.device_patients.values())
                    if self.type[0] == "呼吸训练"
                    else []
                ),
            ).__dict__
        ).encode("utf-8")
        packet = [0] * (2 + 1 + 2 + len(hb_bytes))
        packet[0] = 0x12
        packet[1] = 0x26
        packet[2] = self.type[1]
        packet[3:5] = binary.number_to_bytes(num=5 + len(hb_bytes), byte_size=2)
        packet[5:] = hb_bytes
        feedback = bytes(packet)
        if log.isDebug():
            log.debug(f"发送心跳: {str(feedback)}")
        return feedback


class Heartbeat(object):
    """心跳包"""

    def __init__(
        self, type="heart", person_id=[], ward_code=None, fkf=[], breathing_training=[]
    ):
        self.type = type
        self.person_id = person_id
        self.ward_code = ward_code
        self.fkf = fkf
        self.breathing_training = breathing_training
        pass


types = [
    ("患者", 0x02, "heart"),  # 患者
    ("病区", 0x02, "heart"),  # 病区
    ("肺康复", 0x05, "fkf"),  # 肺康复
    ("呼吸训练", 0x07, "breathing_training"),  # 呼吸训练
]
"""
类型：患者 、 病区、肺康复、呼吸训练
"""
