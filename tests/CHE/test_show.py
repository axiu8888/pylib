import json

from matplotlib import pyplot as plt

from pylib import influx, dateutils
from src.pylib import logger, JsonEncoder, IO
from src.pylib.hsrg.collector import parser

log = logger.get_logger()


def split_che():
    che = "E:/.tmp/cache/CHE/拆分/01001106-2026_11_27-16_24_31.CHE"
    range_times = [None, dateutils.parseToLong("2026-11-28 06:20:48") / 1000]
    # range_times = [dateutils.parseToLong('2026-11-24 18:16:45') / 1000, dateutils.parseToLong('2026-11-24 18:26:04') / 1000]
    newcheFW = open(IO.newfile(che.replace(".CHE", "_new.CHE")), "wb+")
    with open(che, "rb+") as f:
        header_bytes = f.read(576)
        newcheFW.write(header_bytes)
        file_head = parser.parse_header(header_bytes)
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            if range_times[0] and hp.time < range_times[0]:
                continue
            if range_times[1] and hp.time > range_times[1]:
                continue

            newcheFW.write(data)

        newcheFW.flush()
        newcheFW.close()
    pass


def show_ecg22():
    che = "E:/develop/code/smwt-local/debug/01001587-2026_11_25-09_11_46.CHE"
    range_times = [None, None]
    # range_times = [dateutils.parseToLong('2026-11-24 18:16:45') / 1000, dateutils.parseToLong('2026-11-24 18:26:04') / 1000]
    with open(che, "rb+") as f:
        file_head = parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        points = [[]]
        lastSn = None
        lastTime = None
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            if range_times[0] and hp.time < range_times[0]:
                continue
            if range_times[1] and hp.time > range_times[1]:
                continue
            points[0].extend(hp.ecgList)
            if lastSn and hp.packageSn - lastSn > 1:
                log.info(f"出现丢包11, prevSn: {lastSn}, curSn: {hp.packageSn}, prevTime: {dateutils.fmt(hp.time)}, curTime: {dateutils.fmt(lastTime)}")
            if lastTime and hp.time - lastTime > 1:
                log.info(f"出现丢包22, prevSn: {lastSn}, curSn: {hp.packageSn}, prevTime: {dateutils.fmt(hp.time)}, curTime: {dateutils.fmt(lastTime)}")
            lastSn = hp.packageSn
            lastTime = hp.time
            log.info(f"time: {dateutils.fmt(hp.time)}, sn: {hp.packageSn}")

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_resp():
    che = "D:/develop/tools/simulator-windows/CHE_spo2/010004C3-2021_03_03-21_44_09.CHE"
    with open(che, "rb+") as f:
        file_head = parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        points = [[]]
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            points[0].extend(hp.rawRespList)

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_ecg():
    che = "D:/develop/tools/simulator-windows/CHE_spo2/010004C3-2021_03_03-21_44_09.CHE"
    with open(che, "rb+") as f:
        file_head = parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        points = [[]]
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            points[0].extend(hp.ecgList)

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_resp():
    che = "D:/develop/tools/simulator-windows/CHE_spo2/010004C3-2021_03_03-21_44_09.CHE"
    with open(che, "rb+") as f:
        file_head = parser.parse_header(f.read(576))
        log.info(f"{che},  {json.dumps(file_head)}")
        device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
        points = [[]]
        while f.readable():
            data = f.read(576)
            if len(data) < 576 or not data:
                break
            hp = parser.parse_packet(data=data, device_id=device_id)
            points[0].extend(hp.rawRespList)

        plt.plot(points[0])
        # plt.plot(x, y, 'o--')
        plt.show()
    ...


def show_spo2():

    # files = [che for che in IO.list_files('D:/develop/tools/simulator-windows/CHE_spo2', multi_level=True) if che.endswith(".CHE")]
    files = [che for che in IO.list_files("E:/.tmp/__Download/CHE", multi_level=True) if che.endswith(".CHE")]
    log.info(f"\n{'\n'.join(files)}")

    # dest_dir = 'E:/.tmp/cache/CHE/parse'
    dest_dir = "E:/.tmp/__Download/CHE/txt"
    for che in files:
        with open(che, "rb+") as reader:
            file_head = parser.parse_header(reader.read(576))
            log.info(f"{che},  {json.dumps(file_head)}")
            device_id = file_head["deviceId"] if "deviceId" in file_head else "11001234"
            spo2 = []
            while reader.readable():
                data = reader.read(576)
                if len(data) < 576 or not data:
                    break
                # hp = parser.parse_packet(data=data, device_id=device_id)
                # spo2.append(hp.spo2)
                spo2.append(data[517] & 0xFF)
            # log.info(f"spo2 ==>: {spo2}")
            IO.write_file(f'{dest_dir}/{IO.get_filename(che).replace(".CHE", ".txt")}', JsonEncoder.dumps2({"spo2": spo2, "header": file_head, "che": che}))

    ...


def show_influxdbLins():
    filepath = "E:/.tmp/tools/__报告导出的程序/数据/data/smwt__6beadfbca99241fbaddb41f6462269c5/influxdb/hs_wave_package.line"
    points = []
    IO.read_lines_handle(filepath, lambda line, ln: points.append(influx.LineProtocol.parse(line)), strip=True)
    ecgPoints = []
    idx = 0
    for p in points:
        fields = p.__dict__["fields"]
        ecgPoints.extend(JsonEncoder.loads(fields["ecg_points"]))
        log.info(f"[{idx}] point -> {JsonEncoder.dumps2(p.__dict__)}")
        idx += 1

    plt.plot(ecgPoints)
    # plt.plot(x, y, 'o--')
    plt.show()
    pass


if __name__ == "__main__":
    print("\n")

    split_che()
    # show_ecg22()
    # show_ecg()
    # show_resp()
    # show_spo2()
    # show_influxdbLins()

    ...
