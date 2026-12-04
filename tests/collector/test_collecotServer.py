import logging
import time
from typing import Optional

from pylib import logger
from pylib.hsrg import collector

log = logger.get_logger()


if __name__ == "__main__":
    print("\n")

    listener = collector.CollectorListener(log_level=logging.INFO)

    def on_data(device: collector.CollectorDevice, data: bytes, packet_type: collector.PacketType, packet: Optional[collector.Packet]):
        # fmt: off
        log.print(logging.INFO, f"on_data"
                                f", device: {device}"
                                f", packetType: {packet_type}"
                                f", packet[{packet.packageSn if packet else '--'}]: {vars(packet) if packet else ''}"
                                f"")
        # fmt: on
        pass

    def on_discard(device: collector.CollectorDevice, discard: collector.CombinePacket):
        log.print(logging.INFO, f"on_discard, device: {device}, discard: {vars(discard)}")
        pass

    listener.on_data = on_data
    listener.on_discard = on_discard

    collector.deviceManager.addListener(listener)
    server = collector.TcpCollectorServer(port=7004, log_level=logging.INFO)
    server.start()

    time.sleep(1)
    while server.active:
        time.sleep(1)

    pass
