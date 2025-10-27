import time

from pylib import network, dateutils

if __name__ == "__main__":
    print("\n")

    # asyncio.run(main())

    client = network.TcpClient(address=('127.0.0.1', 80), auto_connect=True, reconnect_interval=10)

    client.connect()

    while True:
        if client.is_connected():
            client.send(f'date: {dateutils.fmtnow()}')
        time.sleep(5)

    time.sleep(1024 << 10)

    pass
