from src.pylib import utils, logger, dateutils

log = logger.get_logger()


def test_exec_fun():
    log.info("\n")

    divide = lambda a, b: a / b

    v = utils.try_catch_print_traceback(lambda: divide(2, 1))
    log.info(f"2 / 1 = {v}")
    v = utils.try_catch_print_traceback(lambda: divide(2, 0))
    log.info(f"2 / 0 = {v}")

    assert 1 == 1  # 直接使用 assert
    ...


def test_date():
    # 测试多种格式
    test_cases = [
        "2025-9-30 14:12:46PM",  # 你的目标格式
        "2025-09-30 14:12:46",  # 标准24小时制
        "25/10/9 9:07:16上午",  # 中文格式
        "25/10/9 13:26:44下午",  # 中文格式
        "2023/12/25 11:59:59 PM",  # 12小时制
        "2025-9-30 14:12:46",  # 无AM/PM的24小时制
        "2025-9-30 14:12:46 AM",  # 无AM/PM的24小时制
        "2025-9-30 14:12:46 PM",  # 无AM/PM的24小时制
        "9/30/2025 2:12:46 AM",  # 月/日/年格式
        "9/30/2025 2:12:46 PM",  # 月/日/年格式
        "30-09-2025 14:12:46",  # 日-月-年格式
        "2025.09.30 14:12:46",  # 点分隔符
    ]
    # 使用示例
    log.info("使用 dateutil 解析结果:")
    for date_str in test_cases:
        result = dateutils.preprocess_date(date_str)
        # result = dateutils.parse2(date_str)
        log.info(f"  {date_str} -> {result}")
    pass


if __name__ == "__main__":
    print("\n")

    # test_exec_fun()
    test_date()

    ...
