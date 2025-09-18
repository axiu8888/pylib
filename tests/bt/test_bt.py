import asyncio
import time
from time import sleep

from bleak import BleakScanner, BleakGATTCharacteristic
from paho.mqtt import client as paho_mqtt_client

from src.pylib import ble, utils
from src.pylib import get_logger, binary
from src.pylib.hsrg import parser, CollectorMqtt, PacketType, CollectorClient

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
        mac = 'C6:B2:73:22:18:15'
        # mac = 'F0:C2:9B:9E:71:03'
        # mac = 'HSRG_11002556'
        device = await BleakScanner.find_device_by_address(mac, cb=dict(use_bdaddr=None), timeout=30.0)
        log.info(f"扫描到设备，device --> {device}")

        def on_connect(client):
            log.info(f"蓝牙设备【{client.address}】已连接...")
            ...

        def on_disconnect(client, auto):
            log.info(f"蓝牙设备【{client.address}】断开连接..., auto: {auto}")
            ...

        def on_data_callback(client: CollectorClient, ch: BleakGATTCharacteristic, data: list[int] | bytearray, device_id: str, type: PacketType):
            log.info(f"on_data_callback, ch: {ch}, deviceId: {device_id}, data: {binary.bytes_to_hex(data)}")
            mqtt_client.send(device_id=device_id, data=data)
            ...

        client = CollectorClient(device=device,
                                 timeout=3.0,
                                 auto_connect=True,
                                 on_connected_callback=on_connect,
                                 on_disconnected_callback=on_disconnect,
                                 on_data_callback=on_data_callback)

        def feedback(msg: paho_mqtt_client.MQTTMessage):
            type = parser.get_packet_type(msg.payload)
            if type != PacketType.feedback_realtime:
                client.write_no_response(data=bytearray(msg.payload))
                log.info(f"feedback [{type}] ->: {binary.bytes_to_hex(msg.payload)}")
            ...

        mqtt_client.on_feedback_handle = feedback # MQTT反馈

        await client.connect() #自动连接

    asyncio.set_event_loop(asyncio.new_event_loop())
    # utils.asyncio_run(run())
    asyncio.run(run())
    ...


# 测试函数（文件名需以 test_ 开头，如 test_math.py）
def test_main():
    print("\n")

    # test_scan()
    test_collector()

    sleep(10000000)

    assert 1 == 1  # 直接使用 assert


def test_get_connected_bluetooth_devices_windows():
    import subprocess

    def get_connected_bluetooth_devices_windows():
        try:
            # 使用 PowerShell 获取已连接的蓝牙设备
            result = subprocess.run([
                "powershell",
                "-Command",
                "Get-PnpDevice -Class Bluetooth | Where-Object {$_.Status -eq 'OK'} | Select-Object FriendlyName"
            ], capture_output=True, text=True, check=True)

            devices = []
            for line in result.stdout.split('\n'):
                if line.strip() and not line.startswith('FriendlyName'):
                    devices.append(line.strip())
            return devices
        except subprocess.CalledProcessError:
            return []

    # 使用示例
    devices = get_connected_bluetooth_devices_windows()
    print("已连接的蓝牙设备:", devices)

def test_get_connected_bluetooth_devices_win32():
    import win32com.client
    import pythoncom

    def get_connected_bluetooth_devices_win32():
        """使用Windows API获取已连接的蓝牙设备"""
        try:
            # 初始化COM
            pythoncom.CoInitialize()

            # 创建WMI对象
            wmi = win32com.client.GetObject("winmgmts:")

            # 查询已连接的蓝牙设备
            devices = wmi.ExecQuery(
                "SELECT * FROM Win32_PnPEntity WHERE " +
                "PNPClass = 'Bluetooth' AND Status = 'OK'"
            )

            connected_devices = []
            for device in devices:
                connected_devices.append(device.Name)

            return connected_devices
        except Exception as e:
            print(f"Error: {e}")
            return []
        finally:
            # 清理COM
            pythoncom.CoUninitialize()

    # 使用示例
    devices = get_connected_bluetooth_devices_win32()
    print("已连接的蓝牙设备:", devices)


if __name__ == "__main__":
    print("\n")

    test_main()
    # test_get_connected_bluetooth_devices_windows()
    # test_get_connected_bluetooth_devices_win32()

    ...

