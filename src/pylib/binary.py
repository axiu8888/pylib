"""

二进制工具

"""

import binascii
import math
from typing import Union, Optional, Literal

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


def arraycopy(src, src_pos, dest, dest_pos, size):
    """拷贝字节数组"""
    for i in range(0, size):
        dest[dest_pos + i] = src[src_pos + i]
    return dest


def hex_to_bytes(data: str) -> list[int]:
    """字节转16进制"""
    return [v for v in binascii.unhexlify(data)]


def bytes_to_hex(data: list[int] | bytes | bytearray) -> str:
    """字节转16进制"""
    if isinstance(data, list):
        data = bytes(data)
    return binascii.hexlify(data).decode("utf-8").upper()


def hex_to_number(data: str):
    """16进制字符串转换为int"""
    return bytes_to_number(binascii.unhexlify(data))


def bytes_to_number(
    data: list[int] | bytes | bytearray, start=0, size=0, big_endian=True, signed=False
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


def number_to_bytes(num, byte_size: int, big_endian=True) -> bytes | list[int]:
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


def number_to_hex(num, byte_size, big_endian=True):
    """
    数值转换为16进制
    :param num:数值
    :param byte_size: 字节数量
    :param big_endian: 是否为大端存储
    :return: 返回16进制的字符串
    """
    return bytes_to_hex(number_to_bytes(num, byte_size, big_endian))


def bytes_to_binary(data, start=0, size=0, split=None, split_len=1):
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


def bytes_to_number_array(
    data,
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
        arr[j] = bytes_to_number(
            data=data[i : i + count], big_endian=big_endian, signed=signed
        )
        i += skip_after + count
        j += 1
    return arr


def str_to_binary_str(data: str):
    """字符串转换为字节数组"""
    return "".join([bin(ord(c))[2:].zfill(8) for c in data])


def str_to_hex(data: str):
    return "".join([hex(ord(c))[2:].zfill(2) for c in data])


def is_hex(data: str):
    if len(data) % 2 == 0:
        # for i in range(len(data)):
        #     if data[i]:
        return True
    return False


def as_bytes(data):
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


def as_buffer(value: bytes | bytearray | list[int]):
    if isinstance(value, bytes) or isinstance(value, bytearray):
        return memoryview(value)
    elif isinstance(value, list):
        return memoryview(bytearray(value))
    else:
        return None


def hexdump(value: bytes | bytearray | list[int]):
    return bytes_to_hex(value)



"""
字节缓冲区，用于存储字节数据。
"""
class ByteBuf:
    def __init__(self, initial_capacity: int = 64):
        self._buf = bytearray(initial_capacity)
        self._r = 0          # 读指针
        self._w = 0          # 写指针
        self._mark: Optional[int] = None   # 读指针标记（用于回退）

    # ---------- 基础容量与指针管理 ----------
    def capacity(self) -> int:
        return len(self._buf)

    def readable_bytes(self) -> int:
        return self._w - self._r

    def writable_bytes(self) -> int:
        return len(self._buf) - self._w

    def _ensure_writable(self, size: int) -> None:
        """确保至少有 size 字节可写，不足则扩容（标记失效）"""
        if self.writable_bytes() >= size:
            return
        new_capacity = len(self._buf)
        while new_capacity - self._w < size:
            new_capacity = max(new_capacity * 2, 1)
        new_buf = bytearray(new_capacity)
        # 只复制有效数据（_r ~ _w）
        new_buf[:self.readable_bytes()] = self._buf[self._r:self._w]
        self._buf = new_buf
        self._w = self.readable_bytes()
        self._r = 0
        self._mark = None  # 标记失效

    def discard_read_bytes(self) -> None:
        """丢弃已读数据，将未读数据移至开头（标记失效）"""
        if self._r == 0:
            return
        if self._r == self._w:
            self._r = self._w = 0
            self._mark = None
            return
        self._buf[0:self.readable_bytes()] = self._buf[self._r:self._w]
        self._w = self.readable_bytes()
        self._r = 0
        self._mark = None

    # ---------- 标记与重置 ----------
    def mark_reader_index(self) -> None:
        """保存当前读指针位置"""
        self._mark = self._r

    def reset_reader_index(self) -> None:
        """将读指针恢复到最近一次 mark 的位置"""
        if self._mark is None:
            raise RuntimeError("No mark set")
        self._r = self._mark

    # ---------- 预览（不移动指针） ----------
    def preview(self, expected: bytes, offset: int = 0) -> bool:
        """判断接下来的字节是否等于 expected，不移动读指针。"""
        length = len(expected)
        if self.readable_bytes() - offset < length:
            return False
        return memoryview(self._buf)[self._r + offset:self._r  + offset + length] == expected

    # ---------- 顺序写 ----------
    def write_bytes(self, data: Union[bytes, bytearray, memoryview]) -> None:
        length = len(data)
        self._ensure_writable(length)
        self._buf[self._w:self._w + length] = data
        self._w += length

    def write_byte(self, b: int) -> None:
        self._ensure_writable(1)
        self._buf[self._w] = b
        self._w += 1

    def write_int(self, value: int, size: int = 4, byteorder: Literal["little", "big"] = "big") -> None:
        self._ensure_writable(size)
        self._buf[self._w:self._w + size] = value.to_bytes(size, byteorder)
        self._w += size

    # ---------- 顺序读 ----------
    def read_bytes(self, length: int) -> bytes:
        if length > self.readable_bytes():
            raise IndexError("readable bytes不足")
        data = bytes(self._buf[self._r:self._r + length])
        self._r += length
        return data

    def read_byte(self) -> int:
        if self.readable_bytes() < 1:
            raise IndexError("readable bytes不足")
        b = self._buf[self._r]
        self._r += 1
        return b

    def read_int(self, size: int = 4, byteorder: Literal["little", "big"] = "big") -> int:
        if self.readable_bytes() < size:
            raise IndexError("readable bytes不足")
        val = int.from_bytes(self._buf[self._r:self._r + size], byteorder)
        self._r += size
        return val

    # ---------- 跳过字节（只移动读指针） ----------
    def skip_bytes(self, length: int) -> None:
        """跳过指定长度的字节，即向前移动读指针。如果可读字节不足，抛出 IndexError。"""
        if length > self.readable_bytes():
            raise IndexError("not enough readable bytes to skip")
        self._r += length

    # ---------- 随机访问（不移动指针） ----------
    def get_byte(self, index: int) -> int:
        if index < 0 or index >= self._w:
            raise IndexError("index out of range")
        return self._buf[index]

    def set_byte(self, index: int, value: int) -> None:
        if index < 0 or index >= self._w:
            raise IndexError("index out of range")
        self._buf[index] = value

    def get_bytes(self, index: int, length: int) -> bytes:
        if index < 0 or index + length > self._w:
            raise IndexError("index out of range")
        return bytes(self._buf[index:index + length])

    # ---------- 指针查看 ----------
    def reader_index(self) -> int:
        return self._r

    def writer_index(self) -> int:
        return self._w

    def clear(self) -> None:
        self._r = self._w = 0
        self._mark = None

    def __repr__(self):
        return f"ByteBuf(r={self._r}, w={self._w}, cap={len(self._buf)}, data={bytes(self._buf[self._r:self._w])!r})"
