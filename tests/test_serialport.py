import logging

from src.pylib import serialport

log = serialport.log
log.setLevel(logging.DEBUG)


def test1():
    def callback(ser, data):
        log.debug(f"data[{len(data)}]: {data.hex().upper()}")

    serialport.bind("COM5", 9600, readsize=18, callback=callback)
    pass


def test2():
    def callback(ser, data):
        log.info(f"data[{len(data)}]: {data.decode("UTF-8").strip()}")
        pass

    serialport.bind("COM5", 115200, readsize=True, callback=callback)
    pass


def test3():
    log.info(f"\n{serialport.list_ports_text()}\n")
    pass


if __name__ == "__main__":
    print("\n")

    # test1()
    test2()
    # test3()

    pass
