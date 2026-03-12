from __future__ import annotations

import json
import logging
from typing import Optional, Any

from paho.mqtt import client as PahoMqtt
from paho.mqtt.enums import CallbackAPIVersion

from . import logger
from . import looper, net
from .core import utils

log = logger.get_logger()

__mqtt_looper__ = looper.Looper("MQTT-Looper")


class MQTTListener(object):

    def __init__(self, log_level: int = logging.NOTSET):
        self.log_level = log_level
        pass

    def on_connect(self,
                   client: MQTTClient,
                   userdata: object,
                   flags: dict[str, int],
                   reason_code: int,
                   properties: dict[str, Any],
                   *args,
                   **kwargs,
                   ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[mqtt, id:{client.client_id}] on_connect，args: {args}, kwargs: {kwargs}")
        pass

    def on_publish(self, client: PahoMqtt.Client, userdata: object, mid, *args, **kwargs):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[mqtt, id:{client.client_id}] on_publish，args: {args}, kwargs: {kwargs}")
        pass

    def on_subscribe(self,
                     client: PahoMqtt.Client,
                     userdata: object,
                     mid,
                     granted_qos,
                     *args,
                     **kwargs,
                     ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[mqtt, id:{client.client_id}] on_subscribe，args: {args}, kwargs: {kwargs}")
        pass

    def on_message(self,
                   client: MQTTClient,
                   userdata: object,
                   msg: PahoMqtt.MQTTMessage,
                   *args,
                   **kwargs,
                   ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[mqtt, id:{client.client_id}] on_message，args: {args}, kwargs: {kwargs}")
        pass

    def on_disconnect(self,
                      client: MQTTClient,
                      userdata: object,
                      flags: dict[str, int],
                      reason_code: int,
                      properties: dict[str, Any],
                      *args,
                      **kwargs,
                      ):
        if log.checkLevel(self.log_level):
            log.print(
                self.log_level, f"[mqtt, id:{client.client_id}] on_disconnect，args: {args}, kwargs: {kwargs}")
        pass


class Connector(net.Connector):

    def __init__(self, target: MQTTClient):
        self.target = target
        pass

    def connector_connect(self):
        self.target.__connect__()

    def connector_is_connected(self) -> bool:
        return self.target.is_connected()


class MQTTClient:
    """MQTT 客户端，支持自动重连"""

    def __init__(self,
                 host: str,
                 port: int,
                 client_id: str = f"pymqtt-{utils.uuid()[0:10]}",
                 username: Optional[str] = None,
                 password: Optional[str] = None,
                 keepalive: int = 60,
                 clean_session: int = False,
                 auto_connect: bool = False,
                 reconnect_interval: int = 10,
                 my_looper: looper.Looper = None,
                 ):

        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.keepalive = keepalive
        self.auto_connect = auto_connect
        self.reconnect_interval = reconnect_interval

        self.client_id = client_id
        # 创建客户端
        self.client = PahoMqtt.Client(client_id=client_id,
                                      clean_session=clean_session, # 保持会话，避免重连后丢失消息
                                      callback_api_version=CallbackAPIVersion.VERSION2,  # 版本2
                                      )

        # 设置认证信息
        if username and password:
            self.client.username_pw_set(username, password)

        # 设置回调函数
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.on_publish = self._on_publish
        self.client.on_subscribe = self._on_subscribe

        # 连接状态
        self.__connected__ = False
        self.__disconnected__ = False
        self.__locking__ = False
        self.__listeners__: set[MQTTListener] = set()

        # TLS/SSL 配置
        self.tls_config = None

        self.my_looper = my_looper or __mqtt_looper__
        self.in_loop = self.my_looper.run

        self.connector = Connector(target=self)
        self.auto_connector = net.AutoConnector(target=self.connector,
                                                interval=reconnect_interval,
                                                my_looper=self.my_looper)
        pass

    def set_tls(self, ca_certs: str = None, certfile: str = None, keyfile: str = None):
        """配置 TLS/SSL 连接"""
        self.client.tls_set(ca_certs=ca_certs,
                            certfile=certfile, keyfile=keyfile)
        # 对于自签名证书，可能需要设置此选项
        # self.client.tls_insecure_set(True)
        pass

    def _on_connect(self,
                    client,
                    userdata: Any,
                    flags: int,
                    reason_code: PahoMqtt.ReasonCode,
                    properties: PahoMqtt.Properties,
                    *args,
                    **kwargs,
                    ):
        """连接回调"""
        self.__connected__ = reason_code == 0
        if reason_code == 0:
            if log.isDebug():
                log.debug(
                    f"[ MQTT, {self.client_id} ] 成功连接到服务器 {self.host}:{self.port}")
            self.auto_connector.stop()
            # 执行连接回调
            self._call_listeners_("on_connect",
                                  client=self,
                                  userdata=userdata,
                                  flags=flags,
                                  reason_code=reason_code,
                                  properties=properties,
                                  args=args,
                                  kwargs=kwargs,
                                  )
        else:
            if log.isDebug():
                log.warning(f"[ MQTT, {self.client_id} ] 连接失败，返回码: {reason_code}")
        pass

    def _on_disconnect(self,
                       client,
                       userdata: Any,
                       flags: int,
                       reason_code: PahoMqtt.ReasonCode,
                       properties: PahoMqtt.Properties,
                       *args,
                       **kwargs,
                       ):
        """断开连接回调"""
        self.__connected__ = False
        log.warning(f"[ MQTT, {self.client_id} ] 与服务器断开连接，返回码: {reason_code}")

        try:
            # 执行断开连接回调
            self._call_listeners_("on_disconnect",
                                  client=self,
                                  userdata=userdata,
                                  flags=flags,
                                  reason_code=reason_code,
                                  properties=properties,
                                  args=args,
                                  kwargs=kwargs,
                                  )
        finally:
            # 非正常断开，启动重连
            if reason_code != 0 and not self.__disconnected__:
                self.auto_connector.start(
                    auto=self.auto_connect, delay=None, interval=self.reconnect_interval)
        pass

    def _on_message(self,
                    client: PahoMqtt.Client,
                    userdata,
                    msg: PahoMqtt.MQTTMessage,
                    *args,
                    **kwargs,
                    ):
        """消息接收回调"""
        # if log.isDebug(): log.debug(f"[ MQTT, {self.client_id} ] 收到消息 - 主题: {msg.topic}, QoS: {msg.qos}")
        self._call_listeners_("on_message",
                              client=self,
                              userdata=userdata,
                              msg=msg,
                              args=args,
                              kwargs=kwargs,
                              )
        pass

    def _on_publish(self,
                    client: PahoMqtt.Client,
                    userdata: Any,
                    mid: int,
                    reason_code: PahoMqtt.ReasonCode,
                    properties: PahoMqtt.Properties,
                    *args,
                    **kwargs,
                    ):
        """消息发布回调"""
        # if log.isDebug(): log.debug(f"[ MQTT, {self.client_id} ] 消息已发布，消息ID: {mid}")
        self._call_listeners_("on_publish",
                              client=self,
                              userdata=userdata,
                              mid=mid,
                              properties=properties,
                              args=args,
                              kwargs=kwargs,
                              )
        pass

    def _on_subscribe(self,
                      client: PahoMqtt.Client,
                      userdata: Any,
                      mid: int,
                      granted_qos: int,
                      properties: PahoMqtt.Properties,
                      *args,
                      **kwargs,
                      ):
        """订阅回调"""
        # if log.isDebug(): log.debug(f"[ MQTT, {self.client_id} ], mid: {mid}, 订阅成功，QoS: {granted_qos}")
        self._call_listeners_("on_subscribe",
                              client=self,
                              userdata=userdata,
                              mid=mid,
                              granted_qos=granted_qos,
                              properties=properties,
                              args=args,
                              kwargs=kwargs,
                              )

    def __connect__(self):
        if self.is_connected() or self.__locking__: return
        try:
            if log.isDebug(): log.debug(f"[ MQTT, {self.client_id} ] 正在连接服务器 {self.host}:{self.port}")
            self.__locking__ = True
            self.__disconnected__ = False
            self.client.connect(self.host, self.port, self.keepalive)
            self.client.loop_start()  # 启动网络循环（非阻塞）
        except Exception as e:
            log.error(f"[ MQTT, {self.client_id} ] 连接失败: {e}")
            raise e
        finally:
            self.__locking__ = False

    def connect(self, auto_connect: bool = None):
        """连接服务器"""
        if self.is_connected():
            return
        if auto_connect is not None:
            self.auto_connect = auto_connect
        if self.auto_connect:
            self.auto_connector.start(
                auto=self.auto_connect, delay=0, interval=self.reconnect_interval)
        else:
            self.__connect__()

    def disconnect(self):
        """断开连接"""
        try:
            if self.__disconnected__:
                return
            # if log.isDebug(): log.debug(f"[ MQTT, {self.client_id} ] 正在断开连接")
            self.__connected__ = False
            self.__disconnected__ = True
            self.client.loop_stop()
            self.client.disconnect()
        finally:
            self.auto_connector.stop()

    def publish(self, topic: str, payload, qos: int = 0, retain: bool = False):
        """发布消息"""
        if not self.__connected__:
            log.warning(
                f"[ MQTT, {self.client_id} ] 客户端未连接，无法发布消息, topic: {topic}")
            return False

        try:
            if isinstance(payload, (dict, list)):
                payload = json.dumps(payload)
            result = self.client.publish(topic, payload, qos, retain)
            return result[0] == PahoMqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            log.error(
                f"[ MQTT, {self.client_id} ] 发布消息失败: {e}, topic: {topic}")
            return False
        pass

    def subscribe(self, topic: str, qos: int = 0):
        """订阅主题"""
        if not self.__connected__:
            log.warning(f"[ MQTT, {self.client_id} ] 客户端未连接，无法订阅主题")
            return False
        try:
            result = self.client.subscribe(topic, qos)
            log.debug(f"[ MQTT, {self.client_id} ] 订阅主题: {topic}, QoS: {qos}")
            return result[0] == PahoMqtt.MQTT_ERR_SUCCESS
        except Exception as e:
            log.error(f"[ MQTT, {self.client_id} ] 订阅主题失败: {e}")
            return False
        pass

    def add_listener(self, listener: MQTTListener):
        """添加监听"""
        if listener:
            self.__listeners__.add(listener)
        pass

    def remove_listener(self, listener: MQTTListener):
        """添加监听"""
        if listener:
            self.__listeners__.remove(listener)
        pass

    def _call_listeners_(self, method: str, *args, **kwargs):
        for lst in self.__listeners__:
            try:
                fun = lst.__getattribute__(method)
                fun(*args, **kwargs)
            except Exception as e:
                log.error(
                    f"[ MQTT, {self.client_id} ], {method} 连接回调执行失败: {e}")

    def is_connected(self) -> bool:
        """检查连接状态"""
        return self.__connected__
