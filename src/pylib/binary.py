"""2进制字符串"""

import binascii
import math

from .core import singleton

_BINARY_STR = (
    "0000",
    "0001",
    "0010",
    "0011",
    "0100",
    "0101",
    "0110",
    "0111",
    "1000",
    "1001",
    "1010",
    "1011",
    "1100",
    "1101",
    "1110",
    "1111",
)

_bits = [8, 16, 32, 64]


@singleton
class BinaryHelper(object):
    """
    二进制工具类
    """

    def __init__(self):
        pass

    def arraycopy(self, src, src_pos, dest, dest_pos, size):
        """拷贝字节数组"""
        for i in range(0, size):
            dest[dest_pos + i] = src[src_pos + i]
        return dest

    def hex_to_bytes(self, data: str) -> list[int]:
        """字节转16进制"""
        return [v for v in binascii.unhexlify(data)]

    def bytes_to_hex(self, data: list[int] | bytes | bytearray) -> str:
        """字节转16进制"""
        if isinstance(data, list):
            data = bytes(data)
        return binascii.hexlify(data).decode("utf-8").upper()

    def hex_to_number(self, data: str):
        """16进制字符串转换为int"""
        return self.bytes_to_number(binascii.unhexlify(data))

    def bytes_to_number(self,
                        data: list[int] | bytes | bytearray,
                        start=0,
                        size=0,
                        big_endian=True,
                        signed=False,
                        ):
        """
        字节转为数值
        :param data: 数据
        :param start: 开始的位置
        :param size: 计算的长度，为0表示全部计算
        :param big_endian: 字节顺序，大端/小端
        :param signed: 是否为有符号数值
        :return: 返回计算后的数值
        """
        v = 0
        if size <= 0:
            size = int(len(data) - start)

        if big_endian:
            if signed and ((data[start] & 0b10000000) >> 7) == 1:
                for i in range(size):
                    v <<= 8
                    v |= ~data[start + i] & 0xFF
                v = (-v) - 1
            else:
                for i in range(size):
                    v <<= 8
                    v |= data[start + i] & 0xFF
        else:
            if signed and ((data[len(data) - 1] & 0b10000000) >> 7) == 1:
                for i in reversed(range(size)):
                    v <<= 8
                    v |= ~data[start + i] & 0xFF
                v = (-v) - 1
            else:
                for i in reversed(range(size)):
                    v <<= 8
                    v |= data[start + i] & 0xFF
        return int(v)

    def number_to_bytes(self, num, byte_size: int, big_endian=True) -> bytes | list[int]:
        """
        数值转换成字节数组
        :param num: 数值
        :param byte_count: 字节数量
        :param big_endian: 是否为大端字节序，默认为True
        :return: 返回转换后的字节数组
        """
        # 大端字节顺序：高位在前，低位在后  数值先高字节位移，后低字节
        # 小端字节顺序：低位在前，高位在后  数值先取低字节，后高字节依次右移
        arr = [0] * int(byte_size)
        bits = int(byte_size * 8)
        for i in range(len(arr)):
            if big_endian:
                arr[i] = (num >> ((bits - 8) - i * 8)) & 0xFF
            else:
                arr[i] = (num >> (i * 8)) & 0xFF
        return arr

    def number_to_hex(self, num, byte_size, big_endian=True):
        """
        数值转换为16进制
        :param num:数值
        :param byte_size: 字节数量
        :param big_endian: 是否为大端存储
        :return: 返回16进制的字符串
        """
        return self.bytes_to_hex(self.number_to_bytes(num, byte_size, big_endian))

    def bytes_to_binary(self, data: [], start=0, size=0, split=None, split_len=1):
        """
        将字节转换二进制字符串，size为0标识从开始的部分，其后的数据全部转换
        :param data: 字节数组
        :param start: 开始的位置
        :param size: 读取的长度
        :param split: 分隔符
        :param split_len: 分割的长度
        :return: 返回转换后的二进制字符串
        """
        if size == 0:
            size = len(data) - start
        strbuilder = []
        for i in range(size):
            strbuilder.append(_BINARY_STR[(data[i] & 0xF0) >> 4])  # 高四位
            strbuilder.append(_BINARY_STR[data[i] & 0x0F])  # 低四位
            if split is not None and i % split_len == 0 and 0 < i < len(data) - 1:
                strbuilder.append(split)
        return strbuilder

    def bytes_to_number_array(self,
                              data: [],
                              bit: int,
                              big_endian=True,
                              signed=False,
                              skip_before=0,
                              skip_after=0,
                              ):
        if _bits.count(bit) <= 0:
            raise Exception("错误的字节位数(8/16/32/64): " + str(bit))

        count = math.floor(bit / 8)
        arr = [0] * math.floor(len(data) / (count + skip_before + skip_after))
        i, j = 0, 0
        while len(data) > i:
            i += skip_before
            arr[j] = self.bytes_to_number(
                data=data[i: i + count], big_endian=big_endian, signed=signed
            )
            i += skip_after + count
            j += 1
        return arr

    def str_to_binary_str(self, data: str):
        """字符串转换为字节数组"""
        return "".join([bin(ord(c))[2:].zfill(8) for c in data])

    def str_to_hex(self, data: str):
        return "".join([hex(ord(c))[2:].zfill(2) for c in data])

    def is_hex(self, data: str):
        if len(data) % 2 == 0:
            # for i in range(len(data)):
            #     if data[i]:
            return True
        return False

    def as_bytes(self, data):
        if data is None:
            return None
        elif isinstance(data, bytes) or isinstance(data, bytearray):
            return data
        elif isinstance(data, str):
            return bytes(data, encoding="utf-8")
        elif isinstance(data, list):
            return bytes(data)
        else:
            raise Exception(f"不支持的类型: {type(data)}")

    def as_buffer(self, value: bytes | bytearray | list[int]):
        if isinstance(value, bytes) or isinstance(value, bytearray):
            return memoryview(value)
        elif isinstance(value, list):
            return memoryview(bytearray(value))
        else:
            return None

    def hexdump(self, value: bytes | bytearray | list[int]):
        return self.bytes_to_hex(value)


binary = BinaryHelper()
""" 二进制工具 """
