import datetime
import os

from src.pylib import utils, influx

cfg = utils.load_config(f"{os.getcwd()}/conf.ini", dev=True)

influxdb_client: influx.InfluxDBClient = None
def get_client():
    global influxdb_client
    if influxdb_client is None:
        influxdb_client = influx.InfluxDBClient.connect(
            {
                "host": utils.get_option(
                    cfg, section="influxdb", option="host", global_section="global"
                ),
                "port": utils.get_option(cfg, section="influxdb", option="port"),
                "username": utils.get_option(cfg, section="influxdb", option="username"),
                "password": utils.get_option(cfg, section="influxdb", option="password"),
            }
        )
    return influxdb_client

def export(export_dir: str,
           patient: str,
           starttime: datetime.datetime,
           endtime: datetime.datetime,
           ):

    get_client().export(export_dir, "hs_")

    pass


if __name__ == "__main__":
    print("\n")

    pass
