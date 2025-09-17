

from pymitter import EventEmitter
from typing import Any, Callable, TypeVar

Fun = TypeVar("Fun", bound=Callable[..., Any])
T = TypeVar("T")

emitter = EventEmitter()
"""
事件订阅发射器
"""


def on(name: str, fun: Fun):
    """
    订阅事件
    :param name:事件名
    :param fun: 函数
    :return: 返回 None
    """
    emitter.on(name, fun)
    ...


def off(name: str, fun: Fun):
    """
    取消订阅事件
    :param name:事件名
    :param fun: 函数
    :return: 返回 None
    """
    emitter.off(name, fun)
    ...


def emit(name: str, msg, is_async = False):
    """
    发布事件
    :param name: 事件名称
    :param msg: 消息
    :param is_async: 是否异步
    :return: 返回None
    """
    if is_async:
        emitter.emit_async(name, msg)
    else:
        emitter.emit(name, msg)
    ...


