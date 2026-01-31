import json
import functools
import hashlib
import logging
from typing import Callable

import redis

from pylib import JsonEncoder, looper


def connect(config):
    """
    连接客户端
    host 主机地址 127.0.0.1
    port 端口， 6379
    db 数据库编号 0
    username 账号
    password 密码
    decode_responses 自动解码为字符串
    max_connections 最大连接数
    :param config: 配置 { "host": "localhost", "port": 6379, "username": None, "password": None, "decode_responses": False, "max_connections": 10  }
    """

    get_value = lambda key, dv: config[key] if key in config else dv
    pool = redis.ConnectionPool(
        host=get_value("host", "127.0.0.1"),
        port=int(get_value("port", 6379)),
        db=get_value("db", 0),  # 数据库编号
        username=get_value("username", None),  # 账号（如果有）
        password=get_value("password", None),  # 密码（如果有）
        decode_responses=get_value("decode_responses", False),  # 自动解码为字符串
        max_connections=int(get_value("max_connections", 10)),  # 最大连接数
    )
    # 连接池方式（推荐）
    return redis.Redis(connection_pool=pool)


def cache(client: redis.Redis, key_prefix: str, ttl: int = 3600):
    """缓存装饰器"""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            key = f"{key_prefix}{'' if key_prefix[-1] == ':' else ':'}{hashlib.md5(str(args).encode()).hexdigest()}"

            # 尝试从缓存获取
            cached = client.get(key)
            if cached:
                return JsonEncoder.loads(cached)

            # 执行函数
            result = func(*args, **kwargs)

            # 存入缓存
            client.setex(key, ttl, JsonEncoder.dumps2(result))
            return result

        return wrapper

    return decorator


def publish(client: redis.Redis, channel: str, message: str):
    """
    发布
    """
    client.publish(channel, message)
    pass


def subscribe(
    client: redis.Redis,
    channel: str,
    callback: Callable[[dict[str, str | bytes] | dict[str, str | None | bytes]], None],
):
    """
    订阅
    """

    def target():
        pubsub = client.pubsub()
        pubsub.subscribe(channel)
        for message in pubsub.listen():
            if message["type"] == "message":
                callback(message)

    # 订阅者
    looper.executor.execute(target)
