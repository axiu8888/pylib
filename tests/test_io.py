from src.pylib import logger, IO, JsonEncoder

log = logger.get_logger()


def test_fmtSize():
    path = 'E:/.tmp/对接/cept对接/cpet-listener/cpet__备份/任经理 任  _20251210173536.xml'
    log.info(f'split_size -->: {JsonEncoder.dumps2(IO.split_size(path))}')
    log.info(f'fmt_size -->: {IO.fmt_size(path)}')
    pass


if __name__ == '__main__':
    print("\n")

    test_fmtSize()

    pass
