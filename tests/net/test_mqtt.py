import logging
import time

from src.pylib import logger, mqtt, utils

log = logger.get_logger()
# log.setLevel(logging.DEBUG)


def test():
    # 使用示例
    # 创建客户端
    mqtt_client = mqtt.MQTTClient(
        client_id=f"pymqtt_{utils.uuid()[0:10]}",
        host="192.168.1.204",  # 公共 MQTT 服务器
        port=2883,
        # host="127.0.0.1",
        # port=1883,
        auto_connect=True,
        reconnect_interval=10,
    )

    ml = mqtt.MQTTListener(log_level=logging.INFO)
    ml.on_connect = lambda client, userdata, flags, *args, **kwargs: client.subscribe("/iot/mattress/spo2/publish/+")
    ml.on_publish = lambda client, userdata, mid, *args, **kwargs: ...
    def onmessage(client, userdata, msg, *args, **kwargs):
        log.info(f"收到消息 - 主题: {msg.topic}, 消息: {msg.payload.decode()}")
    ml.on_message = onmessage
    mqtt_client.add_listener(ml)

    # 添加连接回调
    # def on_connect_callback(client, userdata, flags, reason_code, *args, **kwargs):
    #     if reason_code == 0:
    #         log.info("=== 连接成功，开始订阅主题 ===")
    #         # 连接成功后订阅主题
    #         mqtt_client.subscribe("test/topic", 1)
    #
    # # 自定义消息处理
    # def custom_message_handler(client, userdata, msg, *args, **kwargs):
    #     log.info(f"自定义处理 - 主题: {msg.topic}, 消息: {msg.payload.decode()}")
    #
    # ml.on_connect = on_connect_callback
    # ml.on_message = custom_message_handler

    try:
        # 连接服务器
        mqtt_client.connect()

        # 主循环
        counter = 0
        while True:
            if mqtt_client.is_connected():
                # 发布消息
                message = {"counter": counter, "timestamp": time.time()}
                mqtt_client.publish("/test/topic", message, qos=1)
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
