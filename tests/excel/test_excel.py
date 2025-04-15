import os

from src.pylib import get_logger, dbutils, utils, pg_utils, JsonEncoder, excel_utils

log = get_logger()


# 被测函数
def test_read():
    log.info("start ...")
    # 读取整个 Excel 文件
    items = excel_utils.read(path=f'{os.getcwd()}/院内海思监护信息.xlsx', sheetName='Sheet1')
    for item in items:
        log.info(item)

    log.info("end ...")

    assert 1 == 1  # 直接使用 assert
    ...



if __name__ == '__main__':
    print("\n")

    test()

    ...
