from __future__ import annotations

import functools
import logging
import time
from threading import Lock

from black.lines import Callable

from . import looper

expired_executor = looper.ScheduledThreadPoolExecutor(core_pool_size=1)


def locking(func):
    @functools.wraps(func)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return func(self, *args, **kwargs)

    return wrapper


class TTLCache:
    def __init__(self, ttl=60, on_removed: Callable[[object, object, float], None] = None):
        self._cache = {}
        self._ttl = ttl
        self._lock = Lock()
        self.on_removed = on_removed
        self.expired_future: looper.ScheduledFuture = None

    def locked(self, func):
        return func()

    def unsafe_cache(self):
        return self._cache

    def unsafe_get(self, key):
        item = self._cache.get(key)
        if item is None:
            return None
        value, timestamp = item
        if time.time() - timestamp > self._ttl:
            del self._cache[key]
            if self.on_removed:
                try:
                    self.on_removed(key, value, timestamp)
                except Exception as e:
                    logging.exception(e)
            return None
        return value

    @locking
    def set(self, key, value):
        self._cache[key] = (value, time.time())

    @locking
    def get(self, key):
        return self.unsafe_get(key)

    @locking
    def size(self):
        return len(self._cache)

    @locking
    def exists(self, key):
        return key in self._cache

    @locking
    def keys(self):
        return list(self._cache.keys())

    @locking
    def values(self):
        return list(self._cache.values())

    @locking
    def delete(self, key):
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    @locking
    def clear(self):
        self._cache.clear()

    def start_expired(self, period: int = 1, unit=looper.TimeUnit.SECONDS):
        if self.expired_future is None:
            self.expired_future = start_expired(self, period=period, unit=unit)

    def stop_expired(self):
        if self.expired_future is not None:
            self.expired_future.cancel(True)
            self.expired_future = None


def start_expired(cache: TTLCache, period: int = 5, unit=looper.TimeUnit.SECONDS) -> looper.ScheduledFuture:
    def run():
        _cache = cache.unsafe_cache()
        logging.info(f"check expired: {len(_cache)}")
        if len(_cache) > 0:
            for key in _cache.keys():
                cache.unsafe_get(key)

    return expired_executor.schedule_at_fixed_rate(command=lambda: cache.locked(run), initial_delay=0, period=period, unit=unit)


# # 使用
# cache = TTLCache(ttl=5)
# cache.set('a', 100)
# print(cache.get('a'))  # 100
# time.sleep(6)
# print(cache.get('a'))  # None
