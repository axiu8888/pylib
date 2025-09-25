import asyncio
import threading
import time

from src.pylib.thread_pool import executor
from src.pylib.core import dateutils
from src.pylib.logger import get_logger

log = get_logger()


def test_main():

    def simple_task(name, value=0):
        log.info(f"[{dateutils.fmtnow()}] Task {name} executed with value {value}")
        return f"Result from {name}: {value}"


    def error_task():
        raise ValueError("This is a test error")


    def long_running_task(name, duration=2):
        log.info(f"[{dateutils.fmtnow()}] Long task {name} started")
        time.sleep(duration)
        log.info(f"[{dateutils.fmtnow()}] Long task {name} completed")
        return f"Long result from {name}"


    # 测试 submit 方法
    future1 = executor.submit(simple_task, "Submit-1", 42)
    future2 = executor.submit(long_running_task, "Submit-Long")

    # 测试 execute 方法
    executor.execute(lambda: simple_task("Execute-100", 100))
    executor.execute(lambda: simple_task("Execute-200", 200))

    # 测试 schedule 方法
    future3 = executor.schedule(lambda: simple_task("Scheduled"), delay=1.0)

    # 测试周期性任务
    future4 = executor.schedule_at_fixed_rate(
        lambda: simple_task("Fixed-Rate"),
        initial_delay=2.0,
        period=1.0
    )

    # 获取 submit 的结果
    try:
        result1 = future1.result(timeout=5)
        log.info(f"Future1 result: {result1}")
    except Exception as e:
        log.info(f"Future1 error: {e}")

    # 测试取消
    future_cancel = executor.submit(simple_task, "Will-Cancel")
    time.sleep(0.1)
    cancelled = future_cancel.cancel()
    log.info(f"Task cancelled: {cancelled}")
    log.info(f"Task done: {future_cancel.done()}")
    log.info(f"Task cancelled status: {future_cancel.cancelled()}")

    # 运行一段时间
    time.sleep(20)

    # 取消周期性任务
    future4.cancel()
    log.info("Cancelled periodic task")

    # 再运行一段时间
    time.sleep(2)

    log.info("Executor shutdown completed")

    executor.submit(simple_task, "Will-Cancel 222")

    # 运行一段时间
    time.sleep(5)

    pass


def test1():

    def start_loop_in_thread():
        # 创建新的事件循环
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)# 设置为当前线程的事件循环

        async def task2():
            log.info(f"task2, Running in thread: {threading.current_thread().name}")
            await task()

        async def task():
            log.info(f"task, Running in thread: {threading.current_thread().name}")
            await asyncio.sleep(1)
            await task2()

        # 在新线程的事件循环中运行任务
        loop.run_until_complete(task2())
        # loop.create_task(task2())


        time.sleep(10)
        loop.close()

    # 主线程
    t = executor.start_thread(target=start_loop_in_thread)
    t.join()
    log.info("....")

    pass


def test2():

    async def task1():
        log.info("任务1执行")
        await asyncio.sleep(1)
        return "任务1完成"

    async def task2():
        log.info("任务2执行")
        await asyncio.sleep(1)
        return "任务2完成"

    async def main():
        # 正确：在同一个事件循环中运行多个任务
        log.info("before...")
        result1 = await task1()
        log.info("result1...")
        result2 = await task2()
        log.info("result2...")

        # 或者并发执行
        # results = await asyncio.gather(task1(), task2())

        log.info(f"{result1}, {result2}")
        return [result1, result2]

    # Python 3.7+ 推荐方式
    result = asyncio.run(main())
    log.info(f"最终结果: {result}")



def test3():

    async def task1():
        log.info(f"任务1执行: {dateutils.fmtnow()}")
        await asyncio.sleep(3)
        return f"任务1完成: {dateutils.fmtnow()}"
    task = executor.run(task1())
    result = task.result(timeout=4)
    log.info(f"result: {result}, time: {dateutils.fmtnow()}")
    time.sleep(2)
    ...


# 使用示例
if __name__ == "__main__":

    test_main()
    # test1()
    # test2()
    # test3()


    pass