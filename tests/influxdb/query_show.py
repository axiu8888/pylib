from src.pylib import utils, logger, JsonEncoder
from src.pylib.influx import InfluxDBClient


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


if __name__ == '__main__':

    # test_accsteps()

    pass
