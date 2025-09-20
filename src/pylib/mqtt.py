from paho.mqtt import client
from paho.mqtt.client import MQTTv311
from paho.mqtt.enums import CallbackAPIVersion
from pycparser.c_ast import Union

from . import looper
from .core import utils
from .logger import get_logger

log = get_logger()


class Mqtt(client.Client):
    """MQTT客户端"""

    def __init__(self,
                 host: str,
                 port: int = 1883,
                 client_id=f'pymqtt-{utils.uuid()[0:12]}',
                 clean_session=None,
                 userdata=None,
                 protocol=MQTTv311,
                 transport="tcp",
                 reconnect_on_failure=True,
                 forever=False,
                 callback_api_version=CallbackAPIVersion.VERSION1):
        super().__init__(callback_api_version=callback_api_version,
                         client_id=client_id,
                         clean_session=clean_session,
                         userdata=userdata,
                         protocol=protocol,
                         transport=transport,
                         reconnect_on_failure=reconnect_on_failure,
                         )
        self.host = host
        self.port = port
        self.forever = forever

    def connect_start(self, new_thread=False):
        """连接"""
        def connect_now():
            try:
                self.connect(host=self.host, port=self.port)  # 链接
                if self.forever:
                    self.loop_forever()
                else:
                    self.loop_start()
            except KeyboardInterrupt as e:
                log.exception("连接被中断", e)
        if new_thread:
            looper.start_thread(target=connect_now) # 开启新线程连接
        else:
            connect_now()
        pass

    def disconnect_stop(self):
        """断开"""
        self.disconnect()
        self.loop_stop()
        pass

    def on_connect(self, c: client.Client, userdata, flags: dict[str, int], reason_code: int):
        """
        连接
        :param c: 客户端
        :param userdata: 用户数据
        :param flags: 标记
        :param reason_code: 原因码
        """
        pass

    def on_message(self, c: client.Client, userdata, msg: client.MQTTMessage):
        """
        连接
        :param c: 客户端
        :param userdata: 用户数据
        :param msg: 消息
        """
        pass

    def send(self, topic: str, data: str | bytearray | bytes, is_async: bool = False):
        if is_async:
            async def main(): self.publish(topic, data)
            looper.asyncio_run(main())
        else:
            self.publish(topic, data)
        pass
