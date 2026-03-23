import time
from threading import Lock

class TTLCache:
    def __init__(self, ttl=60):
        self._cache = {}
        self._ttl = ttl
        self._lock = Lock()

    def set(self, key, value):
        with self._lock:
            self._cache[key] = (value, time.time())

    def get(self, key):
        with self._lock:
            item = self._cache.get(key)
            if item is None:
                return None
            value, timestamp = item
            if time.time() - timestamp > self._ttl:
                del self._cache[key]
                return None
            return value

    def exists(self, key):
        with self._lock:
            return key in self._cache

    def keys(self):
        with self._lock:
            return list(self._cache.keys())

    def values(self):
        with self._lock:
            return list(self._cache.values())

    def delete(self, key):
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
        return False

    def clear(self):
        with self._lock:
            self._cache.clear()

# # 使用
# cache = TTLCache(ttl=5)
# cache.set('a', 100)
# print(cache.get('a'))  # 100
# time.sleep(6)
# print(cache.get('a'))  # None
