import time

from bleak import BleakScanner, BleakGATTCharacteristic
from paho.mqtt import client as paho_mqtt_client

from src.pylib import get_logger, binary, looper, MQTTClient
from src.pylib.hsrg import parser, PacketType, CollectorClient

log = get_logger()

# mqtt_client = MQTTClient(host="192.168.1.198", port=1883)
mqtt_client = MQTTClient(host="127.0.0.1", port=1883)


def test_collector():

    async def main():
        mac = "FF:EE:B2:20:CE:83"
        # mac = 'C6:B2:73:22:18:15'
        # mac = 'F0:C2:9B:9E:71:03'
        # mac = 'HSRG_11002556'
        device = await BleakScanner.find_device_by_address(
            mac, cb=dict(use_bdaddr=None), timeout=30.0
        )
        log.info(f"扫描到设备，device --> {device}")

        def on_connect(client):
            log.info(f"蓝牙设备【{client.address}】已连接...")
            ...

        def on_disconnect(client, auto):
            log.info(f"蓝牙设备【{client.address}】断开连接..., auto: {auto}")
            ...

        def on_data_callback(
            client: CollectorClient,
            ch: BleakGATTCharacteristic,
            data: list[int] | bytearray,
            device_id: str,
            type: PacketType,
        ):
            log.info(
                f"on_data_callback, ch: {ch}, deviceId: {device_id}, data: {binary.bytes_to_hex(data)}"
            )
            mqtt_client.send(device_id=device_id, data=data)
            ...

        client = CollectorClient(
            device=device,
            timeout=3.0,
            auto_reconnect=True,
            on_connected_callback=on_connect,
            on_disconnected_callback=on_disconnect,
            on_data_callback=on_data_callback,
        )

        def feedback(msg: paho_mqtt_client.MQTTMessage):
            type = parser.get_packet_type(msg.payload)
            if type != PacketType.feedback_realtime:
                client.send(msg.payload)
                log.info(f"feedback [{type}] ->: {binary.bytes_to_hex(msg.payload)}")
            ...

        mqtt_client.on_feedback_handle = feedback  # MQTT反馈

        looper.main_looper.run(client.connect())  # 自动连接

    looper.main_looper.run(main())
    ...


if __name__ == "__main__":
    print("\n")

    test_collector()
    # sleep(10000000)

    time.sleep(1024 << 10)

    ...
