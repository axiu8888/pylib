from src.pylib import logger, IO, JsonEncoder

log = logger.get_logger()


def test_fmtSize():
    path = "E:/.tmp/对接/cept对接/cpet-listener/cpet__备份/任经理 任  _20251210173536.xml"
    log.info(f"split_size -->: {JsonEncoder.dumps2(IO.split_size(path))}")
    log.info(f"fmt_size -->: {IO.fmt_size(path)}")
    pass


def test_gzip():
    src = "E:/.tmp/cache/CHE"
    dest = IO.gzip(src)
    pass


def test_zip():
    # dest = IO.zip('E:/.tmp/cache/test/CHE')
    dest = IO.zip("E:/.tmp/cache/test/CHE/hrv_11001430-2025_11_19-22_02_58-003.CHE")
    pass


def test_unzip():
    dest = IO.unzip("E:/.tmp/cache/test/CHE.zip")
    # dest = IO.unzip('E:/.tmp/cache/test/CHE.zip', 'E:/.tmp/cache/test/CHE2')
    pass


if __name__ == "__main__":
    print("\n")

    # test_fmtSize()
    # test_gzip()
    test_zip()
    # test_unzip()

    pass
