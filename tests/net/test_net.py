import logging
import time

from src.pylib import get_logger, network

log = get_logger()
log.setLevel(logging.DEBUG)


def test_tcpserver():
    # port = network.get_free_port()
    port = 7004

    tsl = network.TcpServerListener(log_level=logging.INFO)
    tcp_server = network.TcpServer(port=port, listener=tsl)
    tcp_server.start()
    time.sleep(1024 << 10)
    ...


if __name__ == '__main__':
    print("\n")


    # 启动TCP服务端
    test_tcpserver()
    # test_asyncio_tcpserver()

    ...
