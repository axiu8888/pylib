import logging
import time

from src.pylib import net, logger, cache

log = logger.get_logger()


class DarmaDevice(net.TcpClient):

    def __init__(self, mattressId: str, address: tuple[str, int], **kwargs):
        super().__init__(address=address, auto_connect=True, reconnect_interval=30, **kwargs)
        self.mattressId: str = mattressId
        pass


client_cache = cache.TTLCache(ttl=10, on_removed=lambda key, value: log.info(f"[tcp client] on_removed, key: {key}, value: {value}"))
client_cache.start_expired()


tsl = net.TcpServerListener(log_level=logging.INFO)


def on_active(client, address):
    log.info(f"[TcpServer] on_connect, address: {address}")
    client_cache.set(address, client)


def on_inactive(client, address):
    log.info(f"[TcpServer] on_disconnect, address: {address}")


def on_message(client, address, data):
    log.info(f"[TcpServer] on_message, address: {address}, data: {data}")


tsl.on_active = on_active
tsl.on_message = on_message
tsl.on_inactive = on_inactive
tcp_server = net.TcpServer(port=7018, listener=tsl)


def test():
    tcp_server.start()
    while True:
        time.sleep(60)
    pass


if __name__ == "__main__":
    print("\n")

    test()

    pass
