import logging
from abc import ABC
from typing import Generic, TypeVar, Optional, Callable

from pylib import dateutils, logger

TDevice = TypeVar("TDevice", bound="Device")
"""设备泛型变量"""

TDeviceListener = TypeVar("TDeviceListener", bound="DeviceListener")
"""设备监听泛型变量"""


log = logger.get_logger()


class Device:

    __timeout__: int = 30
    "超时时长"

    def __init__(self, id: str, localAddr: Optional[tuple[str, int]], remoteAddr: Optional[tuple[str, int]]):
        self.id = id
        self.localAddr = localAddr
        self.remoteAddr = remoteAddr
        self.activeAt = dateutils.now()
        self.__timeout__ = 30
        pass

    @property
    def isActive(self) -> bool:
        return dateutils.now() - self.activeAt > self.__timeout__

    def __str__(self) -> str:
        # fmt: off
        return (f"{type(self).__name__}("
                f"{self.id}"
                f", local={f'{self.localAddr[0]}:{self.localAddr[1]}' if self.localAddr else 'None'}"
                f", remote={f'{self.remoteAddr[0]}:{self.remoteAddr[1]}' if self.remoteAddr else 'None'}"
                f")")
        # fmt: on


class DeviceListener(ABC, Generic[TDevice]):
    """设备监听器，TDevice 由子类绑定为具体的 XXXDevice 类型"""

    def __init__(self, log_level: int = logging.NOTSET):
        self.log_level = log_level
        pass

    def on_online(self, id: str, device: TDevice):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[{type(self).__name__}] on_online, device: {device}")
        pass

    def on_offline(self, id: str, device: TDevice):
        if log.checkLevel(self.log_level):
            log.print(self.log_level, f"[{type(self).__name__}] on_offline, device: {device}")
        pass


class DeviceManager(Generic[TDevice, TDeviceListener]):

    def __init__(self):
        """
        设备管理
        :param listener: 监听
        """
        self.__listeners__: list[TDeviceListener] = []
        self.__devices__: dict[str, TDevice] = {}
        pass

    def listeners(self):
        return self.__listeners__

    def addListener(self, listener: TDeviceListener):
        if listener not in self.__listeners__:
            self.__listeners__.append(listener)

    def removeListener(self, listener: TDeviceListener):
        if listener in self.__listeners__:
            self.__listeners__.append(listener)

    def callListener(self, handle: Callable[[TDeviceListener], None]):
        for l in self.listeners():
            try:
                handle(l)
            except Exception as e:
                log.exception(e)

    def devices(self) -> dict[str, TDevice]:
        return self.__devices__

    def size(self) -> int:
        return len(self.devices())

    def get(self, id: str) -> TDevice | None:
        return self.devices()[id] if id in self.devices() else None

    def put(self, id: str, device: TDevice):
        self.devices()[id] = device
        self.callListener(lambda l: l.on_online(id, device))

    def remove(self, id: str) -> TDevice | None:
        if id not in self.devices():
            return None
        d = self.devices().pop(id)
        if d is not None:
            self.callListener(lambda l: l.on_offline(id, d))
        return d


class ExpiredTimer:

    def __init__(self):
        pass


# ~
