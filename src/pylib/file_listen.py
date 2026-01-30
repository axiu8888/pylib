"""

文件监听

"""

import logging
import signal
import sys
import time

from watchdog.events import FileSystemEventHandler, FileSystemEvent
from watchdog.observers import Observer

from . import logger, utils, looper, IO

log = logger.get_logger()


# class Type(Enum):
#      create = 'create',
#      modified = 'modified',
#      delete = 'deleted',
#      moved = 'moved',


class EventHandler(FileSystemEventHandler):

    def __init__(self, base_dir: str = None):
        self._base_dir = base_dir

    def process(self, type: str, base_dir: str, path: str):
        pass

    def on_any_event(self, event: FileSystemEvent) -> None:
        type = event.event_type
        path = event.src_path
        try:
            if log.isEnabledFor(logging.DEBUG):
                log.debug(f"FileEvent [ {type} ], path: {path}")
            self.process(type, self._base_dir, path)
        except Exception as e:
            log.warning(f"{utils.itr_symbol()}FileEvent [ {type} ], path: {path}")
            log.exception(e)
            log.warning(f"FileEvent [ {type} ], path: {path}{utils.itr_symbol()}")
        ...


def start(
    dirs: str | list[str],
    handler: EventHandler,
    interval: int = 5,
    multiLevel: bool = True,
):
    alive = [True]
    observer = Observer()

    listen_dirs = dirs if isinstance(dirs, list) else [dirs]

    # 监听 Ctrl + C
    def signal_handler(signal, frame):
        log.info("Caught Ctrl+C / SIGINT signal")
        alive[0] = False
        observer.stop()
        # 退出程序的代码
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    class EventHandlerProxy(EventHandler):

        def __init__(self, base_dir: str, target: EventHandler):
            super().__init__(base_dir)
            self._target = target

        def process(self, type: str, base_dir: str, path: str):
            self._target.process(type, self._base_dir, path)
            pass

    # 监听文件
    for sub_dir in listen_dirs:
        IO.mkdirs(sub_dir)
        observer.schedule(
            EventHandlerProxy(sub_dir, handler), sub_dir, recursive=multiLevel
        )
    observer.start()

    def list_files_job():
        for base_dir in listen_dirs:
            files = IO.list_files(base_dir, only_file=True, multi_level=multiLevel)
            for file in files:
                handler.process("job", base_dir, IO.filepath(file))

    looper.executor.schedule_at_fixed_rate(
        command=list_files_job,
        initial_delay=0,
        period=interval,
        unit=looper.TimeUnit.MINUTES,
    )

    try:
        while alive[0]:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
    pass
