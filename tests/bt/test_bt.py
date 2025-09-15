import asyncio
import time
from time import sleep

from bleak import BleakScanner, BleakGATTCharacteristic
from paho.mqtt import client as paho_mqtt_client

from src.pylib import get_logger, utils, dateutils, binary, Mqtt
from src.pylib import ble, BleClient, UUID_COLLECTOR
from src.pylib.hsrg import parser, CollectorMqtt, PacketType

log = get_logger()

mqtt_client = CollectorMqtt(host='192.168.1.198', port=2883)


# 被测函数
def test_scan():
    log.info(f"蓝牙是否开启 ->: {ble.is_bt_enabled()}")
    # delay 1s
    time.sleep(1)
    ...

def test_collector():

    async def run():
        # mac = 'C6:B2:73:22:18:15'
        mac = 'F0:C2:9B:9E:71:03'
        # mac = 'HSRG_11002556'
        device = await BleakScanner.find_device_by_address(mac, cb=dict(use_bdaddr=None), timeout=30.0)
        log.info(f"device --> {device}")

        client = BleClient(uuid=UUID_COLLECTOR, address_or_ble_device=device, timeout=3.0)

        def on_connected():
            log.info(f"{client.address}, on_connected...")

        client.on_connected = on_connected

        def feedback(msg: paho_mqtt_client.MQTTMessage):
            type = parser.get_packet_type(msg.payload)
            if type != PacketType.feedback_realtime:
                # client.write_no_response(data=bytearray(msg.payload))
                log.info(f"feedback [{type}] ->: {binary.bytes_to_hex(msg.payload)}")
            ...

        mqtt_client.on_feedback_handle = feedback # MQTT反馈

        def on_characteristic_changed(characteristic: BleakGATTCharacteristic, value: bytearray):
            try:
                # log.info(f"{client.address}, on_characteristic_changed, {characteristic.uuid}, value[{len(value)}]: {binary.bytes_to_hex(value)}")
                # print(f"{dateutils.fmtnow()}, value[{len(value)}] --> {binary.bytes_to_hex(value)}")
                mqtt_client.send(parser.get_device_id(value), value)
            except Exception as e:
                log.exception(e)

        client.on_characteristic_changed = on_characteristic_changed

        def on_disconnected(auto: bool):
            log.info(f"{client.address}, on_disconnected, auto: {auto} ...")

        client.on_disconnected = on_disconnected

        async def connect():
            while True:
                try:
                    if await client.connect():
                        break
                except Exception as e:
                    log.exception(e)

        await connect()
        for ch in client.get_characteristics():
            log.info(f"{ch}")

        while True:
            if not client.is_connected:
                await connect()
            await asyncio.sleep(0.050)  # 休眠50毫秒


    asyncio.run(run())
    ...


# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    # test_scan()
    test_collector()

    sleep(10000000)

    assert 1 == 1  # 直接使用 assert


if __name__ == "__main__":
    print("\n")

    test_main()

    ...

