import asyncio
import threading
import time

from bleak import BleakScanner, BLEDevice, AdvertisementData

from src.pylib import get_logger, utils, bt_scan, BleScanner

log = get_logger()


def start_scan():
    log.info("Scanning for BLE devices...")

    types = [
        'HSRG_11',
        # 'PC-68B',
        # 'UMindSleep-',
        # 'BT-',
        # 'NB-',
    ]

    scan_buf = {}

    async def run():
        """
        扫描蓝牙设备
        """
        try:
            devices: list[(BLEDevice, AdvertisementData)] = await bt_scan(timeout=2.0)
            for value in devices:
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
                log.info(
                    f"found device: [{device.address}, {device.name}, {device.address.replace(':', '').lower()}], {adv}")
                # log.info(f"scan ==> [{len(scan_buf.keys())}] -->: {JsonEncoder.dumps2(scan_buf)}")
        except Exception as e:
            log.error(e)
            await asyncio.sleep(10)
            ...

    while True:
        utils.run_until_complete(run())
        time.sleep(0.5)


if __name__ == '__main__':
    print("\n")

    # if is_bt_enabled():
    #     threading.Thread(target=start_scan, name='ble-scanner').start()  # 开始蓝牙扫描
    # else:
    #     log.warn("系统蓝牙未开启...")

    # threading.Thread(target=start_scan, name='ble-scanner').start()  # 开始蓝牙扫描

    def on_scan(devices: list[(BLEDevice, AdvertisementData)]):
        log.info(f"on_scan, {[d[0] for d in devices]}")
        ...

    def on_error(e: Exception):
        log.exception(e)
        # log.error(f'on_error: {e}')
        ...

    def on_cancel(auto: bool):
        log.info(f"on_cancel: {auto}")
        ...

    scanner = BleScanner(on_scan=on_scan,
                         on_error=on_error,
                         on_cancel=on_cancel,
                         name_filers=['HSRG_'],
                         scan_duration=60
                         )
    scanner.start()

    time.sleep(10000)


    ...
