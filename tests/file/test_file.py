import os

from src.pylib import logger, IO

log = logger.get_logger()


# 被测函数
def test():
    log.info("start ...")
    # 读取整个 Excel 文件
    lines = IO.read_lines(f"{os.getcwd()}/赵秀华常规通气01243712-ID8170.XLS", strip=True)
    for item in lines:
        log.info(item)

    log.info("end ...")

    assert 1 == 1  # 直接使用 assert
    ...
