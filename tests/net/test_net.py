import logging
import time

from src.pylib import logger, net, dateutils

log = logger.get_logger()
log.setLevel(logging.DEBUG)


def test_udp():

    ul = net.UdpListener(log_level=logging.INFO)
    ul.on_start = lambda service: log.info(f"[Udp] on_start, local_address: {service.local_address}")
    ul.on_message = lambda service, data, address: log.info(f"[Udp] on_message, address: {address}, data: {data}")
    ul.on_error = lambda service, error: log.error(f"[Udp] on_error, local_address: {service.local_address}, error: {error}")
    ul.on_stop = lambda service: log.info(f"[Udp] on_stop, local_address: {service.local_address}")

    udp = net.Udp(port=7200, listener=ul)
    udp2 = net.Udp(port=7202, listener=ul)
    udp3 = net.Udp(port=7203, listener=ul)
    time.sleep(1)
    while True:
        if udp.is_active():
            # looper.executor.execute(command=lambda: udp.send(b"hello", address=("127.0.0.1", 7014)))
            udp.send(b"hello", address=("127.0.0.1", 7014))
            udp2.send(b"hello", address=("127.0.0.1", 7014))
            udp3.send(b"hello", address=("127.0.0.1", 7014))
            pass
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
    # test_udp2()

    # TCP服务端
    # test_tcpserver()

    # tcp客户端
    # test_tcpclient()

    ...
