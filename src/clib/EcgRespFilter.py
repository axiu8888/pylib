import ctypes
import logging
import os
import platform

from src.pylib import IO, JsonEncoder

# public int hr;			//心率值
# public int arrhythmia;		//心律失常  0：无 ，其它类型
# public int[] ecgfilterList = new int[200];
# public int[] chDatafilter = new int[25];
# public int[] abDatafilter = new int[25];
# public int rr;			//呼吸频率
# public int SignalQualityflag;	//信号质量标志
#
# public int[] xyzOutList = new int[25];//三轴加速度拟合值
# public int gesture;	//姿势
#
# public int ecgsignalQualityflag;//心电信号质量标志
# public int[] chDataRaw = new int[25]; //原始胸呼吸信号处理后波形 -new add
# public int[] abDataRaw = new int[25];  //原始腹呼吸信号处理后波形 -new add



local_dir = os.getcwd()

os_name = platform.system()
lib_name: str = ""
if os_name == "Windows":
    lib_name = "src/clib/win32-x86-64/RT_ecg_resp.dll"
elif os_name == "Linux":
    lib_name = "src/clib/linux-x86-64/libRT_ecg_resp.so"
elif os_name == "Darwin":
    raise Exception("不支持MacOS")

lib_path = IO.filepath(f"{local_dir}/{lib_name}")
if not IO.exist(lib_name):
    lib_path = IO.filepath(f"{local_dir[: local_dir.rindex('pylib') + 5]}/{lib_name}")
logging.info(f"lib_path -->: {lib_path}")


# ---------------------------- 结构体定义 ----------------------------
class ParamsIn(ctypes.Structure):
    """
    与 Android JnaAlgorithmInterface.ParamsIn 一致：波形字段为结构体内嵌定长数组，
    processSignal 按 ParamsIn.ByValue 传参（非 POINTER 布局）。
    """

    _fields_ = [
        ("deviceId", ctypes.c_int),
        ("packageSn", ctypes.c_int),
        ("ecgList", ctypes.c_int * 200),
        ("ecgFlag", ctypes.c_int),
        ("ecgFs", ctypes.c_int),
        ("chData", ctypes.c_int * 25),
        ("abData", ctypes.c_int * 25),
        ("rspFlag", ctypes.c_int),
        ("xList", ctypes.c_int * 25),
        ("yList", ctypes.c_int * 25),
        ("zList", ctypes.c_int * 25),
    ]


class ParamsOut(ctypes.Structure):
    """对应 Java/Android ParamsOut.ByReference"""

    _fields_ = [
        ("hr", ctypes.c_int),
        ("arrhythmia", ctypes.c_int),
        ("ecgfilterList", ctypes.c_int * 200),
        ("chDatafilter", ctypes.c_int * 25),
        ("abDatafilter", ctypes.c_int * 25),
        ("rr", ctypes.c_int),
        ("SignalQualityflag", ctypes.c_int),
        ("xyzOutList", ctypes.c_int * 25),
        ("gesture", ctypes.c_int),
        ("ecgsignalQualityflag", ctypes.c_int),
        ("chDataRaw", ctypes.c_int * 25),
        ("abDataRaw", ctypes.c_int * 25),
    ]



lib = ctypes.CDLL(lib_path)
# Java: processSignal(ParamsIn.ByValue, ParamsOut.ByReference)
lib.processSignal.argtypes = [ParamsIn, ctypes.POINTER(ParamsOut)]
lib.processSignal.restype = ctypes.c_bool
lib.initDevice.argtypes = [ctypes.c_int]
lib.initDevice.restype = None
lib.freeDevice.argtypes = [ctypes.c_int]
lib.freeDevice.restype = None


def _as_signed_short_int_list(values):
    """与 Java List<Short> / numberToInts 一致"""
    return [ctypes.c_short(int(v)).value for v in values]


def _to_signed_short_list(values):
    return [ctypes.c_short(int(v)).value for v in values]


def _fill_int_array(dst, values):
    n = len(dst)
    for i in range(n):
        dst[i] = int(values[i]) if i < len(values) else 0


def _build_params_in(device_id, hp):
    params_in = ParamsIn()
    params_in.deviceId = int(device_id)
    params_in.packageSn = int(hp.packageSn)
    params_in.ecgFlag = int(hp.ecgConnState)
    params_in.ecgFs = 200
    params_in.rspFlag = int(hp.respConnState)
    _fill_int_array(params_in.ecgList, _as_signed_short_int_list(hp.ecgList))
    _fill_int_array(params_in.chData, hp.rawRespList)
    _fill_int_array(params_in.abData, hp.rawAbdominalRespList)
    _fill_int_array(params_in.xList, _as_signed_short_int_list(hp.xList))
    _fill_int_array(params_in.yList, _as_signed_short_int_list(hp.yList))
    _fill_int_array(params_in.zList, _as_signed_short_int_list(hp.zList))
    return params_in


class AlgorithmOutVo:
    """对应 Java AlgorithmOutVo"""

    def __init__(self):
        self.ecgList = []
        """ 过滤后的心电 """
        self.hr = 0
        """ 心率 """
        self.arrhythmia = 0
        """ 心律失常  0：无 ，其它类型 """
        self.rr = 0
        """ 呼吸率 """
        self.chList = []
        """ 过滤后的胸呼吸 """
        self.abList = []
        """ 过滤后的腹呼吸 """
        self.signalQualityFlag = 0
        """ 信号质量标志 """
        self.gesture = 0
        """ 姿势 """
        self.xyzList = []
        """ 三轴加速度拟合值 """
        self.ecgSignalQualityFlag = 0
        """ 心电信号质量标志 """
        self.chbr = []
        """ 原始胸呼吸信号处理后波形 """
        self.abbr = []
        """ 腹呼吸 """
        self.hr_alarm = 0
        """ 心率报警 """
        self.rr_alarm = 0
        """ 呼吸率报警 """
        self.spo2_alarm = 0
        """ 血氧报警 """


def process(device_id, hp, result=None):
    """
    与 Java EcgRespFilter.process(int deviceId, HardwarePackage hp, ...) 对齐。
    device_id 使用 binary.hex_to_number(deviceIdHex)，CHE 需先 convert_to_udp 再 parse_packet。
    """
    if result is None:
        result = AlgorithmOutVo()

    params_in = _build_params_in(device_id, hp)
    params_out = ParamsOut()
    ok = lib.processSignal(params_in, ctypes.byref(params_out))
    if not ok:
        raise RuntimeError(
            f"processSignal failed, deviceId={params_in.deviceId}, packageSn={params_in.packageSn}"
        )

    result.ecgList = _to_signed_short_list(params_out.ecgfilterList)
    result.hr = params_out.hr
    result.arrhythmia = 0
    result.rr = params_out.rr if params_out.rr > 0 else (result.rr if result.rr else 0)
    result.chList = list(params_out.chDatafilter)
    result.abList = list(params_out.abDatafilter)
    result.signalQualityFlag = params_out.SignalQualityflag
    result.gesture = params_out.gesture
    result.xyzList = list(params_out.xyzOutList)
    result.ecgSignalQualityFlag = params_out.ecgsignalQualityflag
    result.chbr = list(params_out.chDataRaw)
    result.abbr = list(params_out.abDataRaw)

    if hp.ecgConnState != 1:
        hp.ecgList = result.ecgList[:]

    return result


def process_che(che: str, print_log: bool = True, write_txt: bool = True):
    """
    处理CHE
    :param che:
    :param write_txt:
    :param print_log:
    :return:
    """
    from src.pylib import logger, binary
    from src.pylib.hsrg import collector

    log = logger.get_logger()
    fw = open(che.replace(".CHE", ".txt"), mode="w+", newline="\n") if write_txt else None

    with open(che, "rb+") as fr:
        file_head = collector.parser.parse_header(fr.read(576))
        device_id_hex = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        device_code = binary.hex_to_number(device_id_hex)
        lib.initDevice(device_code)
        while fr.readable():
            data = fr.read(576)
            if len(data) < 576 or not data:
                break

            udp = bytes(
                collector.parser.convert_to_udp(device_id_hex, list(data), start=0)
            )
            hp = collector.parser.parse_packet(data=udp, device_id=device_id_hex)
            ecgList = hp.ecgList
            result = process(device_code, hp)
            # msg = (
            #     f"time: {hp.deviceDate}"
            #     f", sn: {hp.packageSn}"
            #     f", ecgConnState: {hp.ecgConnState}"
            #     f" \necgList1: {JsonEncoder.dumps2(ecgList)}"
            #     f" \necgList2: {JsonEncoder.dumps2(result.__dict__['ecgList'])}"
            #     f" \nOldRespList: {JsonEncoder.dumps2(hp.__dict__['rawRespList'])}"
            #     f" \nChOutList: {JsonEncoder.dumps2(result.__dict__['chList'])}"
            # )
            msg = JsonEncoder.dumps2(result.__dict__)
            if print_log:
                log.info(msg)
            if fw is not None:
                fw.write(msg)
                fw.write("\n")

        lib.freeDevice(device_code)
    if fw is not None:
        fw.flush()
        fw.close()
    pass


