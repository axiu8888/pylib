import datetime
import os

from src.pylib import utils
from src.pylib.influx import InfluxDBClient

cfg = utils.load_config(f"{os.getcwd()}/conf.ini", dev=True)

influxdb_client = InfluxDBClient.connect(
    {
        "host": utils.get_option(
            cfg, section="influxdb", option="host", global_option="global"
        ),
        "port": utils.get_option(cfg, section="influxdb", option="port"),
        "username": utils.get_option(cfg, section="influxdb", option="username"),
        "password": utils.get_option(cfg, section="influxdb", option="password"),
    }
)


def export(
    export_dir: str,
    patient: str,
    starttime: datetime.datetime,
    endtime: datetime.datetime,
):

    influxdb_client.export(export_dir, "hs_")

    pass


if __name__ == "__main__":
    print("\n")

    pass
