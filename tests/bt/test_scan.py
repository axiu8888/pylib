import time

from bleak import BLEDevice, AdvertisementData

from src.pylib import get_logger, BleScanner

log = get_logger()


if __name__ == '__main__':
    print("\n")

    running = True

    def on_scan(devices: list[(BLEDevice, AdvertisementData)]):
        # log.info(f"on_scan, {[d[0] for d in devices]}")
        for device in devices:
            log.info(f"{device}")
        ...

    def on_error(e: Exception):
        log.exception(e)
        # log.error(f'on_error: {e}')
        ...

    def on_cancel(auto: bool):
        log.info(f"on_cancel: {auto}")
        global running
        running = False
        ...

    scanner = BleScanner(on_scan=on_scan,
                         on_error=on_error,
                         on_cancel=on_cancel,
                         # name_filers=['HSRG_'],
                         name_filers=['YM'],
                         scan_duration=20
                         )

    scanner.start()

    while running: time.sleep(0.5)

    ...
