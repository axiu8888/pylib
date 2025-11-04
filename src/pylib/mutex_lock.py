import atexit
import logging
import sys

import win32api
import win32event
import winerror
from winerror import ERROR_ALREADY_EXISTS


# windows单体应用


def lock(mutex_name: str, target, error_msg: str = "另一个实例已经在运行。"):
    # 创建互斥体
    mutex = win32event.CreateMutex(None, False, mutex_name)
    last_error = win32api.GetLastError()
    if last_error == ERROR_ALREADY_EXISTS:
        logging.warning(error_msg)
        win32api.CloseHandle(mutex)
        sys.exit(1)
    else:
        try:
            target()
        finally:
            # 释放互斥体
            win32api.CloseHandle(mutex)


class MutexSingleInstance:
    def __init__(self, mutex_name=None):
        if mutex_name is None:
            # 使用程序名作为默认互斥锁名称
            mutex_name = f"Global\\{sys.argv[0].replace('/', '_').replace('\\\\', '_')}"

        self.mutex_name = mutex_name
        self.mutex = None
        self.is_running = False
        pass

    def check(self):
        """检查是否已有实例运行"""
        try:
            self.mutex = win32event.CreateMutex(None, False, self.mutex_name)
            last_error = win32api.GetLastError()

            if last_error == winerror.ERROR_ALREADY_EXISTS:
                return False

            # 注册退出时清理
            atexit.register(self.cleanup)
            self.is_running = True
            return True
        except Exception as e:
            logging.warning(f"创建互斥锁失败: {e}")
            return True  # 出错时允许运行

    def cleanup(self):
        """清理互斥锁"""
        if self.mutex:
            try:
                win32api.CloseHandle(self.mutex)
            except:
                pass
