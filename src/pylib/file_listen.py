"""

文件监听

"""

import os
import signal
import sys
import time

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from . import get_logger, utils, looper, TimeUnit

log = get_logger()


class FileEventHandler(FileSystemEventHandler):

    def process(self, path: str):
        pass

    def on_created(self, event):
        try:
            path = event.src_path.replace("\\", "/")
            log.debug(f"File created: {path}, size: {os.path.getsize(path)}")
            self.process(path)
        except Exception as e:
            log.exception(f"on_created error --->\n", e)
        ...

    def on_modified(self, event):
        try:
            path = event.src_path.replace("\\", "/")
            log.debug(f"File modified: {path}, size: {os.path.getsize(path)}")
        except Exception as e:
            log.exception(f"on_modified error --->\n", e)
        ...

    def on_deleted(self, event):
        log.debug(f"File deleted: {event.src_path}")
        ...

    def on_moved(self, event):
        log.debug(f"File moved: {event.src_path}")
        ...



def start(listenDir: str, handler: FileEventHandler, interval: int = 5, multiLevel: bool = True):
    alive = [True]
    observer = Observer()

    # 监听 Ctrl + C
    def signal_handler(signal, frame):
        log.info('Caught Ctrl+C / SIGINT signal')
        alive[0] = False
        observer.stop()
        # 退出程序的代码
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # 监听文件
    utils.createIfNotExist(listenDir, dir=True)
    observer.schedule(handler, listenDir, recursive=multiLevel)
    observer.start()

    def job_list_file():
        files = utils.list_files(listenDir, only_file=True, multi_level=multiLevel)
        for file in files:
            path = file.replace("\\", "/").replace("//", "/")
            handler.process(path)
    looper.executor.schedule_at_fixed_rate(command=job_list_file,
                                           initial_delay=0,
                                           period=interval,
                                           unit=TimeUnit.MINUTE)

    try:
        while alive[0]:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
    pass