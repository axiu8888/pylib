import datetime
import os
from configparser import ConfigParser

import psycopg2

from src.pylib import logger, db, utils, IO

log = logger.get_logger()

#  实例化configParser对象
cfg: ConfigParser = utils.load_config(f'{os.getcwd()}/conf.ini', encoding='utf-8')

psql_conn = psycopg2.connect(
    host=utils.get_option(cfg=cfg, section='postgresql', option='host', global_option='host'),
    port=utils.get_option(cfg=cfg, section='postgresql', option='port'),
    user=utils.get_option(cfg=cfg, section='postgresql', option='username'),
    password=utils.get_option(cfg=cfg, section='postgresql', option='password'),
    dbname=utils.get_option(cfg=cfg, section='postgresql', option='db'),
)
# mysql_conn = dbutils.connect_mysql(dict({
#     'host': '192.168.1.194',
#     'port': 33306,
#     'username': 'root',
#     'password': 'DarmaLife',
#     'db': 'mattress_data',
# }))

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
    sqls = db.pg_utils.create_table_sql(table_name, columns)

    log.info(f"\n{sqls[0]}")
    log.info(f"\n{sqls[1]}")

    ...


def test_query_role(pattern: str, new_id=False):
    insert_sqls = []

    # pattern = '标准角色-'
    # pattern = ''

    sql_role = f"""
SELECT * 
FROM sys_role
WHERE 1=1
	AND role_name LIKE '{pattern}%'
"""
    role_records = db.dbutils.select(conn=psql_conn, command=sql_role)
    insert_roles = '\n'.join(db.dbutils.convert_to_insert_sql("sys_role", role_records))
    log.info(f"insert_roles: \n{insert_roles}")
    insert_sqls.append(insert_roles)

    sql_role_permission = f"""
WITH
roles AS ({sql_role})

SELECT srp.*
FROM sys_role_permission AS srp
	LEFT JOIN roles AS sr ON sr.id = srp.role_id
WHERE 1=1
	AND sr.id = srp.role_id
"""
    role_permission_records = db.dbutils.select(conn=psql_conn, command=sql_role_permission)
    if new_id:
        for r in role_permission_records:
            r['id'] = utils.uuid()
    insert_role_permissions = '\n'.join(db.dbutils.convert_to_insert_sql("sys_role_permission", role_permission_records))
    log.info(f"insert_role_permissions: \n{insert_role_permissions}")
    insert_sqls.append(insert_role_permissions)

    sql_business_type_permission = f"""
WITH
roles AS ({sql_role})

SELECT sbtp.*
FROM sys_business_type_permission AS sbtp 
	LEFT JOIN roles AS sr ON sr.id = sbtp.target_id
WHERE 1=1
	AND sr.id = sbtp.target_id
"""
    business_type_permission_records = db.dbutils.select(conn=psql_conn, command=sql_business_type_permission)
    if new_id:
        for r in business_type_permission_records:
            r['id'] = utils.snowflakeId()
    insert_business_type_permissions = '\n'.join(db.dbutils.convert_to_insert_sql("sys_business_type_permission", business_type_permission_records))
    log.info(f"insert_business_type_permissions: \n{insert_business_type_permissions}")
    insert_sqls.append(insert_business_type_permissions)

    IO.write_file(f'{os.getcwd()}/tmp/insert.sql', '\n'.join(insert_sqls))

    pass


def test_unique():
    table = "sys_tenant"
    sql = f"""
SELECT *
FROM {table}
WHERE id IN ( SELECT id FROM {table} GROUP BY id HAVING COUNT(*) > 1 )
ORDER BY id
"""
    records = db.dbutils.select(conn=psql_conn, command=sql)
    records2 = {}
    ids = []
    for r in records:
        records2[r['id']] = r
        ids.append(r['id'])
    insert_sqls = '\n'.join(db.dbutils.convert_to_insert_sql(table, records2.values()))
    log.info(f"insert_sqls: \n{insert_sqls}")

    IO.write_file(f'{os.getcwd()}/tmp/insert__{table}.sql', insert_sqls)

    delete_sql = f"DELETE FROM {table} WHERE id IN ('{'\', \''.join(ids)}')"
    log.info(f"delete_sql -> {delete_sql}")

    ...


# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    # test_create_table()
    # test_query_role('标准角色-智能呼吸模式优化训练系统（请勿编辑！）',False)
    test_query_role('标准角色-智能呼吸模式优化训练系统-采集器（请勿编辑！）',False)
    # test_query_role('标准角色-智能呼吸模式优化训练系统-优呼吸（请勿编辑！',True)
    # test_unique()

    assert 1 == 1  # 直接使用 assert


def test_del():
    lines = IO.read_lines('./tmp/insert.sql')
    ids = []
    delete_sqls = []
    for line in lines:
        id = line.split(") VALUES (")[1].split(", ")[0].replace("'", '')
        ids.append(id)
        table = 'sys_business_type_permission' if len(id) == len('7416339762098737152') else 'sys_role_permission'
        delete_sqls.append(f"delete from {table} where id = '{id}';")

    # log.info(f"ids: \n{'\n'.join(ids)}")
    print("\n")
    print("\n".join(delete_sqls))
    print("\n")

    pass


if __name__ == '__main__':
    # test_main()
    test_del()
    pass
