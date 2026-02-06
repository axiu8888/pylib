import datetime
import os
from configparser import ConfigParser

import psycopg2

from src.pylib import logger, db, utils, IO
from src.pylib.db import dbutils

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

def select_to_insert(sql, table, pk='id', new_id=False):
    records = db.dbutils.select(conn=psql_conn, command=sql)
    if new_id:
        for r in records:
            r['id'] = utils.uuid()
    insert_sql = '\n'.join(db.dbutils.convert_to_insert_sql(table, records))
    log.info(f"{table}: \n{insert_sql}")
    return insert_sql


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
    role_records = select_to_insert(sql_role, 'sys_role', new_id=new_id)
    insert_sqls.append(role_records)

    sql_role_permission = f"""
WITH
roles AS ({sql_role})

SELECT srp.*
FROM sys_role_permission AS srp
	LEFT JOIN roles AS sr ON sr.id = srp.role_id
WHERE 1=1
	AND sr.id = srp.role_id
"""
    insert_role_permissions = select_to_insert(sql_role_permission, 'sys_role_permission', new_id=new_id)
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
    insert_business_type_permissions = select_to_insert(sql_business_type_permission, 'sys_business_type_permission', new_id=new_id)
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

def test_org_user(orgId):
    insert_sqls = []

    sql_base = f"SELECT org_code FROM sys_depart WHERE id = '{orgId}'"

    # 机构
    sys_depart_sql=  f"""
SELECT *
FROM sys_depart
WHERE org_code LIKE CONCAT(({sql_base}), '%')
"""
    insert_sqls.append(select_to_insert(sys_depart_sql, 'sys_depart'))

    # 设备
    hs_device_sql=  f"""
SELECT * 
FROM hs_device
WHERE org_id IN( SELECT id FROM sys_depart WHERE org_code LIKE CONCAT(({sql_base}), '%') )
"""
    insert_sqls.append(select_to_insert(hs_device_sql, 'hs_device'))

    # 账号
    sys_user_sql=  f"""WITH
sd AS ( {sys_depart_sql} )

SELECT su.*
FROM sys_user AS su
    left join sd ON sd.id = su.org_id
WHERE 1=1  
    AND sd.id = su.org_id
"""
    insert_sqls.append(select_to_insert(sys_user_sql, 'sys_user'))

    # 账号的权限
    sys_user_role_sql=  f"""WITH
sd AS ( {sys_depart_sql} )
, su AS ( SELECT su.*
FROM sys_user AS su
    left join sd ON sd.id = su.org_id
WHERE 1=1  
    AND sd.id = su.org_id
)

SELECT sur.*
FROM sys_user_role AS sur
	LEFT JOIN su ON su.id = sur.user_id
WHERE 1=1
	AND su.id = sur.user_id
"""
    insert_sqls.append(select_to_insert(sys_user_role_sql, 'sys_user_role'))

    # 用户所属机构
    sys_user_depart_sql=  f"""WITH
sd AS ( {sys_depart_sql} )
, su AS ( SELECT su.*
FROM sys_user AS su
    left join sd ON sd.id = su.org_id
WHERE 1=1  
    AND sd.id = su.org_id
)
, su AS (
SELECT sur.*
FROM sys_user_role AS sur
	LEFT JOIN su ON su.id = sur.user_id
WHERE 1=1
	AND su.id = sur.user_id
)

SELECT sud.*
FROM sys_user_depart AS sud
    LEFT JOIN su ON su.id = sud.user_id
WHERE 1=1
	AND su.id = sud.user_id
"""
    insert_sqls.append(select_to_insert(sys_user_depart_sql, 'sys_user_depart'))


    IO.write_file(f'{os.getcwd()}/tmp/insert_org_user.sql', '\n'.join(insert_sqls))
    pass


# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    # test_create_table()
    # test_query_role('标准角色-',False)
    # test_query_role('六分钟052',False)
    # test_query_role('标准角色-智能呼吸模式优化训练系统-采集器（请勿编辑！）',False)
    # test_query_role('标准角色-智能呼吸模式优化训练系统-优呼吸（请勿编辑！',True)
    # test_unique()

    # test_org_user('ecb4130dcfde42a6b9d3e94c86222fb0') # 导出 机构、用户、用户权限、机构设备等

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
    test_main()
    # test_del()
    pass
