import time

from src.pylib import logger, looper, dateutils

log = logger.get_logger()


executor = looper.executor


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


def test_TimeUnit():
    log.info(f"TimeUnit.SECONDS.to_second(60) -->: {looper.TimeUnit.MILLISECONDS.to_second(1)}")
    log.info(f"TimeUnit.SECONDS.to_second(60) -->: {looper.TimeUnit.SECONDS.to_second(1)}")
    log.info(f"TimeUnit.MINUTE.to_second(60) -->: {looper.TimeUnit.MINUTES.to_second(1)}")
    log.info(f"TimeUnit.HOURS.to_second(60) -->: {looper.TimeUnit.HOURS.to_second(1)}")
    log.info(f"TimeUnit.DAYS.to_second(60) -->: {looper.TimeUnit.DAYS.to_second(1)}")
    log.info(f"TimeUnit.WEEKS.to_second(60) -->: {looper.TimeUnit.WEEKS.to_second(1)}")
    ...

def test_run():

    async def say(msg: str):
        log.info(f"from --> {msg}")
        return f'say: {msg}'

    result = looper.run(say("1你好")).result()
    log.info(f"result: {result}")


    result = looper.run_wait_for(say("2你好"))
    log.info(f"result: {result}")

    # time.sleep(1000)
    pass

def test_loop_call_at():
    import asyncio
    import time

    async def test():
        log.info(f"Test called at {time.time()}")
        return "Hello"

    async def main():

        # 在 5 秒后调用
        log.info("before run ...")
        future = looper.run_delay(test(), 5)
        log.info("after run ...")

        # 等待任务执行
        await asyncio.sleep(10)

        log.info(f"future: {future}")

    asyncio.run(main())


# 使用示例
if __name__ == "__main__":

    # test_main()
    # test_TimeUnit()
    # test_run()
    test_loop_call_at()


    pass
