import logging
import time

from pylib import network, dateutils

if __name__ == "__main__":
    print("\n")

    # asyncio.run(main())

    tl = network.TcpClientListener(log_level=logging.INFO)

    client = network.TcpClient(address=('127.0.0.1', 80),
                               auto_connect=True,
                               reconnect_interval=10,
                               listener=tl)

    client.connect()

    while True:
        if client.is_connected():
            client.send(f'date: {dateutils.fmtnow()}')
        time.sleep(1)

    time.sleep(1024 << 10)

    pass
