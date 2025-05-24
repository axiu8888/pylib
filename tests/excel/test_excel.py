import os

from openpyxl import load_workbook
from src.pylib import get_logger, dbutils, utils, pg_utils, JsonEncoder, excel_utils

log = get_logger()

root_dir = f'{os.getcwd()}/data'


# 被测函数
def test():
    log.info("start ...")
    # 读取整个 Excel 文件
    items = excel_utils.read(path=f'{root_dir}/院内海思监护信息.xlsx', sheetName='Sheet1')
    for item in items:
        log.info(item)

    log.info("end ...")

    assert 1 == 1  # 直接使用 assert
    ...


# 被测函数
def test__process_placeholder():
    log.info("start ...")

    data = utils.read_as_json(f'{root_dir}/8182__张云华__report.json')
    wb = load_workbook(f'{root_dir}/template.xlsx')#加载模板
    excel_utils.process_placeholder(wb['心肺运动试验'], data)
    excel_utils.process_placeholder(wb['运动处方'], data)
    wb.save(f'{root_dir}/8182_张云华.xlsx')

    log.info("end ...")

    assert 1 == 1  # 直接使用 assert
    ...


if __name__ == '__main__':
    print("\n")

    test__process_placeholder()

    ...