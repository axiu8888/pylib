import time

from bleak import BLEDevice, AdvertisementData, BleakGATTCharacteristic

from src.pylib import BleScanner, get_logger, binary
from src.pylib.hsrg import CollectorClient, CollectorClientListener, PacketType, CombinePacket

log = get_logger()


class Listener(CollectorClientListener):

    def on_connected(self, client: CollectorClient):
        log.info(f"{client.address_or_ble_device}, 客户端连接成功...")
        pass

    def on_characteristic_changed(self, client: CollectorClient, characteristic: BleakGATTCharacteristic, value: bytearray):
        # log.info(f"{client.address_or_ble_device}, 接收数据, value[{len(value)}]: {binary.bytes_to_hex(value)}]")
        pass

    def on_disconnected(self, client: CollectorClient, auto: bool = False):
        log.info(f"{client.address_or_ble_device}, 客户端断开, auto: {auto}...")
        pass

    def on_data(self, client: CollectorClient, data: list[int] | bytearray, device_id: str, type: PacketType):
        log.info(f"{client.address_or_ble_device}, on_data, data[{len(data)}], deviceId: {device_id}, type: {type}")
        pass

    def on_discard(self, client: CollectorClient, device_id: str, discard: CombinePacket):
        status = ["NULL" if p is None else p[13] for p in [discard.pkg0, discard.pkg1, discard.pkg2, discard.pkg3]]
        log.info(f"{client.address_or_ble_device}, on_discard, device_id: {device_id}, discard[{discard.sn}]: {status}")
        pass


collector_client = CollectorClient(address_or_ble_device=None,
                                   timeout=10,
                                   listener=Listener())


if __name__ == '__main__':
    print("\n")

    filters = ['HSRG_11000923', 'HSRG_11002556']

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


    bt_scanner = BleScanner(on_scan=on_scan,
                            on_error=on_error,
                            on_cancel=on_cancel,
                            name_filers=['HSRG_11'],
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
