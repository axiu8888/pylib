from src.pylib import utils, logger, JsonEncoder

log = logger.get_logger()


def test_run_cmd():

    result = utils.run_cmd('java -version')
    log.info(f"result: {JsonEncoder.dumps2(result)}")

    pass


if __name__ == '__main__':

    test_run_cmd()

    pass
