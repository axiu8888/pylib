import os
from configparser import ConfigParser

import psycopg2

import src.pylib
from src.pylib import dbutils, utils, pg_utils, JsonEncoder

log = src.pylib.get_logger()

#  实例化configParser对象
cfg: ConfigParser = utils.load_config(f'{os.getcwd()}/conf.ini', encoding='utf-8')

psql_conn = psycopg2.connect(
    host=utils.get_option(conf=cfg, section='postgresql', option='host', global_option='host'),
    port=utils.get_option(conf=cfg, section='postgresql', option='port'),
    user=utils.get_option(conf=cfg, section='postgresql', option='username'),
    password=utils.get_option(conf=cfg, section='postgresql', option='password'),
    dbname=utils.get_option(conf=cfg, section='postgresql', option='db'),
)


# 被测函数
def test_create_table():
    table_name = 'hs_query_rule'
    columns = [
        ('id', 'bigint PRIMARY KEY', '主键'),  # 自增主键
        ('name', 'VARCHAR(100)', '名称'),  # 名称
        ('placeholder', 'VARCHAR(100)', '占位符'),  # 占位符
        ('required', 'NUMERIC(8)', '值的数量，默认是1'),  # 值的数量，默认是1
        ('types', 'VARCHAR(200)', '值的类型'),  # 值的类型
        ('create_time', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP', '创建时间'),  # 创建时间
        ('update_time', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP', '更新时间'),  # 更新时间
    ]
    sqls = pg_utils.create_table_sql(table_name, columns)

    log.info(f"\n{sqls[0]}")
    log.info(f"\n{sqls[1]}")

    ...

# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    test_create_table()

    assert 1 == 1  # 直接使用 assert


