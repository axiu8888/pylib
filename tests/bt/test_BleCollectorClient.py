import time

from bleak import BLEDevice, AdvertisementData, BleakGATTCharacteristic

from pylib import ble, JsonEncoder
from src.pylib import logger, binary, dateutils
from src.pylib.hsrg import collector, collector_client as cc

log = logger.get_logger()


class Listener(cc.Listener):

    def on_connected(self, client: cc.Client):
        log.info(f"{client.address_or_ble_device}, 客户端连接成功...")
        pass

    def on_notify_enable(self, client: cc.Client):
        device_id = client.device_name.replace("HSRG_", "")
        cmd = collector.cmdGenerator.sync_time(device_id)
        log.info(
            f"[{device_id}] 采集器发送时间校准, cmd[{len(cmd)}]: {binary.bytes_to_hex(cmd)}, syncTime: {dateutils.fmt(binary.bytes_to_number(cmd[9:13]))}"
        )
        client.send(cmd)
        pass

    def on_characteristic_changed(
        self,
        client: cc.Client,
        characteristic: BleakGATTCharacteristic,
        value: bytearray,
    ):
        # log.info(f"{client.address_or_ble_device}, 接收数据, value[{len(value)}]: {binary.bytes_to_hex(value)}]")
        pass

    def on_disconnected(self, client: cc.Client, auto: bool = False):
        log.info(f"{client.address_or_ble_device}, 客户端断开, auto: {auto}...")
        pass

    def on_data(
        self,
        client: cc.Client,
        data: list[int] | bytearray,
        device_id: str,
        type: collector.PacketType,
    ):
        if type.is_realtime:
            sn = collector.parser.get_sn(data)
            timestamp = collector.parser.get_time(data)
            hp = collector.parser.parse_packet(data)
            log.info(
                f"{client.address_or_ble_device}, on_data, data[{len(data)}], deviceId: {device_id}, type: {type}, sn: {sn}, time: {dateutils.fmt(timestamp)}, hp: {vars(hp)}"
            )
            # print(f"{client.address_or_ble_device}, deviceId: {device_id}, type: {type}, sn -->: {sn}, time: {dateutils.fmt(timestamp)}")
        else:
            log.info(
                f"{client.address_or_ble_device}, on_data, data[{len(data)}], deviceId: {device_id}, type: {type}"
            )
        pass

    def on_discard(
        self, client: cc.Client, device_id: str, discard: collector.CombinePacket
    ):
        status = discard.lost_status()
        log.info(
            f"{client.address_or_ble_device}, on_discard, device_id: {device_id}, discard[{discard.sn}]: {status}"
        )
        pass


collector_client = cc.Client(
    address_or_ble_device=None, timeout=10, listener=Listener()
)


if __name__ == "__main__":
    print("\n")

    filters = ["HSRG_11000923", "HSRG_11002670", "HSRG_11102551"]

    def on_scan(devices: list[(BLEDevice, AdvertisementData)]):
        global collector_client, filters
        for value in devices:
            log.info(f"{value}")

            device: BLEDevice = value[0]
            if device.name in filters:
                log.info(f"连接设备 --------------------->: {device}")
                collector_client.connect(device=device)  # 连接
                break
        ...

    def on_error(err):
        log.error(f"bt scan error: {err}")
        ...

    def on_cancel(auto):
        log.info(f"bt scan cancel: {auto}")
        ...

    bt_scanner = ble.BleScanner(
        on_scan=on_scan,
        on_error=on_error,
        on_cancel=on_cancel,
        name_filers=["HSRG_11"],
        timeout=1.0,
        scan_duration=1200,
    )

    bt_scanner.start()

    while True:
        if bt_scanner.is_scanning:
            time.sleep(1)
        else:
            break
    pass
