import asyncio
import inspect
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

def __try_catch__(fun, *args, **kwargs):
    try:
        return fun(*args, **kwargs)
    except Exception as e:
        logging.exception(e)


def __running__():
    # # 使用 cron 表达式来定义每天早上9点执行 job 函数
    # schedule.every().minute.at(":05").do(job)  # 每分钟的第5秒执行一次
    # schedule.every().second.do(job)  # 每秒执行一次
    while True:
        schedule.run_pending()
        time.sleep(0.01)


# 开启线程调度
threading.Thread(target=__running__, daemon=True, name="scheduler").start()
__sleeping__ = False

def __sleep__(seconds = 1.0):
    if __sleeping__:
        return
    while True:
        time.sleep(seconds)

def run_async(job, delay: float = 0.0, *args, **kwargs):
    __job__: schedule.Job = None
    def do_job():
        try:
            time.sleep(delay)
            job(*args, **kwargs)
        except Exception as e:
            logging.exception(e)
        finally:
            cancel_job(__job__)
    __job__: schedule.Job = schedule.every(0).do(job_func=do_job)



def every(interval: int = 1, unit: Unit = None, at: str = None, job=None, sleep_seconds = -1) -> schedule.Job:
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
    try:
        if at:
            return every_unit.at(at).do(lambda: __try_catch__(job))
        else:
            return every_unit.do(lambda: __try_catch__(job))
    finally:
        if sleep_seconds and sleep_seconds > 0:
            __sleep__(sleep_seconds)


def cancel_job(job: schedule.Job):
    """
    取消调度
    :param job:
    :return:
    """
    if job and isinstance(job, schedule.Job):
        schedule.cancel_job(job)
    ...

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

def is_async_function(func):
    """检查函数是否为异步函数"""
    return inspect.iscoroutinefunction(func)

def is_coroutine(obj):
    """判断一个对象是否是协程"""
    return inspect.iscoroutine(obj)


def asyncio_run(main):
    task = main
    try:
        if inspect.ismethod(main) or inspect.isfunction(main): #如果不是异步函数，自动创建异步函数
            if is_async_function(main):
                task = main()
            else:
                async def async_main():
                    main()
                task = async_main()
        loop = asyncio.get_running_loop()
    except RuntimeError:  # 如果没有运行的事件循环
        asyncio.run(task)
    else:
        # 如果已经有运行的事件循环，你可以选择创建一个任务或者直接等待
        # 注意：这里根据你的需求来决定，直接等待可能会阻塞当前循环
        loop.create_task(task)
    ...

def get_event_loop(auto_create=True) -> asyncio.AbstractEventLoop:
    try:
        return asyncio.get_event_loop()
    except RuntimeError:
        if auto_create:
            asyncio.set_event_loop(asyncio.new_event_loop())
            return asyncio.get_event_loop()
    return None


def start_thread(target=None, name=None, daemon=True, *args, **kwargs):
    """
    启动一个线程
    :param name: 线程名
    :param daemon: 是否为守护线程
    :param target: 处理程序
    :param args: 参数
    """
    if target is None:
        raise Exception("target不能为None")
    t = threading.Thread(target=target, args=args, kwargs=kwargs)
    if name is not None:
        t.name = name
    if daemon is not None:
        t.daemon = daemon
    t.start()
    return t