import socket
import time

from src.pylib import get_logger, utils, JsonEncoder, network

log = get_logger()


def get_free_port():
    """获取一个可用的端口号"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('0.0.0.0', 0))  # 0表示自动选择可用端口
        s.listen(1)
        port = s.getsockname()[1]
    return port

def test_tcpserver():
    def on_message(client, address, data):
        log.info(f"address: {address}, data: {data}")
        ...
    tcp_server = network.TcpServer(port=get_free_port(), on_message=on_message)
    tcp_server.start()
    time.sleep(1000000)
    ...


if __name__ == '__main__':
    print("\n")


    # log.info(f"port: {get_free_port()}")

    # 启动TCP服务端
    test_tcpserver()

    ...
