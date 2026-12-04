import logging
import os
import time

from src.pylib import logger, mqtt, utils

log = logger.get_logger(filename=f"{os.getcwd()}/tmp/trace.log")
# log.setLevel(logging.DEBUG)


lastSn = 0


def test():
    # 使用示例
    # 创建客户端
    mqtt_client = mqtt.MQTTClient(
        client_id=f"pymqtt_{utils.uuid()[0:10]}",
        # host="192.168.1.198",  # 公共 MQTT 服务器
        # host="192.168.6.9",  # 公共 MQTT 服务器
        host="pr.sensecho.com",  # 公共 MQTT 服务器
        port=2883,
        auto_connect=True,
        reconnect_interval=10,
    )

    mqtt_listener = mqtt.MQTTListener(log_level=logging.INFO)
    mqtt_listener.on_connect = lambda client, userdata, flags, *args, **kwargs: ...  # client.subscribe("/iot/mattress/spo2/publish/+")
    mqtt_listener.on_publish = lambda client, userdata, mid, *args, **kwargs: ...

    def mqtt_message(client, userdata, msg, *args, **kwargs):
        global lastSn
        log.info(f"主题: {msg.topic}, 消息: {msg.payload.decode()}")
        # zp = collector.parser.parse_zcenter(msg.payload)
        # curSn = zp.packageSn
        # log.info(f"主题: {msg.topic}, 是否丢包: {(lastSn + 1) != curSn}, 消息: {vars(zp)}")
        # lastSn = curSn
        pass

    mqtt_listener.on_message = mqtt_message
    mqtt_client.add_listener(mqtt_listener)

    try:
        # 连接服务器
        mqtt_client.connect()

        while True:
            if mqtt_client.is_connected():
                # mqtt_client.subscribe("save/accSteps2/+")
                mqtt_client.subscribe("hardware/201a0012")
                # mqtt_client.subscribe("hardware/+")
                # mqtt_client.subscribe("/sport/device/#")
                break
            time.sleep(1)
        # 主循环
        counter = 0
        while True:
            if mqtt_client.is_connected():
                # 发布消息
                # message = {"counter": counter, "timestamp": time.time()}
                # mqtt_client.publish("/test/topic", message, qos=1)
                counter += 1

            time.sleep(5)

    except KeyboardInterrupt:
        log.info("正在断开连接...")
        mqtt_client.disconnect()


if __name__ == "__main__":
    print("\n")

    test()

    time.sleep(1024 << 20)

    ...
