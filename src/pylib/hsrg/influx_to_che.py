import json

from .. import logger, binary, IO, influx

log = logger.get_logger()


class ChePacket(object):
    time: float
    """ 时间(毫秒) """
    package_sn: int
    """ 包序号 """
    ecg_conn_state: int
    """ 心电导联状态 """
    ecg_points: list[int]
    """ 心电 """
    ecg_conn_state: int
    """ 心电导联状态 """
    resp_conn_state: int
    """ 胸呼吸导联状态 """
    resp_points: list[int]
    """ 胸呼吸 """
    abdomina_conn_state: int
    """ 腹呼吸导联状态 """
    abdominal_resp_points: list[int]
    """ 腹呼吸 """
    x_points: list[int]
    """ x轴 """
    y_points: list[int]
    """ y轴 """
    z_points: list[int]
    """ Z轴 """
    spo2_points: list[int]
    """ 血氧波形 """
    spo2: int
    """ 血氧值 """
    temperature: int
    """ 体温(三位) """
    temperature_time: float
    # """ 体温时间(毫秒) """
    device_battery: int
    """ 电池电量 """
    device_out_battery: int
    """ 外部电池电量 """
    plus_rate: int
    """ 脉率 """
    spo2_battery: int
    """ 血氧电量 """
    spo2_conn_state: int
    """ 血氧连接状态 """
    spo2_probe_conn_state: int
    """ 血氧探头状态 """
    spo2_signal: int
    """ 血氧信号 """
    wifi_signal: int
    """ WiFi信号 """

    def __init__(self):
        self.time: float = 0
        """ 时间(毫秒) """
        self.package_sn: int = 0
        """ 包序号 """
        self.ecg_conn_state: int = 0
        """ 心电导联状态 """
        self.ecg_points: list[int] = []
        """ 心电 """
        self.ecg_conn_state: int = 0
        """ 心电导联状态 """
        self.resp_conn_state: int = 0
        """ 胸呼吸导联状态 """
        self.resp_points: list[int] = []
        """ 胸呼吸 """
        self.abdomina_conn_state: int = 0
        """ 腹呼吸导联状态 """
        self.abdominal_resp_points: list[int] = []
        """ 腹呼吸 """
        self.x_points: list[int] = []
        """ x轴 """
        self.y_points: list[int] = []
        """ y轴 """
        self.z_points: list[int] = []
        """ Z轴 """
        self.spo2_points: list[int] = []
        """ 血氧波形 """
        self.spo2: int = 0
        """ 血氧值 """
        self.temperature: int = 0
        """ 体温(三位) """
        self.temperature_time: float = 0
        # """ 体温时间(毫秒) """
        self.device_battery: int = 0
        """ 电池电量 """
        self.device_out_battery: int = 0
        """ 外部电池电量 """
        self.plus_rate: int = 0
        """ 脉率 """
        self.spo2_battery: int = 0
        """ 血氧电量 """
        self.spo2_conn_state: int = 0
        """ 血氧连接状态 """
        self.spo2_probe_conn_state: int = 0
        """ 血氧探头状态 """
        self.spo2_signal: int = 0
        """ 血氧信号 """
        self.wifi_signal: int = 0
        """ WiFi信号 """


def to_bytes(cp: ChePacket) -> list[int] | bytes | bytearray:
    data = [0] * 576

    binary.arraycopy(
        binary.number_to_bytes(int(cp.package_sn), 4), 0, data, 0, 4
    )  # 包序号, 0-3
    binary.arraycopy(
        binary.number_to_bytes(int(cp.time), 4), 0, data, 4, 4
    )  # 时间, 4-9, 忽略时间的后2个字节
    # 胸呼吸
    for i in range(len(cp.resp_points)):
        j = 10 + i * 2
        data[j] = (cp.resp_points[i] >> 8) & 0xFF
        data[j + 1] = cp.resp_points[i] & 0xFF
    # 腹呼吸
    for i in range(len(cp.abdominal_resp_points)):
        j = 60 + i * 2
        data[j] = (cp.abdominal_resp_points[i] >> 8) & 0xFF
        data[j + 1] = cp.abdominal_resp_points[i] & 0xFF

    ecg = cp.ecg_points
    copy_high_low(ecg, 0, data, 110, 50)
    copy_high_low(ecg, 50, data, 110 + 63, 50)
    copy_high_low(ecg, 100, data, 110 + 63 + 63, 50)
    copy_high_low(ecg, 150, data, 110 + 63 + 63 + 63, 50)

    # 三轴
    # x轴 362
    copy_high_low(cp.x_points, 0, data, 362, 25)
    # y轴 394
    copy_high_low(cp.y_points, 0, data, 394, 25)
    # z轴 426
    copy_high_low(cp.z_points, 0, data, 426, 25)

    # 血氧波形 458
    for i in range(len(cp.spo2_points)):
        data[458 + i] = cp.spo2_points[i] & 0xFF
    # 体温时间 508
    binary.arraycopy(binary.number_to_bytes(cp.temperature_time, 4), 0, data, 508, 4)
    # data[512] = # 参数高位 512
    data[513] = (cp.spo2_signal & 0xFF) if cp.spo2_signal else 0  # 血氧信号强度
    data[514] = (cp.resp_conn_state & 0xFF) if cp.resp_conn_state else 0  # 胸呼吸系数
    data[515] = (
        (cp.abdomina_conn_state & 0xFF) if cp.abdomina_conn_state else 0
    )  # 腹呼吸系数
    data[516] = (cp.temperature & 0xFF) if cp.temperature else 0  # 体温低位
    data[517] = (cp.spo2 & 0xFF) if cp.spo2 else 0  # 血氧饱和度

    # 设备状态 518
    # 0 为正常 1 为告警 开机标志在开机第一包数据该位置 1,其他数据包该位置 0时间设置标志开机置 1,在接收到时间设备指令后置 0.
    # 0bit 心电导联脱落标志
    # 1bit 血氧探头脱落标志
    # 2bit 体温连接断开标志
    # 3bit 血氧连接断开标志
    # 4bit 血压连接断开标志
    # 5bit 流速仪连接断开标志
    # 6bit 时间设置标志
    # 7bit 开机标志

    # 状态开关 520
    # 0bit 蓝牙连接断开
    # 1bit 蓝闪锂电池电量低绿闪
    # 2bit 锂电池电量低震动
    # 3bit 蓝牙设备电量低绿闪
    # 4bit 蓝牙体温计开关位
    # 5bit 蓝牙血氧计开关位
    # 6bit 蓝牙血压计开关位
    # 7bit 蓝牙流速仪开关位

    data[521] = 1  # 电量类型 521
    # 0：内部电池
    # 1：外部电池
    # 2：体温计电池
    # 3：血氧计电池
    # 4：血压计电池
    # 5：流速仪
    data[522] = cp.device_out_battery & 0xFF

    # WiFi信号强度 523
    data[523] = cp.wifi_signal & 0xFF
    # 脉率 524
    data[524] = cp.plus_rate & 0xFF

    return data


def copy_high_low(src, src_pos, dest, dest_pos, length):
    # 计算高位数组的大小
    high_size = (0 if int(length % 4) == 0 else 1) + int(length / 4)
    high = bytearray(high_size)  # 高位缓存
    low = bytearray(length)  # 低位缓存

    # 将高位和低位数据分别填充到高、低字节数组中
    for i in range(length):
        high[int(i / 4)] |= (src[src_pos + i] >> 8) << ((i % 4) * 2) & 0xFF
        low[i] = src[src_pos + i] & 0xFF

    # 将高位和低位数据写入目标数组的指定位置
    dest[dest_pos : dest_pos + high_size] = high
    dest[dest_pos + high_size : dest_pos + high_size + length] = low


def create_header(deviceId: str, is1A: bool):
    device_id_hex = binary.bytes_to_hex(deviceId.encode("utf-8"))
    if is1A:
        header = f"53656E734563686F5F3541342E305F56312E302E305F4669726D5665723A56312E332E325F486172645665723A56312E302E305F49443A{device_id_hex}5F526573703A312D31366269742D3235487A5F4563673A31306269742D323030487A5F33417865733A31306269742D3235487A5F53704F323A376269742D3530487A5F00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000C066B5548DCC11000138"
    else:
        header = f"53656E734563686F5F3541342E305F56312E302E305F4669726D5665723A56312E312E305F486172645665723A56322E332E305F49443A{device_id_hex}5F526573703A312D31366269742D3235487A5F4563673A31306269742D323030487A5F33417865733A31306269742D3235487A5F53704F323A376269742D3530487A5F0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
    return binary.hex_to_bytes(header)


def to_che(dir: str, deviceId: str, che: str):
    hs_base_package = dict()

    def bp_handle(line, index):
        lp = influx.LineProtocol.parse(line)
        hs_base_package[int(lp.time)] = lp.fields
        ...

    IO.read_lines_handle(f"{dir}/hs_base_package.line", handle=bp_handle)

    fw = open(f"{che}", "wb+")
    fw.write(create_header(deviceId, is1A=deviceId.startswith("1")))

    def wp_handle(line, index):
        try:
            lp = influx.LineProtocol.parse(line)
            bp = hs_base_package[int(lp.time)] if lp.time in hs_base_package else None
            if bp:
                lp.fields.update(bp)

            cp = ChePacket()
            cp.time = lp.time
            cp.__dict__.update(lp.fields)

            for key in [k for k, v in cp.__dict__.items() if k.endswith("_points")]:
                cp.__dict__[key] = json.loads(cp.__dict__[key])

            data = to_bytes(cp)
            fw.write(bytearray(data))
        except Exception as e:
            log.info(f"\n {line}\n", e)
            raise e
        ...

    IO.read_lines_handle(f"{dir}/hs_wave_package.line", handle=wp_handle)

    fw.flush()
    fw.close()

    return che
