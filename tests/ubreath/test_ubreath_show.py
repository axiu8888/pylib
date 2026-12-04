from matplotlib import pyplot as plt

import resample
from pylib import dateutils
from src.pylib import logger, IO, JsonEncoder
from src.pylib.hsrg import collector

log = logger.get_logger()


def find_file(dir, suffix: str, handle, onlyFirst=True):
    for file in IO.list_files(dir, only_file=True):
        if not file.endswith(suffix):
            continue
        handle(file)
        if onlyFirst:
            break
    pass


def find_CHE(cheDir: str, handle, starttime: str = None, endtime: str = None):
    def che_handle(che: str):
        log.info(f"CHE -->: {che}")
        with open(che, "rb+") as f:
            file_head = collector.parser.parse_header(f.read(576))
            log.info(f"{che},  {JsonEncoder.dumps(file_head)}")
            device_id = file_head["deviceId"] if file_head and "deviceId" in file_head else "11001234"
            st = int(dateutils.parseToLong(starttime) / 1000) if starttime else None
            et = int(dateutils.parseToLong(endtime) / 1000) if endtime else None
            while f.readable():
                data = f.read(576)
                if len(data) < 576 or not data:
                    break
                hp = collector.parser.parse_packet(data=data, device_id=device_id)
                if st and hp.time < st:
                    continue
                if et and hp.time > et:
                    continue
                handle(hp)
        pass

    find_file(cheDir, ".CHE", handle=che_handle, onlyFirst=True)
    pass


def test_show():
    # 数据目录
    data_dir = "E:/.tmp/cache/ubreath/20260918/16-59"

    if not IO.exist(f"{data_dir}/vc.json"):
        raise Exception(f"文件不存在: {data_dir}/vc.json")
    vcJson = IO.read_as_json(f"{data_dir}/vc.json")
    measure_curve_list0 = vcJson["measure_curve_list"][0]
    curve_list = measure_curve_list0["curve_list"]
    curve_list0 = curve_list[0] if len(curve_list) > 0 else None
    curve_list0_test_time = curve_list0["test_time"]
    curve_list0_points = curve_list0["points"]
    # test_time是结束时间
    endtime = dateutils.parseToLong(curve_list0_test_time) / 1000 + 1
    starttime = endtime - curve_list0_points[len(curve_list0_points) - 1][0]

    log.info(f"curve_list0_test_time: {curve_list0_test_time},  {dateutils.fmt(starttime)} ~ {dateutils.fmt(endtime)}")

    points = [[], []]

    def handle(hp: collector.Packet):
        points[0].extend(hp.rawRespList)
        points[1].extend(hp.rawAbdominalRespList)
        pass

    find_CHE(data_dir, handle=handle, starttime=dateutils.fmt(starttime), endtime=dateutils.fmt(endtime))
    # find_CHE(data_dir, handle=handle, starttime="2021-09-18", endtime="2021-09-19")
    points.append([v[1] * 5000 + 15000 for v in curve_list0_points])
    # plt.plot(points[0])
    # plt.plot(points[1])
    # plt.plot(points[2])

    maxLen = max(len(points[0]), len(points[2]))
    p0 = resample.resample(points[0], maxLen)
    p1 = resample.resample(points[1], maxLen)
    p2 = points[2]
    plt.plot(p0)
    plt.plot(p1)
    plt.plot(p2)

    # plt.plot(x, y, 'o--')
    plt.show()
    pass


if __name__ == "__main__":
    print("\n")

    test_show()

    pass
