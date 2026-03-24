import os

import psycopg2

from src.pylib import logger, utils, dateutils, JsonEncoder, excel, db, IO

log = logger.get_logger()


cfg = utils.load_config(f'{os.getcwd()}/conf.ini', dev=True)
base_dir = cfg.get(section='global', option='base_dir', raw=True)
log.info(f'base_dir: {base_dir}')


def get_conf(section: str, option: str, global_option: str = None, default_value=None):
    value = None
    if cfg.has_section(section) and cfg.has_option(section, option):
        value = cfg.get(section=section, option=option, raw=True)
    if global_option is not None and (value is None or value == ''):
        if cfg.has_section('global') and cfg.has_option('global', global_option):
            value = cfg.get(section='global', option=global_option, raw=True)
    return value if value is not None else default_value


psql_conn = None

def select_into_json(items):
    global psql_conn
    if psql_conn is None or psql_conn.closed:
        psql_conn = psycopg2.connect(
            host=get_conf(section='postgresql', option='host', global_option='host'),
            port=get_conf(section='postgresql', option='port'),
            user=get_conf(section='postgresql', option='username'),
            password=get_conf(section='postgresql', option='password'),
            dbname=get_conf(section='postgresql', option='db'),
        )
    all = []
    for item in items:
        #     log.info(f"{item}")
        sql = f"""
    SELECT hp.person_name, hp.gender, hp.birth_date, hp.id_card, hi.*
    FROM hs_inpatient AS hi 
    	LEFT JOIN hs_person AS hp ON hp.id = hi.person_id
    WHERE 1=1
    	AND (hi.his_id = '{item['id']}' OR hi.inp_no = '{item['id']}' OR hp.person_name = '{item['name']}')
    ORDER BY hp.create_time
    """
        records = db.dbutils.select(conn=psql_conn, command=sql)
        if len(records) > 0:
            for record in records:
                record['birth_date'] = dateutils.fmtdate(record['birth_date'])
            all.extend(records)
        else:
            log.info(f"{item}  , records[{len(records)}]: {JsonEncoder.dumps(records)} , sql -> {sql.replace('\n', ' ').replace('	', ' ').replace('   ', ' ')}")


    # log.info(f"all -->: \n{JsonEncoder.dumps(all)}")

    id_patients = {}
    name_patients = {}
    export = {}
    for record in all:
        id_patients[record['id']] = record

        person_name = record['person_name']
        if person_name not in name_patients:
            name_patients[person_name] = []
        name_patients[person_name].append(record)

        # 导出
        export[(f'{record['person_name']}'
                f'_{record['gender']}'
                f'_{record['birth_date'].replace('-', '')}'
                f'_@_住院号_{record['id']}'
                f'_@_HIS_{record['his_id']}'
                f'')] = record
        ...

    IO.write_file(f'{base_dir}/json/id_patients.json', data=JsonEncoder.dumps(id_patients))
    IO.write_file(f'{base_dir}/json/name_patients.json', data=JsonEncoder.dumps(name_patients))

    IO.write_file(f'{base_dir}/json/patients.json', data=JsonEncoder.dumps(export))
    pass


def test1():
    # items = excel_utils.read(path=f'{base_dir}/hf筛选.xlsx', sheetName='Sheet1')
    items = excel.read(path=f'{base_dir}/查询.xlsx', sheetName='Sheet1')
    items = [item for item in items if item['id'] is not None and item['name'] is not None]
    select_into_json(items)
    ...

def test2():
    # lines = IO.read_lines('查询1.txt', strip=True)
    lines = IO.read_lines('查询2.txt', strip=True)
    headers = lines[0].split("\t")
    items = []
    sqls = []
    for i in range(len(lines)):
        if i == 0: continue
        line = lines[i]
        splits = line.split("\t")
        log.info(f"{line}")
        id = splits[1].strip()
        name = splits[0].strip()
        items.append({'id': id, 'name': name})
        sql = f"""
SELECT hp.person_name, hp.gender, hp.birth_date, hp.id_card, hi.*
FROM hs_inpatient AS hi 
    LEFT JOIN hs_person AS hp ON hp.id = hi.person_id
WHERE 1=1
    AND (hi.his_id = '{id}' OR hi.inp_no = '{id}' OR hp.person_name = '{name}')
ORDER BY hp.create_time
"""
        sqls.append(sql)

    log.info(f"{JsonEncoder.dumps2(items)}")
    log.info(f"{JsonEncoder.dumps2(sqls)}")

    select_into_json(items)
    pass


if __name__ == '__main__':
    print("\n")

    # test1()
    test2()

    ...