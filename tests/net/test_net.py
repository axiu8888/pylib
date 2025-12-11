import logging
import time

from src.pylib import logger, network, dateutils

log = logger.get_logger()
log.setLevel(logging.DEBUG)


def test_tcpserver():
    # port = network.get_free_port()
    port = 7004

    tsl = network.TcpServerListener(log_level=logging.INFO)
    tcp_server = network.TcpServer(port=port, listener=tsl)
    tcp_server.start()
    time.sleep(1024 << 10)
    ...


def test_tcpclient():
    tl = network.TcpClientListener(log_level=logging.INFO)
    client = network.TcpClient(address=('127.0.0.1', 80),
                               auto_connect=True,
                               reconnect_interval=10,
                               listener=tl)
    client.connect()
    while True:
        if client.is_connected():
            client.send(f'date: {dateutils.fmtnow()}')
        time.sleep(1)
    ...

if __name__ == '__main__':
    print("\n")

    # TCP服务端
    test_tcpserver()

    # tcp客户端
    # test_tcpclient()

    ...
