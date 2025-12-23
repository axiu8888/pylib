from src.pylib import utils, logger
from src.pylib.influx import InfluxDBClient


log = logger.get_logger()


cfg = utils.load_config('conf.ini', dev=True)

def get_conf(section: str, option: str, global_option: str = None, default_value=None):
    value = None
    if cfg.has_section(section) and cfg.has_option(section, option):
        value = cfg.get(section=section, option=option, raw=True)
    if global_option is not None and (value is None or value == ''):
        if cfg.has_section('global') and cfg.has_option('global', global_option):
            value = cfg.get(section='global', option=global_option, raw=True)
    return value if value is not None else default_value

influxdb_client = InfluxDBClient.connect({
    'host': get_conf('influxdb', 'host'),
    'port': get_conf('influxdb', 'port'),
    'username': get_conf('influxdb', 'username'),
    'password': get_conf('influxdb', 'password'),
    'db': get_conf('influxdb', 'db'),
})


def test_accsteps():
    sql = "SELECT * FROM hs_accsteps_point WHERE time >= '2025-12-19T10:36:42Z' AND time <= '2025-12-19T10:46:08Z' AND patient_id::tag = '3ff3ecbb34be4f2893fd921625b2430c'"
    rs = influxdb_client.query(sql)
    points = influxdb_client.get_points(rs)
    for p in points:
        log.info(f"point -> {p}")
    pass


if __name__ == '__main__':

    test_accsteps()

    pass
