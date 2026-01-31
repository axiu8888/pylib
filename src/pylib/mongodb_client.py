import pymongo
from Demos.win32ts_logoff_disconnected import username


def connect(config):
    """
    连接客户端
    host 主机地址 127.0.0.1
    port 端口， 27017
    username 账号
    password 密码
    :param config: 配置 { "host": "localhost", "port": 27017, "username": None, "password": None  }
    """

    get_value = lambda key, dv: config[key] if key in config else dv
    client = pymongo.MongoClient(
        host=get_value("host", "127.0.0.1"),
        port=int(get_value("port", 27017)),
        username=get_value("username", None),
        password=get_value("password", None),
    )
    return client
