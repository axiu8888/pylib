import matplotlib.pyplot as plt

from src.pylib import utils, logger, JsonEncoder, IO, dateutils, excel
from src.pylib.influx import InfluxDBClient, LineProtocol

log = logger.get_logger()


cfg = utils.load_config("conf.ini", dev=True)
influxdb_conf = {
    "host": utils.get_option(cfg, "influxdb", "host"),
    "port": utils.get_option(cfg, "influxdb", "port"),
    "username": utils.get_option(cfg, "influxdb", "username"),
    "password": utils.get_option(cfg, "influxdb", "password"),
    "db": utils.get_option(cfg, "influxdb", "db"),
}
log.info(f"  influxdb_conf  \n{JsonEncoder.dumps(influxdb_conf)}")

influxdb_client = InfluxDBClient.connect(influxdb_conf)


def test_accsteps():
    sql = "SELECT * FROM hs_accsteps_point WHERE time >= '2025-12-19T10:36:42Z' AND time <= '2025-12-19T10:46:08Z' AND patient_id::tag = '3ff3ecbb34be4f2893fd921625b2430c'"
    rs = influxdb_client.query(sql)
    points = influxdb_client.get_points(rs)
    for p in points:
        log.info(f"point -> {JsonEncoder.dumps2(p.__dict__)}")
    pass


def show_smwt():

    # time_range = ['575a48f1090842f496500dabbb3bba38', int(dateutils.parse('2026-10-22 15:47:11').timestamp() * 1000), int(dateutils.parse('2026-10-22 15:53:11').timestamp() * 1000)]
    time_range = ["575a48f1090842f496500dabbb3bba38", int(dateutils.parse("2026-10-22 15:46:09").timestamp() * 1000), int(dateutils.parse("2026-10-22 15:54:40").timestamp() * 1000)]
    sql = f"SELECT ecg_points FROM hs_wave_package WHERE time >= {time_range[1]}ms AND time <= {time_range[2]}ms AND person_zid::tag = '{time_range[0]}'"
    log.info(f"{sql}")
    values = influxdb_client.get_points(influxdb_client.query(sql))

    leads = ["ecg_points"]
    wave = [[] for i in range(len(leads))]
    for wv in values:
        log.info(f"point[{dateutils.fmt(wv.time)}] -> {JsonEncoder.dumps2(wv.__dict__)}")
        pos = len(leads)
        for i in range(len(leads)):
            mov = 500 * pos
            wave[i].extend([v + mov for v in JsonEncoder.loads(wv.__dict__["fields"][leads[i]])])
            pos -= 1

    log.info(f"wave{[len(wave[i]) for i in range(len(wave))]}")

    idx = 0
    for wv in wave:
        plt.plot(wv)
        idx += 1
        # if idx > 3: break
    plt.show()

    pass


def show_smwt12():

    time_range = [int(dateutils.parse("2026-01-22 15:54:00").timestamp() * 1000), int(dateutils.parse("2026-01-22 15:55:08").timestamp() * 1000)]
    # time_range = [int(dateutils.parse('2026-01-22 15:55:08').timestamp() * 1000), int(dateutils.parse('2026-01-22 16:01:08').timestamp() * 1000)]
    # time_range = [int(dateutils.parse('2026-01-22 16:01:08').timestamp() * 1000), int(dateutils.parse('2026-01-22 16:03:09').timestamp() * 1000)]
    patient_id = "1d83eb929c694b68aae2309e44c0d24c"
    sql = f"SELECT * FROM hs_teleecg_wave_package WHERE time >= {time_range[0]}ms AND time <= {time_range[1]}ms AND patient_id::tag = '{patient_id}'"
    log.info(f"{sql}")
    values = influxdb_client.get_points(influxdb_client.query(sql))

    leads = ["I", "II", "III", "V1", "V2", "V3", "V4", "V5", "V6", "aVR", "aVL", "aVF"]
    wave = [[] for i in range(len(leads))]
    for wv in values:
        log.info(f"point -> {JsonEncoder.dumps2(wv)}")
        pos = len(leads)
        for i in range(len(leads)):
            mov = 500 * pos
            wave[i].extend([v + mov for v in JsonEncoder.loads(wv["fields"][leads[i]])])
            pos -= 1

    log.info(f"wave{[len(wave[i]) for i in range(len(wave))]}")

    idx = 0
    for wv in wave:
        plt.plot(wv)
        idx += 1
        # if idx > 3: break
    plt.show()

    pass


def show_wavepackage():

    sql = f"SELECT * FROM hs_wave_package WHERE person_zid::tag = 'de1333d3752f4449a165d2f84d06076f' AND time >= '2026-06-30T00:42:37Z' AND time <= '2026-06-30T01:01:48Z'"
    log.info(f"{sql}")
    values = influxdb_client.get_points(influxdb_client.query(sql))
    ecg_points = []
    for v in values:
        log.info(f"point -> {JsonEncoder.dumps2(vars(v))}")
        ecg_points.extend(JsonEncoder.loads(v.fields["ecg_points"]))

    plt.plot(ecg_points)
    plt.show()

    pass


def test_darma_influxdb():

    data = [["行数", "时间", "心率", "呼吸率", "血氧", "脉率", "时间差异"]]
    range_value = lambda v, min=0, max=300: (0 if v is None else (0 if v < min or v > max else v))
    extras = [0, None]

    def handle(line: str, ln: int):
        lp = LineProtocol.parse(line)
        # log.info(f"lp -> {lp.fields}")
        if extras[1] is None:
            extras[1] = lp.time

        diff = lp.time - extras[1]
        data.append([extras[0], dateutils.fmt(lp.time), range_value(lp.fields["hr"]), range_value(lp.fields["rr"]), range_value(lp.fields["spo2"]), range_value(lp.fields["pulse_rate"]), f"{diff}" if diff > 1 else ""])
        extras[0] = extras[0] + 1
        extras[1] = lp.time
        pass

    # file = "./tmp/data/662540000130_20260122.line"
    file = "./tmp/data/662540000130_20260129.line"
    IO.read_lines_handle(file, handle, strip=True)

    # 保存工作簿
    excel.write_file(file.replace(".line", ".xlsx"), data, sheet=("数据", 0))

    pass


def test_mattressData():
    linefile = "E:/.tmp/__Download/睡眠床垫/sleepMattress__6faa922f40312ac396738f2a9920c124/influxdb/hs_darma_mattress.line"
    new_linefile = IO.newfile(linefile.replace(".line", ".txt"))
    with open(new_linefile, mode="w", encoding="utf-8", newline="\n") as fw:

        def parse(line, lineNumber):
            lp = LineProtocol.parse(line)
            new_data = {
                "time": dateutils.fmt(lp.time),
                "deviceId": lp.tags["device_no"],
                "patientId": lp.tags["patient_id"],
                "pr": lp.fields["pulse_rate"],
                "spo2": lp.fields["spo2"],
                "hr": lp.fields["hr"],
                "rr": lp.fields["rr"],
                "hrPoints": lp.fields["raw_hr_points"],
                "rrPoints": lp.fields["raw_rr_points"],
                "spo2List": lp.fields["spo2_list"],
            }
            data = JsonEncoder.dumps2(new_data)
            fw.write(data)
            fw.write("\n")
            log.info(f"[{lineNumber}] -> {data}")
            pass

        IO.read_lines_handle(linefile, parse, strip=True)
    pass


def query_mmhg():
    sql = "SELECT * FROM hs_blood WHERE time > now() - 7d AND patient_id::tag = '4606ae9bf64845c193cf62111cd3b66a' AND (systolic > 0 AND diastolic > 0)"
    rs = influxdb_client.query(sql)
    points = influxdb_client.get_points(rs)

    mmhgList = []
    for p in points:
        log.info(f"point -> {JsonEncoder.dumps2(p.__dict__)}")
        fields = p.fields
        mmhgList.append(
            {
                "avg": fields["avg"],
                "bloodHr": fields["blood_hr"],
                "date": fields["date"],
                "deviceId": fields["device_id"],
                "diastolic": fields["diastolic"],
                "err": fields["err"],
                "mode": fields["mode"],
                "position": fields["position"],
                "systolic": fields["systolic"],
                "time": int(p.time * 1000),
                "type": fields["type"],
            }
        )

    log.info(f"mmhgList -> \n{JsonEncoder.dumps2(mmhgList)}\n")

    pass


if __name__ == "__main__":

    # test_accsteps()
    show_smwt()
    # show_smwt12()
    # test_darma_influxdb()
    # query_mmhg()
    # test_mattressData()
    # show_wavepackage()

    # v = dateutils.parse("2026-01-24 06:00:05").timestamp() - dateutils.parse("2026-01-23 20:23:38").timestamp()
    # log.info(f"v -> {v}")

    pass
