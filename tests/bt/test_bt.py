import time

from src.pylib import get_logger, ble

log = get_logger()

# 被测函数
def test_scan():

    log.info(f"蓝牙是否开启 ->: {ble.is_bt_enabled()}")


    # delay 1s
    time.sleep(1)

    ...

# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    test_scan()

    assert 1 == 1  # 直接使用 assert


