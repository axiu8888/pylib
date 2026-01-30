from __future__ import annotations

import abc
import datetime
import logging
import os.path
import sys
from logging import handlers

global_fmt: str = (
    "%(asctime)s [%(levelname)s] %(threadName)s [%(name)s] - %(filename)s:%(lineno)d -->: %(message)s"
)
global_datefmt: str = "%Y-%m-%d %H:%M:%S.%f"
global_level: int = logging.INFO
__loggers__ = {}


def basicConfig(
        level: int = global_level,
        format: str = global_fmt,
        datefmt: str = global_datefmt,
        filename: str = None,
        encoding: str = "utf-8",
):
    logging.basicConfig(
        level=level,
        format=format,
        datefmt=datefmt,
        filename=filename,  # 日志文件路径
        encoding=encoding,  #
        filemode="a",  # 文件模式，'a' 表示追加模式，'w' 表示写入模式（覆盖）
    )


class CustomHandler(logging.StreamHandler):
    """
    自定义文件输出
    """

    def __init__(self, filename: str, mode="a", encoding="utf-8", delay=False):
        super().__init__()
        if not os.path.exists(os.path.dirname(filename)):
            os.makedirs(os.path.dirname(filename))
        handler = logging.FileHandler(filename, mode, encoding, delay)
        handler.setFormatter(CustomFormatter(global_fmt, datefmt=global_datefmt))  # 使用自定义 Formatter
        self.handler = handler

    def emit(self, record):
        # 格式化日志记录
        s = self.format(record)
        # 输出到文件
        self.handler.emit(record)

    def close(self):
        if "handler" in self.__dict__:
            self.handler.close()
        super().close()


class CustomFormatter(logging.Formatter):
    """
    自定义日志格式
    """

    def formatTime(self, record, datefmt=None):
        if datefmt:
            s = datetime.datetime.fromtimestamp(record.created).strftime(datefmt)
        else:
            t = datetime.datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
            s = f"{t}.{int(record.msecs):03d}"
        return s

    # def format(self, record):
    #     return logging.Formatter.format(self, record)


def __add_handler__(log: logging.Logger, filename: str, timed_rotating: bool):
    # 日志文件
    if filename:
        if timed_rotating:
            file = handlers.TimedRotatingFileHandler(
                filename=filename, when="D", interval=0, backupCount=4, encoding="utf-8"
            )  # 往文件里写入#指定间隔时间自动生成文件的处理器
            file.suffix = "%Y-%m-%d"
            # 实例化TimedRotatingFileHandler
            # interval是时间间隔，backupCount是备份文件的个数，如果超过这个个数，就会自动删除，when是间隔的时间单位，单位有以下几种：
            # S 秒、M 分、H 小时、D 天、W 每星期（interval=0时代表星期一）
            # midnight 每天凌晨
        else:
            file = CustomHandler(filename=filename)
        file.setFormatter(
            CustomFormatter(global_fmt, datefmt=global_datefmt)
        )  # 使用自定义 Formatter
        log.addHandler(file)  # 添加自定义的处理器
    pass


def __new__(
        name: str = None, level: int = global_level, filename=None, timed_rotating=False
) -> logging.Logger:
    log = logging.getLogger(name)
    log.setLevel(level)
    if log.handlers:
        return log
    __add_handler__(log=log, filename=filename, timed_rotating=timed_rotating)
    # 控制台打印
    console = logging.StreamHandler()
    console.setFormatter(CustomFormatter(global_fmt, datefmt=global_datefmt))
    log.addHandler(console)  # 添加自定义的处理器
    return log


def __handler_exception__(exctype, value, traceback):
    print("__handler_exception__", exctype, "\n")
    get_logger().fatal(
        "[%s] system has a Fatal Error",
        (datetime.datetime.now()),
        exc_info=value,
        stack_info=traceback,
    )


sys.excepthook = __handler_exception__


class ILogger(abc.ABC):

    def isDebug(self) -> bool:
        pass

    def isInfo(self) -> bool:
        pass

    def isWarn(self) -> bool:
        pass

    def isWarning(self) -> bool:
        pass

    def isError(self) -> bool:
        pass

    def print(self, level: int, msg: str) -> None:
        pass

    def checkLevel(self, level: int) -> bool:
        pass

    pass


def print(log: logging.Logger, level: int, msg: str) -> None:
    if level == logging.DEBUG:
        log.debug(msg)
    elif level == logging.INFO:
        log.info(msg)
    elif level == logging.WARNING:
        log.warning(msg)
    elif level == logging.ERROR:
        log.error(msg)
    elif level == logging.FATAL:
        log.fatal(msg)
    elif level == logging.CRITICAL:
        log.critical(msg)
    elif level == logging.NOTSET:
        log.notset(msg)


# 获取日志记录器
def get_logger(
        name: str = "root", level: int = global_level, filename=None, timed_rotating=False
) -> logging.Logger | ILogger:
    if name in __loggers__:
        log = __loggers__[name]
    else:
        log = __new__(name=name, level=level, filename=filename, timed_rotating=timed_rotating)
        __loggers__[name if name else "root"] = log
    log.setLevel(level)
    if filename and len(log.handlers) <= 1:
        __add_handler__(log=log, filename=filename, timed_rotating=timed_rotating)

    log.setLogLevel = lambda l: setLogLevel(l, log)
    log.isDebug = lambda: log.isEnabledFor(logging.DEBUG)
    log.isInfo = lambda: log.isEnabledFor(logging.INFO)
    log.isWarn = lambda: log.isEnabledFor(logging.WARNING)
    log.isWarning = lambda: log.isEnabledFor(logging.WARNING)
    log.isError = lambda: log.isEnabledFor(logging.ERROR)
    log.checkLevel = lambda level: log.isEnabledFor(level)
    log.print = lambda level, msg: print(log, level, msg)
    return log


def setLogLevel(level: str, log: logging.Logger):
    """
    设置日志等级
    :param level: 等级 debug/info/warning/error/critical
    :param log: 日志
    :return:
    """
    if level.lower() == "debug":
        log.setLevel(logging.DEBUG)
    elif level.lower() == "info":
        log.setLevel(logging.INFO)
    elif level.lower() == "warn":
        log.setLevel(logging.WARN)
    elif level.lower() == "error":
        log.setLevel(logging.ERROR)
    elif level.lower() == "critical":
        log.setLevel(logging.CRITICAL)
    else:
        log.setLevel(logging.INFO)

# 测试日志记录
# log.info('start....')
