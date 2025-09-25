import logging
import socket

from . import executor
from .logger import get_logger

log = get_logger()


def get_free_port():
    """获取一个可用的端口号"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('0.0.0.0', 0))  # 0表示自动选择可用端口
        s.listen(1)
        port = s.getsockname()[1]
    return port



class Udp(object):
    """UDP服务端"""

    def __init__(self,
                 local_addr="",
                 port=0,
                 on_message=None,
                 rcv_buf_size=1024 << 4):
        """
        UDP
        :param local_addr: 本地地址
        :param port: 端口
        :param on_message: 处理函数, (data, address)
        :param rcv_buf_size: 接收的缓冲区大小
        """
        if on_message is not None:
            self.on_message = on_message
        self.__active__ = True
        self.local_addr = (local_addr, port)
        self.rcv_buf_size = rcv_buf_size
        # self.__socket__ = None
        # self.__thread__ = None

        self.__socket__ = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.__socket__.bind(self.local_addr)
        self.address = self.__socket__.getsockname()
        self.__thread__ = executor.start_thread(name='udp-' + str(self.port()),
                                                daemon=True,
                                                target=self._receiver)

    def port(self) -> int:
        """本地监听中的端口"""
        return self.address[1]

    def _receiver(self):
        """接收UDP数据"""
        while self.__active__:
            try:
                packet = self.__socket__.recvfrom(self.rcv_buf_size)
                data = packet[0]  # 存储接收的数据
                addr = packet[1]  # 远程地址
                if self.on_message is None:
                    log.debug(f"{addr} ==>: {data}")
                    pass  # ignored
                else:
                    self.on_message(data, addr)
            except Exception as e:
                logging.exception(e)

    def send(self, data, address):
        """
        发送消息
        :param data: 数据
        :param address: 地址
        """
        self.__socket__.sendto(data, address)

    def close(self):
        """关闭"""
        self.__active__ = False
        self.__socket__.close()



class TcpServer(object):

    """TCP 服务端"""

    def __init__(self,
                 local_addr="0.0.0.0",
                 port=0,
                 on_message=None,
                 rcv_buf_size=1024 << 4):
        """
        TCP server
        :param local_addr: 本地地址
        :param port: 端口
        :param on_message: 处理函数, (client, address, data)
        :param rcv_buf_size: 接收的缓冲区大小
        """
        if on_message is not None:
            self.on_message = on_message
        self.__active__ = True
        self.local_addr = (local_addr, port)
        self.address = self.local_addr
        self.rcv_buf_size = rcv_buf_size
        # 创建socket
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.__thread__ = None
        self.__clients__ = dict()
        ...

    def _receiver(self):
        log.info(f"服务端启动, {self.address}")
        try:
            while self.__active__:
                # 接受客户端连接
                client_socket, addr = self.server_socket.accept()
                self.__clients__[addr] = client_socket
                log.info(f"收到来自 {addr} 的连接")
                try:
                    # 接收数据
                    data = client_socket.recv(self.rcv_buf_size)
                    log.info(f"收到数据: {data.decode('utf-8')}")
                    self.on_message(client_socket, addr, data)

                    # # 发送响应
                    # response = "你好，客户端！".encode('utf-8')
                    # client_socket.send(response)
                finally:
                    # 关闭客户端连接
                    client_socket.close()
        except KeyboardInterrupt:
            log.debug(f"服务端关闭: {self.address}")
        finally:
            self.server_socket.close()
            self.__thread__ = None
        ...

    def start(self):
        if self.__thread__ is not None:
            raise Exception(f"{self.address} 服务端已启动...")

        self.server_socket.bind(self.local_addr)
        self.address = self.server_socket.getsockname()
        # 开始监听，设置最大连接数
        self.server_socket.listen(100_000)
        self.__thread__ = executor.start_thread(name='tcp-server-' + str(self.address[1]),
                                                daemon=True,
                                                target=self._receiver)
        log.info("启动tcp-server thread...")