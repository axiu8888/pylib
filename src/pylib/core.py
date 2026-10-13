import atexit
import base64
import binascii
import configparser
import datetime
import decimal
import hashlib
import inspect
import json
import logging
import os
import platform
import subprocess
import threading
import traceback
import uuid
import warnings
from functools import wraps
from uuid import UUID
from snowflake import SnowflakeGenerator

from . import logger

log = logger.get_logger()


class singleton(object):
    """
    单例注解
    """

    _lock = threading.Lock()

    def __init__(self, cls):
        self._cls = cls
        self.instance = None

    def __call__(self):
        if self.instance is None:
            with self._lock:
                if self.instance is None:
                    self.instance = self._cls()
        return self.instance


class PlatformUtils:

    @classmethod
    def isWindows(cls):
        return platform.system().lower() == "windows"

    @classmethod
    def isLinux(cls):
        return platform.system().lower() == "linux"

    @classmethod
    def isMac(cls):
        return platform.system().lower() == "darwin"

    @classmethod
    def isArm(cls):
        import platform

        machine = platform.machine().lower()
        return machine.startswith(("arm", "aarch64")) or machine == "arm64"


@singleton
class Utils(object):
    def __init__(self):
        # self.debug = sys.flags.debug
        # 启动时是否携带 -0 ，如 python -0 xx.py --debug=False，如果是 -0 表示是不debug模式
        self.debug = __debug__
        self.flask_debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
        self.django_debug = os.getenv("DJANGO_DEBUG", "false").lower() == "true"
        self.__snowflakeGenerator__ = SnowflakeGenerator(1)
        pass

    def run_cmd(self, cmd: str | list[str], cwd=None, env=None):
        try:
            # 创建进程
            process = subprocess.Popen(
                cmd,
                cwd=cwd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            # 获取输出和错误
            stdout, stderr = process.communicate()
            return_code = process.wait()
            msg = stdout
            if return_code == 0:
                if len(stdout) > 0:
                    msg = stdout
                elif len(stderr) > 0:
                    msg = stderr
            return {
                "code": return_code,
                "success": return_code == 0,
                "msg": msg,
                "err": stderr,
            }
        except Exception as e:
            raise e

    def try_catch(self, fun, error_callback=None, throw: bool = True, *args, **kwargs):
        """
        执行函数
        :param fun: 函数
        :param error_callback: 处理异常, 并返回另一个结果
        :param args: 参数
        :param kwargs: 关键字
        :return: 返回执行的结果
        """
        try:
            if fun is None:
                return None
            return fun(*args, **kwargs)
        except Exception as e:
            if error_callback:
                return error_callback(e)
            elif throw:
                raise e
            else:
                ...

    def try_catch_print_traceback(self, fun, *args, **kwargs):
        """
        执行函数，如果出错，就打印异常信息栈
        :param fun: 函数
        :param args: 参数
        :param kwargs: 关键字
        :return: 返回执行的结果
        """
        return self.try_catch(
            fun, error_callback=lambda e: traceback.print_exc(), *args, **kwargs
        )

    def try_catch_log(self, fun, *args, **kwargs):
        """
        执行函数，如果出错，就打印异常信息栈
        :param fun: 函数
        :param args: 参数
        :param kwargs: 关键字
        :return: 返回执行的结果
        """
        return self.try_catch(
            fun, error_callback=lambda e: logging.exception(e), *args, **kwargs
        )

    def get_os_name(self):
        system = platform.system()
        if system == "Windows":
            return "windows"
        elif system == "Linux":
            return "linux"
        elif system == "Darwin":
            return "macos"
        else:
            return system

    def md5(self, input: bytes | str, encoding: str = "utf-8") -> bytes:
        """
        生成MD5值
        @param input 输入的字符串
        """
        new_input = input.encode(encoding) if isinstance(input, str) else input
        # 创建一个 MD5 对象
        md5 = hashlib.md5()
        # 更新 MD5 对象的内容为输入字符串的 utf-8 编码
        md5.update(new_input)
        # 获取生成的 MD5 值
        return md5.digest()

    def md5_as_hex(self, input: str, encoding: str = "utf-8"):
        """
        生成MD5值
        @param input 输入的字符串
        """
        value = self.md5(input, encoding)
        return value.hex()

    def md5_file(self, file: str):
        """
        生成MD5值
        @param input 输入的字符串
        """
        # 创建一个 MD5 对象
        md5_hash = hashlib.md5()
        with open(file, "rb") as f:
            while f.readable():
                data = f.read(1024 << 2)
                if len(data) == 0:
                    break
                # 更新 MD5 对象的内容为输入字符串的 utf-8 编码
                md5_hash.update(data)
        # 获取生成的 MD5 值
        return md5_hash.hexdigest()

    def raw_uuid(self) -> UUID:
        return uuid.uuid4()

    def uuid(self) -> str:
        """获取UUID"""
        return str(self.raw_uuid()).replace("-", "")

    def snowflakeId(self):
        return next(self.__snowflakeGenerator__)

    def delete_if_value_none(self, target: any):
        """
        删除值为None的键
        :param target: 需要删除的对象
        :return: 返回删除后的对象
        """
        del_keys = [k for k, v in target.items() if v is None]
        if len(del_keys) > 0:
            for k in del_keys:
                del target[k]
        return target

    def get_header_filename(self, headers: dict, name="content-disposition"):
        """
        获取HTTP请求响应的filename
        """
        value = headers.get(name)
        return None if value is None else str(value).split(";")[1].split("=")[1]

    def str_to_base64(self, string: str) -> str:
        """
        字符串转成base64
        """
        return base64.b64encode(string.encode("utf-8")).decode("utf-8")

    def base64_to_str(self, base64str: str) -> str:
        """
        base64转成字符串
        """
        return base64.b64decode(base64str.encode("utf-8")).decode("utf-8")

    def file_to_base64(self, file: str):
        """
        将文件转换为 base64
        :param file: 文件路径
        :return: 返回base64字符串
        """
        with open(file, "rb") as fr:
            base64_str = base64.b64encode(fr.read())  # base64类型
            return base64_str.decode("utf-8")

    def get_config_name(self, name: str, dev=False):
        conf_name = name
        if dev:
            suffix_idx = name.rindex(".")
            suffix = name[suffix_idx:] if suffix_idx > 0 else ""
            conf_name = f"{name[0:suffix_idx] if suffix_idx > 0 else name}-dev{suffix}"
            if not os.path.exists(conf_name):
                conf_name = name  # 如果不存在，默认使用主配置
        return conf_name

    def get_selective_config_name(self, names: str | list[str], dev=False):
        conf_name = False
        if isinstance(names, list):
            for name in names:
                conf_name = self.get_config_name(name, dev)
                if os.path.exists(conf_name):
                    break
        else:
            conf_name = self.get_config_name(names, dev)
        return conf_name

    def load_config(
        self, names: str | list[str], encoding="utf-8", dev=False
    ) -> configparser.ConfigParser | object:
        """
        加载配置文件
        :param names: 配置文件
        :param dev: 是否开启开发者模式
        :param encoding: 编码格式
        :return: 返回配置对象
        """
        conf_name = self.get_selective_config_name(names, dev)
        if not os.path.exists(conf_name):
            raise Exception(
                f"缺少 {conf_name if isinstance(names, list) else ', '.join(names)} 配置文件"
            )
        if conf_name.endswith(".json"):
            return JsonEncoder.load(conf_name, remove_comments=True)
        else:
            # 实例化configParser对象
            cfg = configparser.ConfigParser()
            cfg.read(conf_name, encoding=encoding)
            return cfg

    def get_config_lines(self, config: configparser.ConfigParser):
        """
        读取配置的每一行
        """
        lines = []
        for section in config.sections():
            lines.append(f"[{section}]")
            # 遍历当前 Section 下的所有 Option
            for key, value in config.items(section):
                lines.append(f"{key} = {value}")
            lines.append("\n")  # 添加空行分隔不同 Section
        return lines

    def get_option(
        self,
        cfg: configparser.ConfigParser | object,
        section: str,
        option: str,
        default_value=None,
        global_section: str = "global",
        global_option: str = None,
        allow_empty: bool = True,
        raw=True,
    ):
        """
        获取配置
        :param cfg: 配置对象
        :param section: 配置片段名
        :param option:  可选项名
        :param default_value: 默认值
        :param global_section: 全局section，默认 global
        :param global_option: 全局参数
        :param allow_empty:是否允许为
        :param raw: 是否取原值
        :return: 返回读取的值或默认值
        """
        global_option = (
            global_option
            if global_option is not None and len(global_option.strip()) > 0
            else option
        )
        if isinstance(cfg, configparser.ConfigParser):
            value = None
            if cfg.has_option(section, option):
                value = cfg.get(section, option, raw=raw)
                if global_option and not value:
                    value = cfg.get(global_section, global_option, raw=raw) if cfg.has_option(global_section, global_option) else None
                return default_value if not allow_empty and (value is None or value == "") else value
            if cfg.has_option(global_section, global_option):
                value = cfg.get(global_section, global_option, raw=raw)
            if value is not None:
                if not allow_empty and not value == "":
                    return value
                return value
            return default_value
        else:
            value = (
                cfg[section][option]
                if section in cfg and option in cfg[section]
                else None
            )
            if value is None:
                value = (
                    cfg[global_section][global_option]
                    if global_section in cfg and global_option in cfg[global_section]
                    else None
                )
            return default_value if not allow_empty and value == "" else value

    def basic_token(self, username: str, password: str) -> str:
        """
        转换成 Basic token的样式 -->: Authorization: Basic base64encode(username:password)
        :param username: 用户名
        :param password: 密码
        :return: 返回 Basic token
        """
        return f"Basic {self.str_to_base64(f'{username}:{password}')}"

    def itr_symbol(self, symbol: str = "-", count: int = 150, newline=True) -> str:
        """
        迭代符号
        :param symbol: 符号，默认 -
        :param count: 数量，默认150
        :param newline: 是否前后换行
        :return: 返回字符
        """
        nl = "\n" if newline else ""
        return f"{nl}{''.join([symbol for i in range(count)])}{nl}"


utils = Utils()
"""
工具类
"""


def deprecated(func):
    """这是一个标记函数为过时的装饰器"""

    @wraps(func)
    def wrapper(*args, **kwargs):
        warnings.warn(
            f"函数 {func.__name__} 已过时，将在未来版本中移除",
            category=DeprecationWarning,
            stacklevel=2,
        )
        return func(*args, **kwargs)

    return wrapper


@singleton
class ShutdownHook(object):
    """结束的钩子"""

    def __init__(self):
        self.hooks = []
        atexit.register(self._shutdown)

    def _shutdown(self):
        while len(self.hooks) > 0:
            hook = self.hooks.pop(0)
            try:
                hook()
            except Exception as e:
                logging.exception(e)

    def register(self, hook):
        """注册"""
        self.hooks.append(hook)


# 自定义 JSON 编码器处理 datetime 类型的对象
class JsonEncoder(json.JSONEncoder):
    def __init__(
        self,
        *,
        skipkeys=False,
        ensure_ascii=True,
        check_circular=True,
        allow_nan=True,
        sort_keys=False,
        indent=None,
        separators=None,
        default=None,
        pattern="%Y-%m-%d %H:%M:%S",
    ):
        super().__init__(
            skipkeys=skipkeys,
            ensure_ascii=ensure_ascii,
            check_circular=check_circular,
            allow_nan=allow_nan,
            sort_keys=sort_keys,
            indent=indent,
            separators=separators,
            default=default,
        )
        self.pattern = pattern

    def default(self, obj):
        if isinstance(obj, bytes):
            return binascii.hexlify(obj).decode("utf-8")
        elif isinstance(obj, datetime.datetime):
            return obj.strftime(self.pattern)
        elif isinstance(obj, datetime.date):
            return obj.strftime("%Y-%m-%d")
        elif isinstance(obj, datetime.time):
            return obj.strftime("%H:%M:%S")
        elif isinstance(obj, decimal.Decimal):
            return float(obj)
        elif inspect.iscoroutine(obj):
            return "[coroutine]"
        elif inspect.isfunction(obj):
            return "[function]"
        elif inspect.ismethod(obj):
            return "[method]"
        try:
            return json.JSONEncoder.default(self, obj)
        except TypeError as e:
            print(f"json序列化错误: {obj}", e)
            raise e

    @staticmethod
    def dumps(
        obj,
        *,
        skipkeys=False,
        ensure_ascii=False,
        check_circular=True,
        allow_nan=True,
        cls=None,
        indent=4,
        separators=(", ", ": "),
        default=None,
        sort_keys=False,
        **kw,
    ):
        cls = JsonEncoder if cls is None else cls
        return json.dumps(
            obj,
            skipkeys=skipkeys,
            ensure_ascii=ensure_ascii,
            check_circular=check_circular,
            allow_nan=allow_nan,
            cls=cls,
            indent=indent,
            separators=separators,
            default=default,
            sort_keys=sort_keys,
            **kw,
        )

    @staticmethod
    def dumps2(
        obj,
        *,
        skipkeys=False,
        ensure_ascii=False,
        check_circular=True,
        allow_nan=True,
        cls=None,
        indent=None,
        separators=(",", ":"),
        default=None,
        sort_keys=False,
        **kw,
    ):
        return JsonEncoder.dumps(
            obj,
            skipkeys=skipkeys,
            ensure_ascii=ensure_ascii,
            check_circular=check_circular,
            allow_nan=allow_nan,
            cls=cls,
            indent=indent,
            separators=separators,
            default=default,
            sort_keys=sort_keys,
            **kw,
        )

    @staticmethod
    def load(file: str, mode="r", encoding="utf-8", remove_comments: bool = False):
        content = open(file=file, mode=mode, encoding=encoding).read()
        return JsonEncoder.loads(content, remove_comments)

    @staticmethod
    def loads(content: str, remove_comments: bool = False):
        json_str = JsonEncoder.remove_comments(content) if remove_comments else content
        return json.loads(json_str)

    @staticmethod
    def remove_comments2(json_str: str):
        """
        移除 json 的注释
        """
        import re

        # 移除 // 注释
        json_str1 = re.sub(r"//.*", "", json_str)
        # 移除 /* */ 注释
        json_str2 = re.sub(r"/\*.*?\*/", "", json_str1, flags=re.DOTALL)
        return json.loads(json_str2)

    @staticmethod
    def remove_comments(json_str):
        """
        安全地移除 JSON 中的注释，不影响字符串内容
        """
        in_string = False
        escape = False
        result = []
        i = 0
        n = len(json_str)

        while i < n:
            char = json_str[i]

            # 处理转义字符
            if escape:
                result.append(char)
                escape = False
                i += 1
                continue

            # 处理字符串开始/结束
            if char == '"' and not in_string:
                in_string = True
                result.append(char)
            elif char == '"' and in_string:
                in_string = False
                result.append(char)
            # 处理转义字符标记
            elif char == "\\" and in_string:
                escape = True
                result.append(char)
            # 处理注释（不在字符串中时）
            elif not in_string and i + 1 < n and json_str[i : i + 2] == "//":
                # 找到行尾
                while i < n and json_str[i] != "\n":
                    i += 1
                # 保留换行符
                if i < n and json_str[i] == "\n":
                    result.append("\n")
            elif not in_string and i + 1 < n and json_str[i : i + 2] == "/*":
                # 找到注释结束
                while i + 1 < n and json_str[i : i + 2] != "*/":
                    i += 1
                i += 2  # 跳过 '*/'
                continue
            else:
                result.append(char)

            i += 1

        return "".join(result)
