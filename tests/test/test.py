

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


def test1():

    sql = """
UPDATE hs_recipel_item 
SET filein_data = jsonb_build_object(
    'beforeBorgBreathScore', 0,
    'beforeRepScore', 6,
    'systolic_base', 123,
    'diastolic_base', 99,
    'hr_baseline', 80,
    'afterBorgBreathScore', 0.5,
    'afterRepScore', 7,
    'systolic_end', 120,
    'diastolic_end', 98,
    'hr_end', 120
),
status = 'finish'
WHERE id = '11f20b4f2f3a49df9adc5223cb2669f2';
"""



    pass


if __name__ == '__main__':



    pass
