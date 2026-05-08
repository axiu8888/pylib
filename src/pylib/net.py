from __future__ import annotations

import abc
import asyncio
import logging
import socket
from abc import ABC
from typing import Optional, Tuple

from . import logger, utils, looper

log = logger.get_logger()

__network_looper__: looper.Looper = looper.Looper("NetworkLooper")


class Connector(ABC):
    """
    连接器
    """

    @abc.abstractmethod
    def connector_connect(self):
        """连接"""
        raise IOError("请实现[ connector_connect ]函数")

    @abc.abstractmethod
    def connector_is_connected(self) -> bool:
        """是否已连接"""
        raise IOError("请实现[ connector_is_connected ]函数")

    def connector_on_failure(self, e: Exception):
        """连接失败"""
        pass


class ProxyConnector(Connector):

    def __init__(self, is_connected, connect, on_failure=None):
        self.connector_is_connected = is_connected
        self.connector_connect = connect
        self.connector_on_failure = lambda e: ... if on_failure is None else on_failure
        pass

    def connector_connect(self):
        pass

    def connector_is_connected(self) -> bool:
        pass

    def connector_on_failure(self, e: Exception):
        pass


class AutoConnector:
    """
    自动连接器
    :param target: 连接的对象
    :param auto: 是否自动连接
    :param interval: 自动连接的间隔
    :param unit: 间隔的时间单位，默认秒
    """

    def __init__(
        self,
        target: Connector,
        interval: float = 30,
        unit=looper.TimeUnit.SECONDS,
        factor: float = 3,
        max_interval: float = 5 * 60,
        my_looper: looper.Looper = None,
    ):
        self.target = target
        self.interval = unit.to_second(interval)
        self.factor = unit.to_second(factor)
        self.max_interval = min(
            max(unit.to_second(max_interval), self.interval), unit.to_second(30 * 60)
        )
        self.__future__: looper.ScheduledFuture[object] = None
        self.__lock__ = False
        self.my_looper = my_looper or __network_looper__
        self.in_loop = self.my_looper.run
        pass

    def __connect__(self):
        try:
            if self.target.connector_is_connected() or self.__lock__:
                return  # 正在尝试，不做处理
            self.__lock__ = True
            if not self.target.connector_is_connected():
                self.target.connector_connect()
        except Exception as e:
            self.target.connector_on_failure(e)
        finally:
            self.__lock__ = False
        pass

    def start(
        self,
        auto: bool = None,
        delay: int = None,
        interval: float = None,
        unit=looper.TimeUnit.SECONDS,
    ):
        """
        开始自动连接
        :param auto: 是否自动连接
        :param interval: 自动连接的间隔
        :param unit: 间隔的时间单位，默认秒
        """
        if interval is not None and self.interval != unit.to_second(interval):
            self.interval = unit.to_second(interval)
        if delay is None:
            delay = self.interval
        if auto:
            if self.__future__:
                self.__future__.cancel(True)
            self.__future__ = looper.executor.schedule_at_fixed_rate(
                self.__connect__,
                initial_delay=delay,
                period=max(self.interval, 1),
                unit=looper.TimeUnit.SECONDS,
            )
        else:
            self.stop()
        pass

    def stop(self):
        """
        停止自动连接
        """
        if self.__future__:
            self.__future__.cancel(True)  # 取消调度
            self.__future__ = None
        pass


def get_free_port():
    """获取一个可用的端口号"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", 0))  # 0表示自动选择可用端口
        s.listen(1)
        port = s.getsockname()[1]
    return port


class UdpListener(ABC):
    """UDP监听器"""
    def __init__(self, log_level=logging.INFO):
        self.log_level = log_level
        pass

    def on_start(self, service: Udp):
        """收到数据时自动调用"""
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[Udp] local: {service.local_address}, on_start")
        pass

    @abc.abstractmethod
    def on_message(self, service: Udp, data: bytes | bytearray | memoryview[int], address: Tuple[str, int]):
        """收到数据时自动调用"""
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[Udp] local: {service.local_address}, on_message, address[{address}], data[{len(data)}]: {data}")
        pass

    def on_error(self, service: Udp, err: Exception):
        """收到数据时自动调用"""
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[Udp] local: {service.local_address}, on_error, err: {err}")
        pass

    def on_stop(self, service: Udp):
        """收到数据时自动调用"""
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[Udp] local: {service.local_address}, on_stop")
        pass


class Udp(asyncio.DatagramProtocol):

    """自定义 UDP 协议，处理接收到的数据"""
    def __init__(self,
                 port: int,
                 host: str="0.0.0.0",
                 listener: UdpListener = None,
                 my_looper: looper.Looper = None,):
        self.__active__ = False
        self.transport = None
        self.local_address = (host, port)
        self.listener = listener  # 可选的回调函数
        self.my_looper = my_looper or __network_looper__
        async def __bind__():
            self.transport, _ = await self.my_looper.event_loop.create_datagram_endpoint(lambda: self, local_addr=(host, port))
        self.my_looper.run(__bind__())
        pass

    def connection_made(self, transport):
        self.transport = transport
        self.__active__ = True
        try:
            if self.listener:
                self.listener.on_start(service=self)
        except Exception as e:
            log.warning(f"[{self.local_address}] WARING[raise error, on_start]: {e}")

    def datagram_received(self, data, addr):
        """收到数据时自动调用"""
        try:
            if self.listener:
                self.listener.on_message(service=self, data=data, address=addr)
        except Exception as e:
            log.warning(f"[{self.local_address}] WARING[raise error, on_message]: {e}")

    def error_received(self, exc):
        try:
            if self.listener:
                self.listener.on_error(service=self, err=exc)
            else:
                log.warning(f"[{self.local_address}] 发生错误: {exc}")
        except Exception as e:
            log.warning(f"[{self.local_address}] WARING[raise error, on_error]: {e}")

    def close(self):
        if not self.__active__:
            return
        try:
            self.__active__ = False
            self.transport.close()
            if self.listener:
                self.listener.on_stop(service=self)
        except Exception as e:
            log.warning(f"[{self.local_address}] WARING[raise error, on_stop]: {e}")

    def is_active(self):
        return self.__active__

    def send(self, message, address):
        """发送消息到指定地址"""
        if isinstance(message, str):
            message = message.encode('utf-8')
        self.transport.sendto(message, address)



class TcpWriter(object):
    """TCP设备"""

    def __init__(self, writer: asyncio.StreamWriter, address: Optional[tuple[str, int]]):
        self.id = f"{address[0]}:{address[1]}"
        self.writer = writer
        self.address = address
        self.closed = False
        pass

    def write(self, data: bytes | bytearray | memoryview[int]):
        """
        发送数据
        :param data: 数据
        """
        if not self.closed:
            self.writer.write(data)
        else:
            log.warning(f"{self.id} closed")
        pass

    def close(self):
        """关闭"""
        self.writer.close()
        self.closed = True
        pass


class TcpServerListener(object):
    """TCP服务端监听"""

    def __init__(self, log_level=logging.INFO):
        self.log_level = log_level
        pass

    def on_start(self, address: Optional[tuple[str, int]]):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpServer] on_start, address[{address}]")
        pass

    def on_stop(self, address: Optional[tuple[str, int]]):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpServer] on_stop, address[{address}]")
        pass

    def on_active(self, client: TcpWriter, address: Optional[tuple[str, int]]):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpServer] on_active: {address}")
        pass

    def on_message(
        self, client: TcpWriter, address: Optional[tuple[str, int]], data: bytes
    ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level,
                f"[TcpServer] on_message, remote: {address}, data[{len(data)}]: {data}",
            )
        pass

    def on_inactive(self, client: TcpWriter, address: Optional[tuple[str, int]]):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpServer] on_inactive: {address}")
        pass


class TcpServer(object):
    """
    TCP 服务端
    :param local_addr: 本地地址
    :param port: 端口
    :param listener: 监听
    :param rcv_buf_size: 接收的缓冲区大小
    """

    def __init__(
        self,
        local_addr="0.0.0.0",
        port: int = 0,
        name: str = None,
        listener: TcpServerListener = None,
        rcv_buf_size: int = 1024 << 4,
        my_looper: looper.Looper = None,
    ):
        self.name = name
        self.listener = (
            listener
            if listener is not None
            else TcpServerListener(log_level=logging.NOTSET)
        )
        self.__active__ = True
        self.local_addr = (local_addr, port)
        self.address = self.local_addr
        self.rcv_buf_size = rcv_buf_size
        self.server = None
        self.__thread__ = None
        self.__clients__ = dict()
        self.my_looper = my_looper or __network_looper__
        self.in_loop = self.my_looper.run
        ...

    def clients(self):
        return self.__clients__

    def __exp__(self, e: Exception):
        log.exception(e)
        pass

    def wrap_writer(self, writer: asyncio.StreamWriter, address: Optional[tuple[str, int]]):
        return TcpWriter(writer, address)

    async def __receiver__(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ):
        address = writer.get_extra_info("peername")
        tcp_writer = self.wrap_writer(writer, address)
        if not isinstance(tcp_writer, TcpWriter):
            log.error(f"{address} 创建TcpWriter失败")
            tcp_writer.close()
            return
        self.__clients__[address] = tcp_writer
        try:
            utils.try_catch(
                self.listener.on_active, self.__exp__, client=tcp_writer, address=address
            )
            await writer.drain()
            while self.__active__:
                data = await reader.read(self.rcv_buf_size)
                if not data or len(data) == 0:
                    break  # 客户端结束
                utils.try_catch(
                    self.listener.on_message,
                    self.__exp__,
                    client=tcp_writer,
                    address=address,
                    data=data,
                )
        except Exception as e:
            log.warning(f"TCP客户端 {address} 错误: {e}")
        finally:
            if address in self.__clients__: del self.__clients__[address]
            writer.close()
            await writer.wait_closed()
            utils.try_catch(
                self.listener.on_inactive, self.__exp__, client=tcp_writer, address=address
            )
        pass

    async def __start__(self):
        """启动服务器"""
        address = None
        try:
            server = await asyncio.start_server(
                self.__receiver__, self.address[0], self.address[1]
            )
            self.server = server

            address = server.sockets[0].getsockname()
            log.debug(f"TCP服务端启动, {address}")
            if self.listener:
                utils.try_catch(self.listener.on_start, self.__exp__, address=address)
            async with server:
                await server.serve_forever()
        except Exception as e:
            self.__exp__(e)
        finally:
            log.debug(f"TCP服务端关闭: {self.address}")
            self.server.close()
            self.server = None
            self.__thread__ = None
            if self.listener:
                utils.try_catch(self.listener.on_stop, self.__exp__, address=address)
        pass

    def start(self):
        if self.__thread__ is not None:
            raise Exception(f"{self.address} 服务端已启动...")
        self.__thread__ = looper.start_thread(
            name="tcp-server-" + str(self.address[1]),
            target=lambda: asyncio.run(self.__start__()),
            daemon=True,
        )
        pass

    def stop(self):
        if self.server is not None:
            return

        async def async_close():
            await self.server.close()
            self.server = None

        self.in_loop(async_close())
        pass


class TcpClientListener(object):
    """TCP客户端监听"""

    def __init__(self, log_level=logging.DEBUG):
        self.log_level = log_level
        pass

    def on_connected(self, client: TcpClient):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpClient][{client.address}] on_connected")
        pass

    def on_disconnected(self, client: TcpClient, auto: bool = False):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpClient][{client.address}] on_disconnected")
        pass

    def on_message(self, client: TcpClient, data: bytes):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[TcpClient][{client.address}] on_message: {data}"
            )
        pass


class TcpClient(object):

    def __init__(
        self,
        address: Tuple[str, int],
        limit: int = 1024 << 10,
        ssl=None,
        buffer_size: int = 4 * (1024 << 10),
        auto_connect=False,
        reconnect_interval=30,
        listener: TcpClientListener = None,
        my_looper: looper.Looper = None,
    ):
        self.address = address
        self.limit = limit
        self.ssl = ssl
        self.buffer_size = buffer_size
        self.auto_connect = auto_connect
        self.reconnect_interval = reconnect_interval
        self.listener = listener
        self.my_looper = my_looper or __network_looper__
        self.in_loop = self.my_looper.run

        self.__reader__: asyncio.StreamReader = None
        self.__writer__: asyncio.StreamWriter = None

        connector = ProxyConnector(
            is_connected=lambda: self.is_connected(),
            connect=lambda: self.in_loop(self.__connect__(False)),
            on_failure=None,
        )
        self.auto_connector = AutoConnector(
            target=connector, interval=self.reconnect_interval, my_looper=self.my_looper
        )

        self.__connected__ = False
        self.__disconnected__ = False
        pass

    def on_exp(self, e: Exception):
        logging.exception(e)

    async def __connect__(self, throw=True):
        try:
            reader, writer = await asyncio.open_connection(
                host=self.address[0],
                port=self.address[1],
                limit=self.limit,
                ssl=self.ssl,
            )
            self.__reader__ = reader
            self.__writer__ = writer
            self.__connected__ = True

            async def do_read():
                while self.is_connected():
                    try:
                        data = await reader.read(self.buffer_size)
                        if data:
                            self.listener.on_message(client=self, data=data)
                        else:
                            self.__reader__ = None
                            self.__writer__ = None
                            self.__connected__ = False
                            writer.close()
                            await writer.wait_closed()
                            self.listener.on_disconnected(
                                client=self, auto=not self.__disconnected__
                            )
                    except Exception as e:
                        self.on_exp(e)

            self.in_loop(do_read())
            self.listener.on_connected(client=self)
        except (ConnectionRefusedError, OSError) as e:
            self.__connected__ = False
            if throw:
                raise e
            self.on_exp(e)
        except asyncio.CancelledError:
            pass

    def is_connected(self):
        return self.__writer__ is not None and self.__connected__

    def connect(self, auto_connect: bool = None):
        if self.__connected__:
            return
        if auto_connect is not None:
            self.auto_connect = auto_connect
        self.__disconnected__ = False
        if self.auto_connect:
            self.auto_connector.start(
                auto=self.auto_connect, delay=0, interval=self.reconnect_interval
            )
        else:
            self.in_loop(self.__connect__()).result()

    def disconnect(self):
        try:
            if self.__writer__ is not None:
                self.__writer__.close()
                self.in_loop(self.__writer__.wait_closed()).result()
                self.listener.on_disconnected(client=self, auto=False)
        finally:
            self.__disconnected__ = True
            self.__connected__ = False
            self.__reader__ = None
            self.__writer__ = None
        pass

    def send(self, msg: str | bytes | bytearray):
        if self.is_connected():
            if isinstance(msg, str):
                self.__writer__.write(msg.encode("utf-8"))
            else:
                self.__writer__.write(msg)
            self.in_loop(self.__writer__.drain()).result()
        else:
            raise Exception(f"TCP客户端未连接，address: {self.address}")
