import binascii
import os
import ctypes
import platform

import numpy as np

from src.pylib import IO, utils, JsonEncoder

# 加载so
os_name = platform.system()
lib_name: str
if os_name == 'Windows':
    lib_name = IO.filepath(f'{os.getcwd()}/clib/AbnormalHr.dll').replace("/clib/clib", "/clib")
elif os_name == 'Linux':
    lib_name = IO.filepath(f'{os.getcwd()}/clib/libAbnormalHr.so').replace("/clib/clib", "/clib")
elif os_name == 'Darwin':
    raise Exception("不支持MacOS")

lib = ctypes.cdll.LoadLibrary(lib_name)
# 函数名
func = lib.getHeartRate
# 参数类型
func.argtypes = [ctypes.c_int,
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.c_int,
                 ctypes.c_bool * 12,
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int),
                 ctypes.POINTER(ctypes.c_int)
                 ]
# 返回类型
func.restype = ctypes.c_int



class ParamOut:
    def __init__(self,
                 I: [],
                 II: [],
                 III: [],
                 aVR: [],
                 aVL: [],
                 aVF: [],
                 V1: [],
                 V2: [],
                 V3: [],
                 V4: [],
                 V5: [],
                 V6: [],
                 r_peaks: [],
                 r_peaks_size: int,
                 beat_hr: [],
                 beat_type: [],
                 type: [],
                 arrhythmia_events: [],
                 ecg: [] = None,
                 ):
        self.I: [] = I
        self.II: [] = II
        self.III: [] = III
        self.aVR: [] = aVR
        self.aVL: [] = aVL
        self.aVF: [] = aVF
        self.V1: [] = V1
        self.V2: [] = V2
        self.V3: [] = V3
        self.V4: [] = V4
        self.V5: [] = V5
        self.V6: [] = V6
        self.r_peaks: [] = r_peaks
        self.r_peaks_size: int = r_peaks_size
        self.beat_hr: [] = beat_hr
        self.beat_type: [] = beat_type
        self.type: [] = type
        self.arrhythmia_events: [] = arrhythmia_events
        self.ecg: [] = ecg


def process1(ecg: []):
    """
    处理单导数据
    :param ecg: 心电
    :return: 返回结果
    """
    # 创建一个包含12个bool值的数组
    flags = ((ctypes.c_bool * 12))(True, False, False, False, False, False, False, False, False, False, False, False)
    # II = np.zeros(len(ecg)).astype(int).tolist()
    # III = np.zeros(len(ecg)).astype(int).tolist()
    # aVR = np.zeros(len(ecg)).astype(int).tolist()
    # aVL = np.zeros(len(ecg)).astype(int).tolist()
    # aVF = np.zeros(len(ecg)).astype(int).tolist()
    # V1 = np.zeros(len(ecg)).astype(int).tolist()
    # V2 = np.zeros(len(ecg)).astype(int).tolist()
    # V3 = np.zeros(len(ecg)).astype(int).tolist()
    # V4 = np.zeros(len(ecg)).astype(int).tolist()
    # V5 = np.zeros(len(ecg)).astype(int).tolist()
    # V6 = np.zeros(len(ecg)).astype(int).tolist()
    # return process0(flags, ecg, II, III, aVR, aVL, aVF, V1, V2, V3, V4, V5, V6)
    ignored = np.zeros(len(ecg)).astype(int).tolist()
    out = process0(flags, ecg, ignored, ignored, ignored, ignored, ignored, ignored, ignored, ignored, ignored, ignored, ignored)
    out.ecg = out.I
    fields = ['I', 'II', 'III', 'aVR', 'aVL', 'aVF', 'V1', 'V2', 'V3', 'V4', 'V5', 'V6']
    for field in fields:
        del out.__dict__[field]
    return out


def process12(I: [], II: [], III: [], aVR: [], aVL: [], aVF: [], V1: [], V2: [], V3: [], V4: [], V5: [], V6: []):
    """
    处理单导数据
    :param I: I
    :param II: II
    :param III: II
    :param aVR: aVR
    :param aVL: aVL
    :param aVF: aVF
    :param V1: V1
    :param V2: V2
    :param V3: V3
    :param V4: V4
    :param V5: V5
    :param V6: V6
    :return: 返回结果
    """
    # 创建一个包含12个bool值的数组
    flags = (ctypes.c_bool * 12)(True, True, True, True, True, True, True, True, True, True, True, True)
    out = process0(flags, I, II, III, aVR, aVL, aVF, V1, V2, V3, V4, V5, V6)
    return out


def process0(flags, I: [], II: [], III: [], aVR: [], aVL: [], aVF: [], V1: [], V2: [], V3: [], V4: [], V5: [], V6: []):
    id = ctypes.c_int(int(binascii.crc32(binascii.unhexlify(utils.md5_as_hex(utils.uuid())))))
    lib.initDevice(id)

    # 定义回调函数参数的结构体
    I = np.array(I).astype(int).tolist()
    in_size = len(I)
    in_size = ctypes.c_int(int(in_size))
    I = (ctypes.c_int * len(I))(*I)

    II = np.array(II).astype(int).tolist()
    II = (ctypes.c_int * len(II))(*II)

    III = np.array(III).astype(int).tolist()
    III = (ctypes.c_int * len(III))(*III)

    aVR = np.array(aVR).astype(int).tolist()
    aVR = (ctypes.c_int * len(aVR))(*aVR)

    aVL = np.array(aVL).astype(int).tolist()
    aVL = (ctypes.c_int * len(aVL))(*aVL)

    aVF = np.array(aVF).astype(int).tolist()
    aVF = (ctypes.c_int * len(aVF))(*aVF)

    V1 = np.array(V1).astype(int).tolist()
    V1 = (ctypes.c_int * len(V1))(*V1)

    V2 = np.array(V2).astype(int).tolist()
    V2 = (ctypes.c_int * len(V2))(*V2)

    V3 = np.array(V3).astype(int).tolist()
    V3 = (ctypes.c_int * len(V3))(*V3)

    V4 = np.array(V4).astype(int).tolist()
    V4 = (ctypes.c_int * len(V4))(*V4)

    V5 = np.array(V5).astype(int).tolist()
    V5 = (ctypes.c_int * len(V5))(*V5)

    V6 = np.array(V6).astype(int).tolist()
    V6 = (ctypes.c_int * len(V6))(*V6)

    out_peak = np.zeros(len(I)).astype(int)
    out_peak = (ctypes.c_int * len(out_peak))(*out_peak)
    out_peak_size = [0]
    out_peak_size_ptr = (ctypes.c_int * 1)(*out_peak_size)

    BeatHr = np.zeros(len(I)).astype(int)
    BeatHr = (ctypes.c_int * len(BeatHr))(*BeatHr)
    BeatType = np.zeros(len(I)).astype(int)
    BeatType = (ctypes.c_int * len(BeatType))(*BeatType)

    # 调用
    r = lib.getHeartRate(id, I, II, III, aVR, aVL, aVF, V1, V2, V3, V4, V5, V6, in_size,
                         flags,
                         out_peak, out_peak_size_ptr, BeatHr, BeatType)

    out_I = np.array(list(I)).tolist()
    out_II = np.array(list(II)).tolist()
    out_III = np.array(list(III)).tolist()
    out_aVR = np.array(list(aVR)).tolist()
    out_aVL = np.array(list(aVL)).tolist()
    out_aVF = np.array(list(aVF)).tolist()
    out_V1 = np.array(list(V1)).tolist()
    out_V2 = np.array(list(V2)).tolist()
    out_V3 = np.array(list(V3)).tolist()
    out_V4 = np.array(list(V4)).tolist()
    out_V5 = np.array(list(V5)).tolist()
    out_V6 = np.array(list(V6)).tolist()

    len_r_peaks = list(out_peak_size_ptr)[0]
    out_peaks = np.array(list(out_peak)).astype(int)[:len_r_peaks].tolist()

    out_BeatHr = np.array(list(BeatHr))[:len_r_peaks].tolist()
    out_BeatType = BeatType[:len_r_peaks]
    result = ParamOut(I=out_I,
                      II=out_II,
                      III=out_III,
                      aVR=out_aVR,
                      aVL=out_aVL,
                      aVF=out_aVF,
                      V1=out_V1,
                      V2=out_V2,
                      V3=out_V3,
                      V4=out_V4,
                      V5=out_V5,
                      V6=out_V6,
                      r_peaks=out_peaks,
                      r_peaks_size=len_r_peaks,
                      beat_hr=out_BeatHr,
                      beat_type=out_BeatType,
                      type=[_get_type(v) for v in out_BeatType],
                      arrhythmia_events=_find_ranges(out_BeatType, r_peaks=out_peaks)
                      )
    lib.freeDevice(id)
    return result


def _get_type(type):
    match type:
        case 1 | 2 | 3 | 9 | 14 | 17 | 18:
            return "N"
        case 4 | 5 | 6 | 7 | 8:
            return "S"
        case 10 | 11 | 12 | 13 | 15:
            return "V"
        case 16:
            return "X"
        case _:
            return "N"


def _find_ranges(arr: [], r_peaks: []):
    result = []
    if not arr:  # 如果数组为空，直接返回空列表
        return result

    start = 0  # 连续序列的开始索引
    for i in range(1, len(arr)):
        if _get_type(arr[i]) == 'N': continue
        # 如果当前元素与前一个元素不同，或者到达数组末尾
        if arr[i] != arr[i - 1] or i == len(arr) - 1:
            if i - start > 1 and arr[start] != 1:  # 确保是连续的序列且不是1
                result.append((arr[start], r_peaks[start], r_peaks[i - 1], None, None, _get_type(i)))
            elif i - start == 1 and arr[start] != 1:  # 单个元素且不是1
                result.append((arr[start], r_peaks[start], r_peaks[i - 1], None, None, _get_type(i)))
            start = i  # 更新开始索引

    return result


if __name__ == '__main__':
    print("\n")

    base_dir = './tmp/'

    for i in range(100):
        filename = f'{base_dir}/ecg_array12.json'
        ecg = utils.read_as_json(filename)
        result = process12(I=ecg['I'],
                           II=ecg['II'],
                           III=ecg['III'],
                           aVR=ecg['aVR'],
                           aVL=ecg['aVL'],
                           aVF=ecg['aVF'],
                           V1=ecg['V1'],
                           V2=ecg['V2'],
                           V3=ecg['V3'],
                           V4=ecg['V4'],
                           V5=ecg['V5'],
                           V6=ecg['V6'],
                           )

        # filename = f'{base_dir}/ecg.txt'
        # ecg = utils.read_as_json(filename)
        # result = process1(ecg=ecg)
        # filename = f'{base_dir}/ecg_raw111.txt'
        # lines = utils.read_lines(filename)
        # ecg = [int(line.split(",")[0]) for line in lines]
        # result = process1(ecg=ecg)

        print(f"{i} ==>: {JsonEncoder.dumps2(result.__dict__)}\n")

        IO.write_file(filename.replace(".json", "_out.json").replace(".txt", "_out.json"), JsonEncoder.dumps2(result.__dict__))
        break

    ...