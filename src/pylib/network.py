from __future__ import annotations

import abc
import asyncio
import logging
import socket
from typing import Optional, Tuple

from . import looper, utils
from .logger import get_logger

log = get_logger()

__network_looper__: looper.Looper = looper.Looper("NetworkLooper")


class Connector(object):
    """
    连接器
    """

    @abc.abstractmethod
    def connector_connect(self):
        """连接"""
        pass

    @abc.abstractmethod
    def connector_is_connected(self) -> bool:
        """是否已连接"""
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
        my_looper: looper.Looper = None,
    ):
        self.target = target
        self.interval = unit.to_second(interval)
        self.__future__: looper.ScheduledFuture[object] = None
        self.__trying__ = False
        self.my_looper = my_looper or __network_looper__
        self.in_loop = __network_looper__.run
        pass

    def __connect__(self):
        try:
            if self.target.connector_is_connected() or self.__trying__:
                return  # 正在尝试，不做处理
            self.__trying__ = True
            if not self.target.connector_is_connected():
                self.target.connector_connect()
        except Exception as e:
            log.warn("auto reconnect error: {}".format(e))
        finally:
            self.__trying__ = False
        pass

    def start(
        self, auto: bool = None, interval: float = None, unit=looper.TimeUnit.SECONDS
    ):
        """
        开始自动连接
        :param auto: 是否自动连接
        :param interval: 自动连接的间隔
        :param unit: 间隔的时间单位，默认秒
        """
        if interval is not None and self.interval != unit.to_second(interval):
            self.interval = unit.to_second(interval)
        if auto:
            if self.__future__:
                self.__future__.cancel(True)
            self.__future__ = looper.executor.schedule_at_fixed_rate(
                self.__connect__,
                initial_delay=0,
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


class Udp(object):
    """UDP服务端"""

    def __init__(self, local_addr="", port=0, on_message=None, rcv_buf_size=1024 << 4):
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
        self.__thread__ = looper.executor.start_thread(
            name="udp-" + str(self.port()), daemon=True, target=self._receiver
        )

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
                    if log.isDebug():
                        log.debug(f"{addr} ==>: {data}")
                    pass  # ignored
                else:
                    self.on_message(data, addr)
            except Exception as e:
                log.exception(e)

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


class TcpServerListener(object):
    """TCP服务端监听"""

    def __init__(self, log_level=logging.INFO):
        self.log_level = log_level
        pass

    def on_start(self):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, "[TcpServer] on_start")
        pass

    def on_stop(self):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, "[TcpServer] on_stop")
        pass

    def on_active(self, client: asyncio.StreamWriter, address: Optional[(str, int)]):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[TcpServer] on_active: {address}")
        pass

    def on_message(
        self, client: asyncio.StreamWriter, address: Optional[(str, int)], data: bytes
    ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level,
                f"[TcpServer] on_message, remote: {address}, data[{len(data)}]: {data}",
            )
        pass

    def on_inactive(self, client: asyncio.StreamWriter, address: Optional[(str, int)]):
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
        self.looper = __network_looper__
        self.looper_run = __network_looper__.run
        ...

    def __exp__(self, e: Exception):
        log.exception(e)
        pass

    async def __receiver__(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ):
        address = writer.get_extra_info("peername")
        self.__clients__[address] = writer
        try:
            utils.try_catch(
                self.listener.on_active, self.__exp__, client=writer, address=address
            )
            await writer.drain()
            while self.__active__:
                data = await reader.read(self.rcv_buf_size)
                if not data or len(data) == 0:
                    break  # 客户端结束
                utils.try_catch(
                    self.listener.on_message,
                    self.__exp__,
                    client=writer,
                    address=address,
                    data=data,
                )
        except Exception as e:
            log.warning(f"TCP客户端 {address} 错误: {e}")
        finally:
            del self.__clients__[address]
            writer.close()
            await writer.wait_closed()
            utils.try_catch(
                self.listener.on_inactive, self.__exp__, client=writer, address=address
            )
        pass

    async def __start__(self):
        """启动服务器"""
        try:
            server = await asyncio.start_server(
                self.__receiver__, self.address[0], self.address[1]
            )
            self.server = server

            address = server.sockets[0].getsockname()
            if log.isDebug():
                log.debug(f"TCP服务端启动, {address}")
            if self.listener:
                utils.try_catch(self.listener.on_start, self.__exp__)
            async with server:
                await server.serve_forever()
        except Exception as e:
            self.__exp__(e)
        finally:
            if log.isDebug():
                log.debug(f"TCP服务端关闭: {self.address}")
            self.server.close()
            self.server = None
            self.__thread__ = None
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

        self.looper_run(async_close())
        pass


class TcpClient(object):

    def __init__(self, address: Tuple[str, int]):
        self.address = address
        pass
