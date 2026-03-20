import time
from typing import Callable

import serial
from serial.tools import list_ports as lp, list_ports_common

from . import logger

log = logger.get_logger()


def bind(port: str, baudrate: int, timeout: float = 2.0, readsize: bool | int = True, callback: Callable[[serial.Serial, bytes | bytearray], None] = None, wait: float = 0.05):
    """
    监听端口
    :param port: 端口，如 COM3/COM5/COM7
    :param baudrate: 波特率: 4800、9600、14400、115200
    :param timeout: 超时时长
    :param readsize: 读取长度，如果为true，表示获取按换行读，则
    :param callback:
    :return:
    """
    if readsize is None or (isinstance(readsize, bool) and not readsize): raise ValueError("read_size不能为None或false, 可以为true或数值类型")
    ser: serial.Serial = None
    try:
        ser = serial.Serial(port, baudrate, timeout=timeout)
        if log.isDebug(): log.debug(f"打开串口, comport: {port}, baudrate: {baudrate}, readsize: {readsize}")
        readline = isinstance(readsize, bool) and readsize
        while True:
            data = ser.readline() if readline else ser.read(readsize)
            if data and len(data) > 0:
                callback(ser, data)
            # 可以加入短暂延时避免CPU占用过高
            time.sleep(wait)
    except serial.SerialException as e:
        log.error(f"串口错误: {e}")
        print_info()
    except KeyboardInterrupt:
        print("\n用户中断")
    except Exception as e:
        log.error(f"错误: {e}")
    finally:
        if ser and ser.is_open:
            ser.close()


def list_ports() -> list[list_ports_common.ListPortInfo]:
    """
    列出所有的串口
    """
    return lp.comports()


def find_device(vid=None, pid=None, serial_number=None, location=None) -> str:
    """
    查找对应的设备
    :param vid: 厂商ID
    :param pid: 产品ID
    :param serial_number: 串口号
    :param location: 位置
    :return: 返回查找到的设备
    """
    for port in list_ports():
        if vid is not None and port.vid != vid:
            continue
        if pid is not None and port.pid != pid:
            continue
        if serial_number is not None and port.serial_number != serial_number:
            continue
        if location is not None and port.location != location:
            continue
        return port.device
    return None


def list_ports_text():
    txt = ["=" * 120]
    ports = list_ports()
    txt.append(f"可用的串口列表，{len(ports)}个:")
    for port in ports:
        txt.append("=" * 60)
        txt.append(f"设备名 (Device)    : {port.device}")
        txt.append(f"名称 (name)        : {port.name}")
        txt.append(f"描述 (Description) : {port.description}")
        txt.append(f"硬件ID (HWID)      : {port.hwid}")
        txt.append(f"VID               : {port.vid}")
        txt.append(f"PID               : {port.pid}")
        txt.append(f"位置               : {port.location}")
        txt.append(f"序列号             : {port.serial_number}")
        # 其他可能用到的属性
        txt.append(f"制造商 (Manufacturer): {port.manufacturer}")
        txt.append(f"产品名 (Product)   : {port.product}")

        # 示例：根据描述筛选出Arduino设备
        # if 'Arduino' in port.description:
        #     txt.append(f"--> 找到目标设备: {port.device}")
        txt.append("=" * 60)
    txt.append("=" * 120)
    return "\n".join(txt)


def print_info():
    """打印串口信息"""
    print(list_ports_text())
    pass



