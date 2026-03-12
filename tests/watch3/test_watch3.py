import json
import logging
import struct
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from build.lib.pylib import JsonEncoder
from src.pylib import IO, dateutils


# ---------- 辅助函数：字节解析（与 Java 逻辑一致） ----------
def _bytes_to_uint32_le(data: bytes, offset: int) -> int:
    """小端序 4 字节转无符号 32 位整数"""
    return int.from_bytes(data[offset:offset + 4], byteorder='little', signed=False)

def _bytes_to_uint32(data: bytes, offset: int, byteorder='big', signed=False) -> int:
    """小端序 4 字节转无符号 32 位整数"""
    return int.from_bytes(data[offset:offset + 4], byteorder=byteorder, signed=signed)


def _bytes_to_temperature(data: bytes, offset: int) -> float:
    """大端序 2 字节体温值（单位 0.1℃）"""
    raw = int.from_bytes(data[offset:offset + 2], byteorder='big', signed=False)
    return raw / 10.0


def _bytes_to_uint8(data: bytes, offset: int) -> int:
    """单字节无符号整数"""
    return data[offset]


def _bytes_to_int16_le_signed(data: bytes, offset: int) -> int:
    """小端序 2 字节有符号整数"""
    return int.from_bytes(data[offset:offset + 2], byteorder='little', signed=True)


def _parse_ppg_data(data: bytes, offset: int) -> List[int]:
    """
    解析 5 字节 PPG 数据，返回 [ppg1, ppg2] 两个 17 位整数。
    编码格式与 Java 代码完全一致。
    """
    b0 = data[offset]
    b1 = data[offset + 1]
    b2 = data[offset + 2]
    b3 = data[offset + 3]
    b4 = data[offset + 4]

    # PPG2 (17 bits)
    ppg2_high = (b0 & 0xFF) << 9
    ppg2_mid = (b1 & 0xFF) << 1
    ppg2_low = (b2 >> 7) & 0x01
    ppg2 = ppg2_high | ppg2_mid | ppg2_low

    # PPG1 (17 bits)
    ppg1_high = (b2 & 0x7F) << 10
    ppg1_mid = (b3 & 0xFF) << 2
    ppg1_low = (b4 >> 6) & 0x03
    ppg1 = ppg1_high | ppg1_mid | ppg1_low

    return [ppg1, ppg2]


# ---------- InfluxWatchesPacket 定义（用于 to_influx 转换） ----------
@dataclass
class InfluxWatchesPacket:
    """对应 Java 的 InfluxWatchesPacket（字段类型已适配 Python）"""
    time: int
    patientId: Optional[str]
    orgId: Optional[str]
    deviceId: Optional[str]
    deviceSn: Optional[int]
    mac: Optional[str]
    hr: int
    spo2: int
    temperature: float
    hrAlarm: int
    spo2Alarm: int
    tempAlarm: int
    ppg1: str      # JSON 字符串
    ppg2: str      # JSON 字符串
    x: str         # JSON 字符串
    y: str         # JSON 字符串
    z: str         # JSON 字符串
    xyz: str       # JSON 字符串
    saveTime: str  # 当前时间字符串


# ---------- HgWatchesPacket 定义 ----------
@dataclass
class HgWatchesPacket:
    """对应 Java 的 HgWatchesPacket，使用 dataclass 实现"""
    deviceSn: Optional[int] = None
    time_str: str = 0
    time: float = 0
    temperature: float = 0.0
    hr: int = 0
    spo2: int = 0
    # 所有数组字段默认长度为 25，用 field 避免共享引用
    ppg1: List[int] = field(default_factory=lambda: [0] * 25)
    ppg2: List[int] = field(default_factory=lambda: [0] * 25)
    x: List[int] = field(default_factory=lambda: [0] * 25)
    y: List[int] = field(default_factory=lambda: [0] * 25)
    z: List[int] = field(default_factory=lambda: [0] * 25)
    xyz: List[float] = field(default_factory=lambda: [0.0] * 25)
    hrAlarm: int = 0
    spo2Alarm: int = 0
    temperatureAlarm: int = 0

    def get_date_time(self) -> Optional[str]:
        """返回格式化的日期时间字符串（秒级时间戳 * 1000）"""
        if self.time > 0:
            # 模拟 DateFmtter.fmt(time * 1000) —— 这里使用常见格式
            dt = datetime.fromtimestamp(self.time)
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        return None

    def to_influx(self) -> InfluxWatchesPacket:
        """转换为 InfluxWatchesPacket 对象"""
        return InfluxWatchesPacket(
            time=self.time,
            patientId=self.patientId,
            orgId=self.orgId,
            deviceId=self.mac,
            deviceSn=self.deviceSn,
            mac=self.mac,
            hr=self.hr,
            spo2=self.spo2,
            temperature=self.temperature,
            hrAlarm=self.hrAlarm,
            spo2Alarm=self.spo2Alarm,
            tempAlarm=self.temperatureAlarm,
            ppg1=json.dumps(self.ppg1),
            ppg2=json.dumps(self.ppg2),
            x=json.dumps(self.x),
            y=json.dumps(self.y),
            z=json.dumps(self.z),
            xyz=json.dumps(self.xyz),
            saveTime=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

    @staticmethod
    def from_bytes(data: bytes) -> Optional['HgWatchesPacket']:
        """直接调用 HgWatchesDataParser.parse 的快捷方法"""
        return HgWatchesDataParser.parse(data)


# ---------- HgWatchesDataParser 定义 ----------
class HgWatchesDataParser:
    """华为手表蓝牙数据解析器（对应 Java 类）"""
    FRAME_SIZE = 283  # 完整数据帧字节数

    @staticmethod
    def parse(data: bytes) -> Optional[HgWatchesPacket]:
        """
        解析完整的蓝牙数据帧，返回 HgWatchesPacket 对象。
        如果数据长度不足，返回 None。
        """
        if data is None or len(data) < HgWatchesDataParser.FRAME_SIZE:
            return None

        packet = HgWatchesPacket()
        offset = 0

        # 可选的前缀：如果数据长度 = 283 + 2，则前两字节为设备序号（小端序）
        if len(data) == HgWatchesDataParser.FRAME_SIZE + 2:
            device_sn = struct.unpack('<H', data[0:2])[0]  # 小端序 2 字节无符号
            packet.deviceSn = device_sn
            offset += 2

        # 1. 时间戳（4 字节，小端序，与 Java 实际实现一致）
        packet.time = _bytes_to_uint32(data, offset) * 1.0
        packet.time_str = dateutils.fmt(packet.time)
        offset += 4

        # 2. 体温（2 字节，大端序）
        temp = _bytes_to_temperature(data, offset)
        if temp > 38:
            temp = 38.0
        packet.temperature = temp
        offset += 2

        # 3. 心率（1 字节）
        packet.hr = _bytes_to_uint8(data, offset)
        offset += 1

        # 4. 血氧（1 字节）
        spo2 = _bytes_to_uint8(data, offset)
        if spo2 > 100:
            spo2 = 100
        packet.spo2 = spo2
        offset += 1

        # 5. 解析 25 组 PPG + 加速度数据
        for i in range(25):
            # 解析 PPG（5 字节）
            ppg_values = _parse_ppg_data(data, offset)
            packet.ppg1[i] = ppg_values[0]
            packet.ppg2[i] = ppg_values[1]

            # 解析加速度（6 字节，小端序有符号）
            x = _bytes_to_int16_le_signed(data, offset + 5)
            y = _bytes_to_int16_le_signed(data, offset + 7)
            z = _bytes_to_int16_le_signed(data, offset + 9)
            packet.x[i] = x
            packet.y[i] = y
            packet.z[i] = z

            # 计算 xyz 合成值 (与 Java 逻辑一致)
            x2 = (x / 512.0) ** 2
            y2 = (y / 512.0) ** 2
            z2 = (z / 512.0) ** 2
            sum_sq = x2 + y2 + z2
            sqrt_val = abs(sum_sq) ** 0.5
            if sum_sq < 0:
                sqrt_val = -sqrt_val
            packet.xyz[i] = sqrt_val

            offset += 11  # 每组 11 字节

        return packet

    @staticmethod
    def is_valid_frame(data: bytes) -> bool:
        """检查数据帧是否完整（可添加更多校验）"""
        return data is not None and len(data) >= HgWatchesDataParser.FRAME_SIZE


if __name__ == '__main__':
    print("\n")

    path = 'E:/.tmp/cache/support/data_1766975143'
    with open(path, 'rb') as fr:
        while True:
            data = fr.read(HgWatchesDataParser.FRAME_SIZE)
            if data is None or len(data) <= 0:
                break
            else:
                packet = HgWatchesDataParser.parse(data)
                try:
                    print(f"{JsonEncoder.dumps2(packet.__dict__)}")
                except Exception as e:
                    logging.exception(e)
    pass