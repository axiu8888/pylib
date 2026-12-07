import logging
import os
import sys
import time

from pylib.hsrg import collector
from src.pylib import logger, mqtt, utils, binary

log = logger.get_logger(filename=f"{os.getcwd()}/tmp/trace.log")
# log.setLevel(logging.DEBUG)


def test():
    # 使用示例
    # 创建客户端
    mqtt_client = mqtt.MQTTClient(
        client_id=f"pymqtt_{utils.uuid()[0:10]}",
        # host="192.168.1.198",  # 公共 MQTT 服务器
        host="192.168.43.1",  # 公共 MQTT 服务器
        # host="pr.sensecho.com",  # 公共 MQTT 服务器
        # host="tslqsyqdw.sensecho.com",  # 公共 MQTT 服务器
        port=2883,
        username="hsrg",
        password="hsrg8888",
        auto_connect=True,
        reconnect_interval=10,
    )

    mqtt_listener = mqtt.MQTTListener(log_level=logging.INFO)
    mqtt_listener.on_connect = lambda client, userdata, flags, *args, **kwargs: ...  # client.subscribe("/iot/mattress/spo2/publish/+")
    mqtt_listener.on_publish = lambda client, userdata, mid, *args, **kwargs: ...

    def mqtt_message(client, userdata, msg, *args, **kwargs):
        payload = msg.payload.decode("utf-8")
        # mj = JsonEncoder.loads(payload)
        log.info(f"主题: {msg.topic}, 消息: {payload}")

    mqtt_listener.on_message = mqtt_message
    mqtt_client.add_listener(mqtt_listener)

    # 连接服务器
    mqtt_client.connect()
    while not mqtt_client.is_connected():
        time.sleep(1)
    # mqtt_client.subscribe("save/accSteps/#")
    # mqtt_client.subscribe("hsrg_uwb/#")
    # mqtt_client.subscribe("save/accSteps2/#")
    # mqtt_client.subscribe("/iot/collector/cmdBroker/#")
    # mqtt_client.subscribe("/iot/collector/message/#")
    mqtt_client.subscribe("/iot/collector/circle/#")

    deviceId = "02000010"
    startCmd = collector.cmdGenerator.start_circle(deviceId)
    stopCmd = collector.cmdGenerator.stop_circle(deviceId)

    # mqtt_client.publish(f"/iot/collector/cmdBroker/{deviceId}", bytearray(binary.hex_to_bytes(startCmd)))
    # time.sleep(3)

    mqtt_client.publish(f"/iot/collector/cmdBroker/{deviceId}", bytearray(startCmd))
    startAt = time.time()
    duration = 360
    # duration = 120
    while True:
        time.sleep(1)
        if time.time() - startAt > duration:
            break
    log.info("六分钟时间到...")
    mqtt_client.publish(f"/iot/collector/cmdBroker/{deviceId}", bytearray(stopCmd))

    time.sleep(1)
    sys.exit(0)  # 结束
    pass


if __name__ == "__main__":
    print("\n")

    test()

    time.sleep(1024 << 20)

    ...
