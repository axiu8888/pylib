import os
import struct

from src.pylib import binary


def read_packet_size(file_path, raise_exception=False):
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
        if file_size >= 576 * 3 and _is_sorted_sn(file_path, 576, file_size):
            return 576

        # 检查676字节位置的数据包
        if file_size >= 676 * 3 and _is_sorted_sn(file_path, 676, file_size):
            return 676

        return -1  # 无法获取长度

    except Exception as e:
        if raise_exception:
            raise Exception(str(e)) from e
        return -1


def _is_sorted_sn(file_path, packet_size, file_size):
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


# 更高效的版本，使用内存映射处理超大文件
def read_packet_size_mmap(file_path, raise_exception=False):
    """
    使用内存映射方式读取数据包长度（适合超大文件）
    """
    try:
        file_size = os.path.getsize(file_path)

        import mmap

        with open(file_path, "rb") as f:
            with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                # 检查576字节位置
                if file_size >= 576 * 3 + 4:
                    if check_sequence_mmap(mm, 576):
                        return 576

                # 检查676字节位置
                if file_size >= 676 * 3 + 4:
                    if check_sequence_mmap(mm, 676):
                        return 676

        return -1

    except Exception as e:
        if raise_exception:
            raise Exception(str(e)) from e
        return -1


def check_sequence_mmap(mmap_obj, packet_size):
    """
    使用内存映射检查序列号
    """
    try:
        # 读取第一个序列号
        pos1 = packet_size
        sn1 = struct.unpack(">I", mmap_obj[pos1 : pos1 + 4])[0]

        # 读取第二个序列号
        pos2 = packet_size * 2
        sn2 = struct.unpack(">I", mmap_obj[pos2 : pos2 + 4])[0]

        # 读取第三个序列号
        pos3 = packet_size * 3
        sn3 = struct.unpack(">I", mmap_obj[pos3 : pos3 + 4])[0]

        return sn1 + 1 == sn2 and sn2 + 1 == sn3

    except Exception:
        return False


def test():
    # 测试文件
    test_file = "E:/.tmp/cache/support/CHE/段小实 17 178 70.CHE"

    # 方法1: 普通文件读取（适合大多数情况）
    try:
        packet_size = read_packet_size(test_file, raise_exception=True)
        print(f"数据包长度: {packet_size}")
    except Exception as e:
        print(f"错误: {e}")

    # 方法2: 内存映射（适合超大文件）
    try:
        packet_size = read_packet_size_mmap(test_file, raise_exception=False)
        print(f"使用内存映射读取的数据包长度: {packet_size}")
    except Exception as e:
        print(f"内存映射错误: {e}")
