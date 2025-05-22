import asyncio
import threading
import time

from bleak import BleakScanner, BLEDevice, AdvertisementData

from src.pylib import get_logger, JsonEncoder

log = get_logger()


def start_scan():
    log.info("Scanning for BLE devices...")

    types = [
        # 'HSRG_11',
        # 'PC-68B',
        'UMindSleep-',
        # 'BT-',
        # 'NB-',
    ]

    scan_buf = {}

    async def run():
        """
        扫描蓝牙设备
        """
        devices: dict[str:(BLEDevice, AdvertisementData)] = await BleakScanner.discover(timeout=1.0, return_adv=True)
        for mac in devices:
            value = devices[mac]
            device: BLEDevice = value[0]
            adv: AdvertisementData = value[1]
            if not device.name:
                continue
            ignore = True
            for type in types:
                if type in device.name:
                    ignore = False
                    break
            if ignore:
                continue
            scan_buf[device.address] = device.name
            log.info(f"found device: [{device.address}, {device.name}, {device.address.replace(':', '').lower()}], {adv}")
            log.info(f"scan ==> [{len(scan_buf.keys())}] -->: {JsonEncoder.dumps2(scan_buf)}")

    while True:
        asyncio.get_event_loop().run_until_complete(run())
        time.sleep(0.5)


if __name__ == '__main__':
    print("\n")

    # if is_bt_enabled():
    #     threading.Thread(target=start_scan, name='ble-scanner').start()  # 开始蓝牙扫描
    # else:
    #     log.warn("系统蓝牙未开启...")

    threading.Thread(target=start_scan, name='ble-scanner').start()  # 开始蓝牙扫描

    ...
