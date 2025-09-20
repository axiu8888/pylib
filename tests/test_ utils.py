

from src.pylib import utils, get_logger


log = get_logger()



def test_exec_fun():
    log.info("\n")

    divide = lambda a, b: a / b

    v = utils.try_catch_print_traceback(lambda: divide(2, 1))
    log.info(f"2 / 1 = {v}")
    v = utils.try_catch_print_traceback(lambda: divide(2, 0))
    log.info(f"2 / 0 = {v}")

    assert 1 == 1  # 直接使用 assert
    ...


if __name__ == '__main__':
    print("\n")

    test_exec_fun()

    ...