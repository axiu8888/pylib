import logging
import time

from src.pylib import logger, net, dateutils, looper

log = logger.get_logger()
log.setLevel(logging.DEBUG)


def test_udp():
    def on_message(data, address):
        log.info(f"{address}: {data}")
        pass
    udp = net.Udp(port=7000, on_message=on_message)
    while True:
        if udp.is_binding():
            # looper.executor.execute(command=lambda: udp.send(b"hello", address=("127.0.0.1", 7014)))
            udp.send(b"hello", address=("127.0.0.1", 7014), sync=False)
        time.sleep(1)
    pass


def test_tcpserver():
    # port = net.get_free_port()
    port = 7004

    tsl = net.TcpServerListener(log_level=logging.INFO)
    tcp_server = net.TcpServer(port=port, listener=tsl)
    tcp_server.start()
    time.sleep(1024 << 10)
    ...


def test_tcpclient():
    tl = net.TcpClientListener(log_level=logging.INFO)
    client = net.TcpClient(
        address=("127.0.0.1", 80), auto_connect=True, reconnect_interval=10, listener=tl
    )
    client.connect()
    while True:
        if client.is_connected():
            client.send(f"date: {dateutils.fmtnow()}")
        time.sleep(1)
    ...


if __name__ == "__main__":
    print("\n")

    # UDP
    test_udp()

    # TCP服务端
    # test_tcpserver()

    # tcp客户端
    # test_tcpclient()

    ...
