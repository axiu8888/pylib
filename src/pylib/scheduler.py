import logging
import threading
import time
from enum import Enum

import schedule


class Unit(Enum):
    """
    单位
    """

    second = 'second',
    """ 秒 """
    minute = 'minute',
    """ 分钟 """
    hour = 'hour',
    """ 小时 """
    day = 'day',
    """ 天 """
    week = 'week',
    """ 周 """
    pass


def __running():
    # # 使用 cron 表达式来定义每天早上9点执行 job 函数
    # schedule.every().minute.at(":05").do(job)  # 每分钟的第5秒执行一次
    # schedule.every().second.do(job)  # 每秒执行一次
    while True:
        schedule.run_pending()
        time.sleep(1)


# 开启线程调度
threading.Thread(target=__running, daemon=True, name="scheduler").start()
__sleeping__ = False


def __sleep__(seconds: any = 1.0):
    if __sleeping__:
        return
    while True:
        time.sleep(seconds)


def every(interval: int = 1, unit: Unit = None, at: str = None, job=None, sleep_seconds: any = -1):
    """
    开启调度
    1、如果是每10秒调度一次: every(interval=10, unit=Unit.second, at=None, job=do_something)
    2、如果是每小时的第5分钟执行一次: every(unit=Unit.hour, at=':05', job=do_something)

    :param unit: 间隔，默认1
    :param unit: 执行单位
    :param at: 实行时机，如:
        每分钟的第五秒调度一次 schedule.every().minute.at(":05").do(job)
        每天早晨9点调度一次 schedule.every().day.at(":09").do(job)
        每分钟调度一次 schedule.every().minute.at(":00").do(job)
    :param job:
    :param sleep_seconds: 开启sleep调度
    :return:
    """
    if not job:
        raise ValueError("job不能为None")

    se = schedule.every(interval=interval)
    if unit == Unit.second:
        every_unit = se.seconds
    elif unit == Unit.minute:
        every_unit = se.minutes
    elif unit == Unit.day:
        every_unit = se.days
    elif unit == Unit.week:
        every_unit = se.weeks
    else:
        every_unit = se.seconds

    def run():
        try:
            job()
        except Exception as e:
            logging.exception(e)

    if at:
        every_unit.at(at).do(run)
    else:
        every_unit.do(run)

    if sleep_seconds and sleep_seconds > 0:
        __sleep__(sleep_seconds)


def start_schedule(delay=0.0, job=None) -> threading.Timer:
    """
    开启调度
    :param delay: 调度延迟执行时间
    :param job: 执行的调度
    :return: 返回 threading.Timer
    """
    timer = threading.Timer(interval=delay, function=job)
    timer.start()
    return timer
