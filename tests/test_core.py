from src.pylib import utils, logger, JsonEncoder

log = logger.get_logger()


def test_run_cmd():
    result = utils.run_cmd('java -version')
    log.info(f"result: {JsonEncoder.dumps2(result)}")
    pass


def test_md5():
    result = utils.md5_as_hex("662540000130")
    log.info(f"md5, 662540000130 = {result}")
    pass


def test_uuid():
    result = utils.uuid()
    log.info(f"uuid = {result}")
    pass


if __name__ == '__main__':

    # test_run_cmd()
    # test_md5()
    test_uuid()

    pass
