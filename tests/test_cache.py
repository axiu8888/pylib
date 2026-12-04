import time

from src.pylib import logger, cache, dateutils

log = logger.get_logger()


def test():

    def on_removed(key, value, timestamp):
        log.info(f"on_removed, key: {key}, value: {value}, {dateutils.fmt(timestamp)}")

    ttlCache = cache.TTLCache(ttl=5, on_removed=on_removed)
    ttlCache.set("a", 100)
    print(ttlCache.get("a"))
    time.sleep(6)
    print(ttlCache.get("a"))

    ttlCache.set("a", 200)
    ttlCache.start_expired(period=1)

    time.sleep(30)
    log.info("结束了...")
    pass


if __name__ == "__main__":
    print("\n")

    test()

    pass
