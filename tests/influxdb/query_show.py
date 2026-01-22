from src.pylib import utils, logger, JsonEncoder, IO, dateutils, excel
from src.pylib.influx import InfluxDBClient, LineProtocol

log = logger.get_logger()


cfg = utils.load_config('conf.ini', dev=True)
influxdb_conf = {
    'host': utils.get_option(cfg, 'influxdb', 'host'),
    'port': utils.get_option(cfg, 'influxdb', 'port'),
    'username': utils.get_option(cfg, 'influxdb', 'username'),
    'password': utils.get_option(cfg, 'influxdb', 'password'),
    'db': utils.get_option(cfg, 'influxdb', 'db'),
}
log.info(f"influxdb_conf -->: {JsonEncoder.dumps(influxdb_conf)}")

influxdb_client = InfluxDBClient.connect(influxdb_conf)


def test_accsteps():
    sql = "SELECT * FROM hs_accsteps_point WHERE time >= '2025-12-19T10:36:42Z' AND time <= '2025-12-19T10:46:08Z' AND patient_id::tag = '3ff3ecbb34be4f2893fd921625b2430c'"
    rs = influxdb_client.query(sql)
    points = influxdb_client.get_points(rs)
    for p in points:
        log.info(f"point -> {p}")
    pass


def test_darma_influxdb():

    data = [["时间", "心率", "呼吸率", "血氧", "脉率"]]
    range_value = lambda v, min=0, max=300: 0 if v is None else (0 if v < min or v > max else v)
    def handle(line: str, ln: int):
        lp = LineProtocol.parse(line)
        # log.info(f"lp -> {lp.fields}")
        data.append([
            dateutils.fmt(lp.time),
            range_value(lp.fields['hr']),
            range_value(lp.fields['rr']),
            range_value(lp.fields['spo2']),
            range_value(lp.fields['pulse_rate']),
        ])
        pass

    file = "./tmp/data/662540000130.line"
    IO.read_lines_handle(file, handle, strip=True)

    # 保存工作簿
    excel.write_file(file.replace(".line", ".xlsx"), data, sheet=('数据', 0))

    pass


if __name__ == '__main__':

    # test_accsteps()
    test_darma_influxdb()

    pass
