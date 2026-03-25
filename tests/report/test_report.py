import os

import pymongo

from build.lib.pylib import JsonEncoder
from src.pylib import utils, IO, logger

log = logger.get_logger()

cfg = utils.load_config(f'{os.getcwd()}/conf.ini', dev=True)

# 源
client = pymongo.MongoClient(host=utils.get_option(cfg, section='mongodb', option='host', global_option='host'),
                             port=int(utils.get_option(cfg, section='mongodb', option='port')),
                             )



def test():
    db = client[cfg['mongodb']['db']]

    reportType = 'sportRecory'
    id = 'ceea16b5de09462cb114b4ec4efb5e7f'

    report = db[reportType].find_one({"_id":id})

    report_json = JsonEncoder.dumps(report)
    IO.write_file(f'tmp/{reportType}_{id}.json', report_json)
    log.info(report_json)

    pass


if __name__ == '__main__':

    test()

    pass
