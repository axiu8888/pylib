import os

import psycopg2
import pymongo

from src.pylib import utils, IO, logger, JsonEncoder, db

log = logger.get_logger()

cfg = utils.load_config(f'{os.getcwd()}/conf.ini', dev=True)

dbutils = db.dbutils

# 源
mongodb_client = pymongo.MongoClient(host=utils.get_option(cfg, section='mongodb', option='host', global_option='host'),
                                     port=int(utils.get_option(cfg, section='mongodb', option='port')),
                                     )

psql_client = psycopg2.connect(
            host=utils.get_option(cfg, section='postgresql', option='host', global_option='host'),
            port=utils.get_option(cfg, section='postgresql', option='port', global_option='port'),
            dbname=utils.get_option(cfg, section='postgresql', option='db', global_option='db'),
            user=utils.get_option(cfg, section='postgresql', option='username', global_option='username'),
            password=utils.get_option(cfg, section='postgresql', option='password', global_option='password'),
        )


def test():
    mongodb = mongodb_client[cfg['mongodb']['db']]

    collectionNames = [v['name'] for v in mongodb.list_collections()]
    log.info(f"collectionNames ==> {collectionNames}")
    filter = { "orgId": "50119790899944ca830312c80003eef6", "$or": [{ "patientId": "efed1c5f5e104498ac2410edcaeae5cf"}, {"patient_id": "efed1c5f5e104498ac2410edcaeae5cf"}] }
    for collectionName in collectionNames:
        cur = mongodb[collectionName].find(filter)
        for doc in cur:
            IO.write_file(f"tmp/{collectionName}/{doc['_id']}.json", JsonEncoder.dumps2(doc))
            log.info(f"[{collectionName}, {doc['_id']}] --->: {JsonEncoder.dumps2(doc)}")

    pass


if __name__ == '__main__':

    test()

    pass
