import os

from src.pylib import get_logger, dbutils, utils, pg_utils, JsonEncoder, excel_utils

log = get_logger()


# 被测函数
def test():
    log.info("start ...")
    # 读取整个 Excel 文件
    lines = utils.read_lines(f'{os.getcwd()}/赵秀华常规通气01243712-ID8170.XLS', strip=True)
    for item in lines:
        log.info(item)

    log.info("end ...")

    assert 1 == 1  # 直接使用 assert
    ...

