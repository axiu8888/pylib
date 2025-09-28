import logging
import time

from src.pylib import get_logger, network

log = get_logger()
log.setLevel(logging.DEBUG)


def test_tcpserver():
    def on_message(client, address, data):
        log.info(f"address: {address}, data: {data}")
        ...
    tcp_server = network.TcpServer(port=network.get_free_port(), on_message=on_message)
    tcp_server.start()
    time.sleep(1000000)
    ...


if __name__ == '__main__':
    print("\n")


    # log.info(f"port: {get_free_port()}")

    # 启动TCP服务端
    test_tcpserver()

    ...
