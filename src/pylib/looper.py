import asyncio
import heapq
import inspect
import logging
import queue
import threading
import time
import uuid
from argparse import ArgumentError
from asyncio import AbstractEventLoop

from enum import Enum
from threading import Lock, Condition
from typing import Callable, Optional, Any, TypeVar, Generic


def is_function_or_method(func):
    return inspect.ismethod(func) or inspect.isfunction(func)


def is_async_function(func):
    """检查函数是否为异步函数"""
    return inspect.iscoroutinefunction(func)


def is_coroutine(obj):
    """判断一个对象是否是协程"""
    return inspect.iscoroutine(obj)


T = TypeVar("T")


class TimeUnit(Enum):
    """
    时间单位
    """

    NANOSECONDS = ("nanoseconds",)
    """ 纳秒 """

    MICROSECONDS = ("microseconds",)
    """ 微妙 """

    MILLISECONDS = ("milliseconds",)
    """ 毫秒 """

    SECONDS = ("seconds",)
    """ 秒 """

    MINUTES = ("minutes",)
    """ 分钟 """

    HOURS = ("hours",)
    """ 小时 """

    DAYS = ("days",)
    """ 天 """

    WEEKS = ("weeks",)
    """ 周 """

    pass

    def to_second(self, value: float) -> float:
        """
        转换为秒，(毫秒是小数点)
        :param value: 值
        :return: 返回秒
        """
        if self == TimeUnit.NANOSECONDS:
            return value / 1000.0 / 1000.0 / 1000.0
        elif self == TimeUnit.MICROSECONDS:
            return value / 1000.0 / 1000.0
        elif self == TimeUnit.MILLISECONDS:
            return value / 1000.0
        elif self == TimeUnit.SECONDS:
            return value
        elif self == TimeUnit.MINUTES:
            return value * 60.0
        elif self == TimeUnit.HOURS:
            return value * (60 * 60.0)
        elif self == TimeUnit.DAYS:
            return value * (24 * 60 * 60.0)
        elif self == TimeUnit.WEEKS:
            return value * (7 * 24 * 60 * 60.0)
        else:
            raise NotImplementedError("不支持的操作...")

    def to_minute(self, value: float) -> float:
        """
        转换为分钟，(毫秒是小数点)
        :param value: 值
        :return: 返回分钟
        """
        return self.to_second(value) / 60.0

    def to_hour(self, value: float) -> float:
        """
        转换为小时，(毫秒是小数点)
        :param value: 值
        :return: 返回小时
        """
        return self.to_minute(value) / 60.0

    def to_day(self, value: float) -> float:
        """
        转换为天，(毫秒是小数点)
        :param value: 值
        :return: 返回天
        """
        return self.to_hour(value) / 24.0

    @staticmethod
    def of(value: str):
        value = value.lower()
        if value == "nanoseconds":
            return TimeUnit.NANOSECONDS
        elif value == "microseconds":
            return TimeUnit.MICROSECONDS
        elif value == "milliseconds":
            return TimeUnit.MILLISECONDS
        elif value == "seconds":
            return TimeUnit.SECONDS
        elif value == "minutes":
            return TimeUnit.MINUTES
        elif value == "hours":
            return TimeUnit.HOURS
        elif value == "days":
            return TimeUnit.DAYS
        elif value == "weeks":
            return TimeUnit.WEEKS
        else:
            raise Exception(f"无法识别值的类型: {value}")

class TaskStatus(Enum):
    SCHEDULED = 1
    CANCELLED = 2
    RUNNING = 3
    COMPLETED = 4


class ScheduledFuture(Generic[T]):
    def __init__(
        self, task_id: str, scheduled_time: float, task_func: Callable[..., T]
    ):
        self.task_id = task_id
        self.scheduled_time = scheduled_time
        self.task_func = task_func
        self.status = TaskStatus.SCHEDULED
        self.lock = Lock()
        self.condition = Condition(self.lock)
        self._result: Optional[T] = None
        self._exception: Optional[Exception] = None

    def cancel(self, may_interrupt_if_running: bool = False) -> bool:
        with self.lock:
            if self.status == TaskStatus.SCHEDULED:
                self.status = TaskStatus.CANCELLED
                self.condition.notify_all()
                return True
            elif self.status == TaskStatus.RUNNING and may_interrupt_if_running:
                # 在实际应用中，这里应该尝试中断线程
                # 但Python中安全地中断线程比较复杂，这里只标记状态
                self.status = TaskStatus.CANCELLED
                return True
            return False

    def cancelled(self) -> bool:
        with self.lock:
            return self.status == TaskStatus.CANCELLED

    def running(self) -> bool:
        with self.lock:
            return self.status == TaskStatus.RUNNING

    def done(self) -> bool:
        with self.lock:
            return self.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED)

    def result(self, timeout: Optional[float] = None) -> T:
        with self.lock:
            if self.status == TaskStatus.COMPLETED:
                if self._exception:
                    raise self._exception
                return self._result

            if self.status == TaskStatus.CANCELLED:
                raise CancelledError("Task was cancelled")

            # 等待任务完成
            if timeout is None:
                self.condition.wait()
            else:
                self.condition.wait(timeout)

            if self.status == TaskStatus.COMPLETED:
                if self._exception:
                    raise self._exception
                return self._result
            elif self.status == TaskStatus.CANCELLED:
                raise CancelledError("Task was cancelled")
            else:
                raise TimeoutError("Timeout waiting for result")

    def exception(self, timeout: Optional[float] = None) -> Optional[Exception]:
        with self.lock:
            if self.status == TaskStatus.COMPLETED:
                return self._exception

            if self.status == TaskStatus.CANCELLED:
                raise CancelledError("Task was cancelled")

            # 等待任务完成
            if timeout is None:
                self.condition.wait()
            else:
                self.condition.wait(timeout)

            if self.status == TaskStatus.COMPLETED:
                return self._exception
            elif self.status == TaskStatus.CANCELLED:
                raise CancelledError("Task was cancelled")
            else:
                raise TimeoutError("Timeout waiting for exception")


class Future(Generic[T]):
    """立即执行任务的Future实现"""

    def __init__(self, task_func: Callable[..., T], *args, **kwargs):
        self.task_func = task_func
        self.args = args
        self.kwargs = kwargs
        self.lock = Lock()
        self.condition = Condition(self.lock)
        self._result: Optional[T] = None
        self._exception: Optional[Exception] = None
        self._done = False
        self._cancelled = False
        self._running = False

    def run(self):
        """执行任务（由线程池调用）"""
        with self.lock:
            if self._cancelled:
                return
            self._running = True

        try:
            result = self.task_func(*self.args, **self.kwargs)
            with self.lock:
                self._result = result
                self._done = True
                self._running = False
                self.condition.notify_all()
        except Exception as e:
            with self.lock:
                self._exception = e
                self._done = True
                self._running = False
                self.condition.notify_all()

    def cancel(self) -> bool:
        with self.lock:
            if not self._done and not self._running:
                self._cancelled = True
                self.condition.notify_all()
                return True
            return False

    def cancelled(self) -> bool:
        with self.lock:
            return self._cancelled

    def running(self) -> bool:
        with self.lock:
            return self._running

    def done(self) -> bool:
        with self.lock:
            return self._done or self._cancelled

    def result(self, timeout: Optional[float] = None) -> T:
        with self.lock:
            if self._done:
                if self._exception:
                    raise self._exception
                return self._result

            if self._cancelled:
                raise CancelledError("Task was cancelled")

            # 等待任务完成
            if timeout is None:
                self.condition.wait()
            else:
                self.condition.wait(timeout)

            if self._done:
                if self._exception:
                    raise self._exception
                return self._result
            elif self._cancelled:
                raise CancelledError("Task was cancelled")
            else:
                raise TimeoutError("Timeout waiting for result")

    def exception(self, timeout: Optional[float] = None) -> Optional[Exception]:
        with self.lock:
            if self._done:
                return self._exception

            if self._cancelled:
                raise CancelledError("Task was cancelled")

            # 等待任务完成
            if timeout is None:
                self.condition.wait()
            else:
                self.condition.wait(timeout)

            if self._done:
                return self._exception
            elif self._cancelled:
                raise CancelledError("Task was cancelled")
            else:
                raise TimeoutError("Timeout waiting for exception")


class ScheduledTask:
    def __init__(
        self,
        scheduled_time: float,
        task_func: Callable[..., Any],
        period: float = 0,
        is_fixed_rate: bool = True,
        future: ScheduledFuture = None,
    ):
        self.scheduled_time = scheduled_time
        self.task_func = task_func
        self.period = period  # 0 表示单次任务
        self.is_fixed_rate = is_fixed_rate  # True: fixed-rate, False: fixed-delay
        self.future = future
        self.task_id = future.task_id if future else str(uuid.uuid4())

    def __lt__(self, other):
        return self.scheduled_time < other.scheduled_time


class ScheduledThreadPoolExecutor:

    _IDX = 1

    def __init__(self, core_pool_size: int = 1):
        self.core_pool_size = core_pool_size
        self.scheduled_tasks = []  # 最小堆，按执行时间排序
        self.immediate_tasks = queue.Queue()  # 立即执行任务队列
        self.lock = Lock()
        self.condition = Condition(self.lock)
        self.workers = []
        self.shutdown_requested = False
        self.running = True

        # 启动工作线程
        for i in range(core_pool_size):
            worker = threading.Thread(target=self._worker_loop, name=f"executor-{ScheduledThreadPoolExecutor._IDX}-{i + 1}")
            worker.daemon = True
            worker.start()
            self.workers.append(worker)

        ScheduledThreadPoolExecutor._IDX = ScheduledThreadPoolExecutor._IDX + 1

    def schedule(
        self,
        command: Callable[..., Any],
        delay: float,
        unit: TimeUnit = TimeUnit.SECONDS,
    ) -> ScheduledFuture:
        """安排任务在指定延迟后执行一次"""
        scheduled_time = time.time() + unit.to_second(delay)
        future = ScheduledFuture(str(uuid.uuid4()), scheduled_time, command)
        task = ScheduledTask(scheduled_time, command, future=future)

        with self.lock:
            if self.shutdown_requested:
                raise RuntimeError("Executor has been shutdown")
            heapq.heappush(self.scheduled_tasks, task)
            self.condition.notify()

        return future

    def schedule_at_fixed_rate(
        self,
        command: Callable[..., Any],
        initial_delay: float,
        period: float,
        unit: TimeUnit = TimeUnit.SECONDS,
    ) -> ScheduledFuture:
        """安排定期执行的任务（固定速率）"""
        initial_delay_seconds = unit.to_second(initial_delay)
        period_seconds = unit.to_second(period)
        scheduled_time = time.time() + initial_delay_seconds
        future = ScheduledFuture(str(uuid.uuid4()), scheduled_time, command)
        task = ScheduledTask(scheduled_time, command, period_seconds, True, future)

        with self.lock:
            if self.shutdown_requested:
                raise RuntimeError("Executor has been shutdown")
            heapq.heappush(self.scheduled_tasks, task)
            self.condition.notify()

        return future

    def schedule_with_fixed_delay(
        self,
        command: Callable[..., Any],
        initial_delay: float,
        delay: float,
        unit: TimeUnit = TimeUnit.SECONDS,
    ) -> ScheduledFuture:
        """安排定期执行的任务（固定延迟）"""
        initial_delay_seconds = unit.to_second(initial_delay)
        delay_seconds = unit.to_second(delay)
        scheduled_time = time.time() + initial_delay_seconds
        future = ScheduledFuture(str(uuid.uuid4()), scheduled_time, command)
        task = ScheduledTask(scheduled_time, command, delay_seconds, False, future)

        with self.lock:
            if self.shutdown_requested:
                raise RuntimeError("Executor has been shutdown")
            heapq.heappush(self.scheduled_tasks, task)
            self.condition.notify()

        return future

    def submit(self, task: Callable[..., T], *args, **kwargs) -> Future[T]:
        """提交一个Callable任务执行，返回Future对象"""
        if self.shutdown_requested:
            raise RuntimeError("Executor has been shutdown")

        future = Future(task, *args, **kwargs)
        self.immediate_tasks.put(future)

        # 通知工作线程有新任务
        with self.condition:
            self.condition.notify()

        return future

    def execute(self, command: Callable[..., Any], *args, **kwargs):
        """执行一个Runnable命令，不关心返回值"""
        if self.shutdown_requested:
            raise RuntimeError("Executor has been shutdown")

        # 创建一个简单的包装函数，忽略返回值
        def wrapped_command():
            try:
                command(*args, **kwargs)
            except Exception as e:
                logging.warning(f"[{command}] raise error: {e}")
                raise e

        future = Future(wrapped_command)
        self.immediate_tasks.put(future)

        # 通知工作线程有新任务
        with self.condition:
            self.condition.notify()

        return future

    def _worker_loop(self):
        """工作线程的主循环"""
        while self.running:
            try:
                # 首先检查是否有立即执行的任务
                try:
                    immediate_task = self.immediate_tasks.get_nowait()
                    if immediate_task:
                        immediate_task.run()
                        continue
                except queue.Empty:
                    pass

                # 获取下一个定时任务
                scheduled_task = self._get_next_task()
                if scheduled_task is None:  # 接收到关闭信号
                    with self.lock:
                        self.condition.wait(0.000001)
                    continue

                # 检查任务是否被取消
                if scheduled_task.future and scheduled_task.future.cancelled():
                    continue

                # 执行任务
                if scheduled_task.future:
                    scheduled_task.future.status = TaskStatus.RUNNING

                try:
                    result = scheduled_task.task_func()
                    if scheduled_task.future:
                        with scheduled_task.future.lock:
                            scheduled_task.future._result = result
                            scheduled_task.future.status = TaskStatus.COMPLETED
                            scheduled_task.future.condition.notify_all()
                except Exception as e:
                    if scheduled_task.future:
                        with scheduled_task.future.lock:
                            scheduled_task.future._exception = e
                            scheduled_task.future.status = TaskStatus.COMPLETED
                            scheduled_task.future.condition.notify_all()

                # 如果是周期性任务，重新安排下一次执行
                if (
                    scheduled_task.period > 0
                    and scheduled_task.future
                    and not scheduled_task.future.cancelled()
                ):
                    if scheduled_task.is_fixed_rate:
                        # 固定速率：基于初始调度时间计算下一次执行时间
                        next_time = (
                            scheduled_task.scheduled_time + scheduled_task.period
                        )
                        # 如果已经落后，追赶进度
                        while next_time <= time.time():
                            next_time += scheduled_task.period
                    else:
                        # 固定延迟：基于任务完成时间计算下一次执行时间
                        next_time = time.time() + scheduled_task.period

                    new_task = ScheduledTask(
                        next_time,
                        scheduled_task.task_func,
                        scheduled_task.period,
                        scheduled_task.is_fixed_rate,
                        scheduled_task.future,
                    )

                    with self.lock:
                        heapq.heappush(self.scheduled_tasks, new_task)
                        self.condition.notify()

            except Exception as e:
                time.sleep(0.1)  # 避免错误循环

    def _get_next_task(self) -> Optional[ScheduledTask]:
        """获取下一个要执行的任务"""
        with self.lock:
            while self.running and not self.shutdown_requested:
                # 检查是否有立即执行的任务
                try:
                    if not self.immediate_tasks.empty():
                        # 短暂等待看是否有定时任务到期
                        if self.scheduled_tasks:
                            earliest_task = self.scheduled_tasks[0]
                            wait_time = earliest_task.scheduled_time - time.time()
                            if wait_time <= 0:
                                return heapq.heappop(self.scheduled_tasks)

                        # 没有立即到期的定时任务，短暂等待后返回None让主循环处理立即任务
                        self.condition.wait(0.000001)
                        return None
                except:
                    pass

                if not self.scheduled_tasks:
                    # 没有任务，等待新任务
                    self.condition.wait()
                    continue

                # 检查最早的任务是否到执行时间
                earliest_task = self.scheduled_tasks[0]
                wait_time = earliest_task.scheduled_time - time.time()

                if wait_time <= 0:
                    # 任务已到执行时间
                    return heapq.heappop(self.scheduled_tasks)
                else:
                    # 等待直到任务就绪或新任务到达
                    self.condition.wait(wait_time)

            return None  # 关闭信号

    def shutdown(self, wait: bool = True):
        """优雅关闭执行器"""
        with self.lock:
            self.shutdown_requested = True
            self.condition.notify_all()

        if wait:
            self.await_termination()

    def await_termination(self, timeout: Optional[float] = None):
        """等待所有任务完成"""
        start_time = time.time()
        for worker in self.workers:
            if timeout is not None:
                remaining = timeout - (time.time() - start_time)
                if remaining <= 0:
                    break
                worker.join(remaining)
            else:
                worker.join()

        self.running = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown(wait=True)


# 异常类
class CancelledError(Exception):
    pass


def start_thread(target=None, name=None, daemon=True, startup=True, *args, **kwargs):
    """
    启动一个线程
    :param target: 处理程序
    :param name: 线程名
    :param daemon: 是否为守护线程
    :param startup: 是否立即启动
    :param args: 参数
    :param kwargs: 参数
    """
    if target is None:
        raise Exception("target不能为None")
    t = threading.Thread(target=target, args=args, kwargs=kwargs)
    if name is not None:
        t.name = name
    if daemon is not None:
        t.daemon = daemon
    if startup:
        t.start()
    return t


def thread_name():
    return threading.current_thread().name


def check_coroutine(target):
    if not is_coroutine(target):
        raise ArgumentError(f"target 必须是 coroutine, target: {target}")


async def __nothing__():
    pass


def _interval_run(target, loop: AbstractEventLoop) -> asyncio.Future[object]:
    check_coroutine(target)
    return asyncio.run_coroutine_threadsafe(target, loop)


def _interval_run_delay(target, delay: float, loop: AbstractEventLoop):
    check_coroutine(target)
    try:
        return loop.call_at(loop.time() + delay, lambda: asyncio.create_task(target))
    finally:
        _interval_run(__nothing__(), loop)


class Looper(object):
    """
    创建Looper
    :param name: 线程名
    :param daemon: 是否为守护线程
    """

    GENERATOR = 0

    def __init__(self, name: str = None, daemon: bool = True):
        super().__init__()
        Looper.GENERATOR += 1
        self.id: int = Looper.GENERATOR
        self.event_loop: asyncio.AbstractEventLoop = asyncio.new_event_loop()
        name = f"looper-{self.id}" if name is None else name
        self.thread = start_thread(target=self.__run__, name=name, daemon=daemon)
        pass

    def __run__(self):
        asyncio.set_event_loop(self.event_loop)
        self.event_loop.run_forever()
        pass

    def shutdown(self):
        self.event_loop.call_soon_threadsafe(self.event_loop.stop)
        pass

    @property
    def is_current(self):
        return self == threading.current_thread()

    def run(self, target) -> asyncio.Future[object]:
        return _interval_run(target, self.event_loop)

    def run_wait_for(self, target) -> object:
        return self.run(target).result()

    def run_delay(self, target, delay: float):
        return _interval_run_delay(target, delay, self.event_loop)


__LOOPER_ID__ = 0


def __nextId__():
    global __LOOPER_ID__
    __LOOPER_ID__ += 1
    return __LOOPER_ID__


class LooperGroup(object):

    def __init__(
        self, size: int = 4, name_prefix=f"looper{__nextId__()}-", daemon=True
    ) -> None:
        self.loopers: list[Looper] = [
            Looper(name=f"{name_prefix}{i + 1}", daemon=daemon) for i in range(size)
        ]
        self.__next_index__: int = 2
        pass

    def next(self, index: int = None):
        if index is None:
            index = self.__next_index__
            self.__next_index__ += 1
        return self.loopers[int(index % len(self.loopers))]

    def next_event_loop(self, index: int = None):
        return self.next(index).event_loop

    def run(self, target, index: int = None) -> asyncio.Future[object]:
        return self.next(index=index).run(target)

    def run_wait_for(self, target, index: int = None) -> object:
        return self.run(target, index=index).result()

    def run_delay(self, target, delay: float, index: int = None):
        return self.next(index).run_delay(target, delay)

    ...


class __GlobalScheduledExecutor__(ScheduledThreadPoolExecutor):

    def __init__(self, core_pool_size: int = 1) -> None:
        super().__init__(core_pool_size=core_pool_size)
        pass

    def shutdown(self, wait: bool = True):
        raise NotImplementedError("不支持此功能")

    ...


executor = __GlobalScheduledExecutor__(core_pool_size=32)
main_looper = LooperGroup(name_prefix="MainLooper-", daemon=True, size=8)


def run(target, index: int = None) -> asyncio.Future[object]:
    return main_looper.run(target, index=index)


def run_wait_for(target, index: int = None) -> object:
    return main_looper.run_wait_for(target, index=index)


def run_delay(target, delay: float, index: int = None):
    return main_looper.run_delay(target, delay, index=index)
