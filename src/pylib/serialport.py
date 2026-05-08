
from __future__ import annotations

import asyncio
import logging

import serial
from serial.tools import list_ports as lp, list_ports_common

from . import logger, binary, looper

log = logger.get_logger()


class SerialPortListener:

    def __init__(self, log_level=logging.DEBUG):
        self.log_level = log_level
        pass

    def on_open(self, ser: SerialPort):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[serialport] on_open, {ser.port}:{ser.baudrate}")
        pass

    def on_data(self, ser: SerialPort, data: bytes | bytearray):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[serialport] {ser.port}:{ser.baudrate}, on_data, data[{len(data)}]: {binary.bytes_to_hex(data)}")
        pass

    def on_close(self, ser: SerialPort):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[serialport] {ser.port}:{ser.baudrate}, on_close...")
        pass

class SerialPort(serial.Serial):
    
    def __init__(self,
                 listener: SerialPortListener,
                 port=None,
                 baudrate=9600,
                 bytesize=serial.EIGHTBITS,
                 parity=serial.PARITY_NONE,
                 stopbits=serial.STOPBITS_ONE,
                 timeout=None,
                 xonxoff=False,
                 rtscts=False,
                 write_timeout=None,
                 dsrdtr=False,
                 inter_byte_timeout=None,
                 exclusive=None,
                 readsize: bool | int = True,
                 wait: float = 0.05,
                 **kwargs):
        super().__init__(port=port,
                         baudrate=baudrate,
                         bytesize=bytesize,
                         parity=parity,
                         stopbits=stopbits,
                         timeout=timeout,
                         xonxoff=xonxoff,
                         rtscts=rtscts,
                         write_timeout=write_timeout,
                         dsrdtr=dsrdtr,
                         inter_byte_timeout=inter_byte_timeout,
                         exclusive=exclusive,
                         **kwargs,
                         )
        self.listener = listener

        myself = self
        async def run():
            try:
                if log.isDebug(): log.debug(f"打开串口, comport: {port}, baudrate: {baudrate}, readsize: {readsize}")
                if listener: listener.on_open(myself)
                readline = isinstance(readsize, bool) and readsize
                while True:
                    data = myself.readline() if readline else myself.read(readsize)
                    if data and len(data) > 0:
                        if listener: listener.on_data(myself, data)
                    # 可以加入短暂延时避免CPU占用过高
                    await asyncio.sleep(wait)
            except serial.SerialException as e:
                log.error(f"串口错误: {e}")
                log.warning(f"{list_ports_text()}")
            except KeyboardInterrupt:
                log.warning("\n用户中断")
            except Exception as e:
                log.error(f"错误: {e}")
            finally:
                if myself.is_open:
                    myself.close()
        looper.run(run())
        pass



# def bind(port: str,
#          baudrate: int,
#          timeout: float = 2.0,
#          readsize: bool | int = True,
#          listener: SerialPortListener = None,
#          wait: float = 0.05):
#     """
#     监听端口
#     :param port: 端口，如 COM3/COM5/COM7
#     :param baudrate: 波特率: 4800、9600、14400、115200
#     :param timeout: 超时时长
#     :param readsize: 读取长度，如果为true，表示获取按换行读，则
#     :param callback:
#     :return:
#     """
#     if readsize is None or (isinstance(readsize, bool) and not readsize): raise ValueError("read_size不能为None或false, 可以为true或数值类型")
#     ser: SerialPort = None
#     try:
#         ser = SerialPort(port, baudrate, timeout=timeout)
#         if log.isDebug(): log.debug(f"打开串口, comport: {port}, baudrate: {baudrate}, readsize: {readsize}")
#         if listener: listener.on_open(ser)
#         readline = isinstance(readsize, bool) and readsize
#         while True:
#             data = ser.readline() if readline else ser.read(readsize)
#             if data and len(data) > 0:
#                 if listener: listener.on_data(ser, data)
#             # 可以加入短暂延时避免CPU占用过高
#             time.sleep(wait)
#     except serial.SerialException as e:
#         log.error(f"串口错误: {e}")
#         print_info()
#     except KeyboardInterrupt:
#         print("\n用户中断")
#     except Exception as e:
#         log.error(f"错误: {e}")
#     finally:
#         if ser and ser.is_open:
#             ser.close()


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



