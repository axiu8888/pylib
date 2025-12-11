import time

from bleak import BLEDevice, AdvertisementData, BleakGATTCharacteristic

from src.pylib import BleScanner, get_logger, BleClient, BleClientListener, binary, OpUuid

log = logger.get_logger()

UUID_COLLECTOR = OpUuid(
    service="6e400001-b5a3-f393-e0a9-e50e24dcca9e",
    read="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
    write="6e400002-b5a3-f393-e0a9-e50e24dcca9e",
    notify="6e400003-b5a3-f393-e0a9-e50e24dcca9e",
)
""" 采集器UUID """
collector_client: BleClient = None


class Listener(BleClientListener):

    def on_connected(self, client: BleClient):
        log.info(f"{client.address_or_ble_device}, 客户端连接成功...")
        ...

    def on_characteristic_changed(self, client: BleClient, characteristic: BleakGATTCharacteristic, value: bytearray):
        log.info(f"{client.address_or_ble_device}, 接收数据, value[{len(value)}]: {binary.bytes_to_hex(value)}]")
        ...

    def on_disconnected(self, client: BleClient, auto: bool = False):
        log.info(f"{client.address_or_ble_device}, 客户端断开, auto: {auto}...")

        # global collector_client
        # collector_client = None
        ...



if __name__ == '__main__':
    print("\n")

    filters = ['HSRG_11000923', 'HSRG_11002556']


    def on_scan(devices: list[(BLEDevice, AdvertisementData)]):
        global collector_client, filters
        for value in devices:
            log.info(f"{value}")

            device: BLEDevice = value[0]
            if device.name in filters:
                if collector_client is None:
                    collector_client = BleClient(address_or_ble_device=device,
                                                 uuid=UUID_COLLECTOR,
                                                 timeout=10,
                                                 listener=Listener(),
                                                 )

                log.info(f"连接设备 --------------------->: {device}")
                collector_client.connect(device=device)#连接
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

