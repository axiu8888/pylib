
from src.pylib import logger, eventbus

log = logger.get_logger()


def on_event1(evt):
    log.info(f"event1: {evt}")
    ...


def on_event2(evt):
    log.info(f"event2: {evt}")
    ...


if __name__ == '__main__':
    print("\n")

    # pip install pymitter

    # 订阅事件
    eventbus.on("event1", on_event1)
    eventbus.on("event2", on_event2)

    # 发布事件
    eventbus.emit("event1", "Hello, World!")
    eventbus.emit("event2", {"key": "value"})

    # 取消订阅
    eventbus.off("event1", on_event1)

    # 发布事件
    eventbus.emit("event1", "Hello, World!")
    eventbus.emit("event2", {"key": "value"})

    ...



