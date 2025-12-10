import atexit
import base64
import binascii
import configparser
import datetime
import decimal
import gzip
import hashlib
import io
import json
import logging
import os
import platform
import shutil
import tempfile
import threading
import traceback
import uuid
import warnings
from functools import wraps
from uuid import UUID

from .logger import get_logger

log = get_logger()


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
        pass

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

    def md5(self, input: str):
        """
        生成MD5值
        @param input 输入的字符串
        """
        # 创建一个 MD5 对象
        md5_hash = hashlib.md5()
        # 更新 MD5 对象的内容为输入字符串的 UTF-8 编码
        md5_hash.update(input.encode("utf-8"))
        # 获取生成的 MD5 值
        return md5_hash.hexdigest()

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
                # 更新 MD5 对象的内容为输入字符串的 UTF-8 编码
                md5_hash.update(data)
        # 获取生成的 MD5 值
        return md5_hash.hexdigest()

    def raw_uuid(self) -> UUID:
        return uuid.uuid4()

    def uuid(self) -> str:
        """获取UUID"""
        return str(self.raw_uuid()).replace("-", "")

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

    def filepath(self, filepath: str, ifNone: str = ''):
        """
        格式化文件路径
        """
        if filepath is None:
            return ifNone
        return filepath.replace("\\", "/").replace("//", "/")

    def get_filename(self, filepath: str, trim_suffix: bool = False):
        """
        获取文件名
        """
        if filepath is None:
            return ""
        filepath = self.filepath(filepath)
        name = filepath[max(filepath.rfind("/") + 1, 0):]
        return name[0:name.rindex('.')] if trim_suffix else name

    def get_parentdir(self, filepath: str):
        """
        获取父目录
        """
        if filepath is None:
            return ""
        filepath = self.filepath(filepath)
        return filepath[: max(filepath.rfind("/"), 0)]

    def get_tmpdir(self):
        """
        获取临时目录
        """
        return tempfile.gettempdir()

    def delete_if_empty(self, filepath: str | list):
        """
        删除文件或目录
        """
        if isinstance(filepath, list):
            for file in filepath:
                self.delete_if_empty(file)
            return
        if os.path.isdir(filepath):
            if len(os.listdir(filepath)) > 0:
                return
            self.delete_file(filepath)

    def delete_file(self, filepath: str | list):
        """
        删除文件或目录
        """
        if isinstance(filepath, list):
            for file in filepath:
                self.delete_file(file)
            return
        if os.path.isdir(filepath):
            subfiles = self.list_files(filepath, multi_level=False, only_file=False)
            for subfile in subfiles:
                self.delete_file(subfile)
            os.removedirs(filepath)
        else:
            if os.path.exists(filepath):
                os.remove(path=filepath)

    def get_file_suffix(self, filepath: str, suffix="."):
        """
        获取文件名
        """
        if filepath is None:
            return None
        filename = self.get_filename(filepath)
        return (
            filename[filename.rindex(suffix):]
            if filename.rindex(suffix) >= 0
            else None
        )

    def mkdirs(self, filepath: str):
        """
        创建目录
        """
        return self.createIfNotExist(filepath=filepath, dir=True)

    def createIfNotExist(self, filepath: str, dir=False):
        """
        创建文件或目录，如果不存在，就创建
        """
        filepath = self.filepath(filepath)
        if os.path.exists(filepath):
            return filepath
        elif dir:
            os.makedirs(filepath)
        else:
            filepath = self.filepath(filepath)
            if filepath.rfind("/") > 0:
                parent_dir = filepath[0: filepath.rfind("/")]
                if not os.path.exists(parent_dir):
                    os.makedirs(parent_dir)
        if not dir:
            with open(filepath, "w") as f:
                pass
        return filepath

    def list_files(self, dir: str, multi_level: bool = False, only_file: bool = False):
        """
        列出全部的子文件或目录
        :param dir: 目录
        :param multi_level: 多层级
        :param only_file: 仅文件
        :return: 返回列出的子文件
        """
        if not os.path.isdir(dir):
            return []
        dir = dir.replace("\\", "/").replace("//", "/")
        sub_files = []
        for file in [f"{dir}/{name}" for name in os.listdir(dir)]:
            if not only_file or os.path.isfile(file):
                sub_files.append(file)
            if multi_level and os.path.isdir(file):
                sub_files.extend(self.list_files(dir=file, multi_level=multi_level))
        return [sf.replace("\\", "/").replace("//", "/") for sf in sub_files]

    def open_utf8(
            self, file: str, auto_create: bool = False, mode="a+", encoding="utf-8"
    ):
        """
        打开文件
        :param file: 文件
        :return: 返回文件流
        """
        if auto_create:
            self.createIfNotExist(file)
        return open(file=file, mode=mode, encoding=encoding, newline="\n")

    def writefile(self, filename: str, data, mode=None, encoding="utf-8"):
        """
        写入文件
        :param filename: 文件
        :param data:  文件
        :param mode:  模式 r、w、x、a、b、t、+
        :param encoding: 编码格式
        """
        self.createIfNotExist(filename, dir=False)
        if isinstance(data, str):
            mode = ("w" if isinstance(data, str) else "w+") if mode is None else mode
            with open(filename, mode=mode, encoding=encoding) as f:
                f.write(data)
                f.flush()
        else:
            with open(filename, mode="w+b") as f:
                f.write(data)
                f.flush()

    def decode(self, data: bytes, encoding: str = "utf-8", strip=False):
        """
        对数据解码
        :param encoding: 编码格式
        :return: 返回解码后的数据
        """
        for encoding in [encoding, "utf-8", "gbk", "ISO-8859-1", "latin1", "cp1252"]:
            try:
                content = data.decode(encoding)
                return content.strip() if strip else content
            except UnicodeDecodeError:
                continue
        raise ValueError(f"无法识别的编码格式[{encoding}]: {data}")

    """
    文件读写
    """

    def readfile(self, filename: str, mode="rb+", encoding=None):
        """
        读取文件
        :param filename: 文件名
        :param mode: 模式
            'r'       open for reading (default)
            'w'       open for writing, truncating the file first
            'x'       create a new file and open it for writing
            'a'       open for writing, appending to the end of the file if it exists
            'b'       binary mode
            't'       text mode (default)
            '+'       open a disk file for updating (reading and writing)
        :return: 返回读取的结果
        """
        with open(filename, mode=mode, encoding=encoding) as f:
            return f.read()

    def read_encode(self, filename: str, encoding="UTF-8") -> str:
        """
        读取文件
        :param filename: 文件名
        :param mode: 模式
            'r'       open for reading (default)
            'w'       open for writing, truncating the file first
            'x'       create a new file and open it for writing
            'a'       open for writing, appending to the end of the file if it exists
            'b'       binary mode
            't'       text mode (default)
            '+'       open a disk file for updating (reading and writing)
        :return: 返回读取的结果
        """
        data = self.readfile(filename=filename)
        return self.decode(data, encoding=encoding)

    def read_as_utf8(self, filename: str) -> str:
        """读取文件"""
        return self.read_encode(filename=filename, encoding="UTF-8")

    def read_as_json(self, filename: str, encoding="utf-8") -> object:
        """读取文件为json"""
        return json.loads(self.read_encode(filename=filename, encoding=encoding))

    def read_lines(self, filename: str, encoding="utf-8", strip=False) -> list[str]:
        """
        读取文件行
        :param filename: 文件名
        :param encoding: 编码格式
        :param strip: 是否移除换行符
        :return: 返回读取的行
        """
        with open(filename, mode="rb+") as f:
            lines = f.readlines()
            return [self.decode(line, encoding=encoding, strip=strip) for line in lines]

    def read_lines_handle(self, filename: str, encoding="utf-8", handle=None):
        """读取文件行"""
        with open(filename, mode="r", encoding=encoding) as f:
            index = 0
            while True:
                line = f.readline()
                if not line:
                    break
                handle(line, index)
                index += 1

    def get_header_filename(self, headers: dict, name="content-disposition"):
        """
        获取HTTP请求响应的filename
        """
        value = headers.get(name)
        return None if value is None else str(value).split(";")[1].split("=")[1]

    def copy_file(self, src: str, dest: str):
        """
        拷贝文件或目录
        """
        if os.path.exists(src):
            if os.path.isdir(src):
                shutil.copytree(src, dest, dirs_exist_ok=os.path.exists(dest))
            else:
                self.createIfNotExist(self.get_parentdir(dest), dir=True)
                shutil.copy2(src, dest)

    def move_file(self, src: str, dest: str):
        """
        拷贝文件或目录
        """
        if os.path.exists(src):
            if os.path.isdir(src):
                shutil.copytree(src, dest, dirs_exist_ok=os.path.exists(dest))
            else:
                self.createIfNotExist(self.get_parentdir(dest), dir=True)
                shutil.move(src, dest)

    def file_split(self,
                   filepath: str,
                   encoding="utf-8",
                   max_size: int = 100 * (1024 << 10),
                   dest_dir: str = None,
                   ):
        """
        文件分隔板
        :param filepath: 文件全路径
        :param encoding: 文件编码
        :param max_size: 最大长度
        :param dest_dir: 目标目录
        :return: 返回分割的文件地址
        """
        if os.path.exists(filepath) and os.path.getsize(filepath) > max_size:
            dest_dir = os.path.dirname(filepath) if dest_dir is None else dest_dir
            out_files = []
            with open(filepath, mode="r+", encoding=encoding) as fr:
                fw = None
                index = 1
                while True:
                    line = fr.readline()
                    if line is None or line == "":
                        break
                    if fw is None:
                        filename = self.get_filename(filepath)
                        suffix = self.get_file_suffix(filename)
                        line_file = f"{dest_dir}/{filename.replace(suffix, '')}__{index}{suffix}"
                        index = index + 1
                        out_files.append(line_file)
                        self.createIfNotExist(filepath=line_file, dir=False)
                        fw = open(line_file, mode="w+", encoding=encoding, newline="\n")
                    fw.write(line)
                    fw.flush()
                    if os.path.getsize(fw.name) >= max_size:
                        fw.close()
                        fw = None
            if fw is not None:
                fw.close()
            return out_files
        return []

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

    def load_config(self, name: str, dev=False, encoding="UTF-8"):
        """
        加载配置文件
        :param name: 配置文件
        :param dev: 是否开启开发者模式
        :param encoding: 编码格式
        :return: 返回配置对象
        """
        conf_name = name
        if dev:
            suffix_idx = name.rindex(".")
            suffix = name[suffix_idx:] if suffix_idx > 0 else ""
            conf_name = f"{name[0:suffix_idx] if suffix_idx > 0 else name}-dev{suffix}"
            if not os.path.exists(conf_name):
                conf_name = name #如果不存在，默认使用主配置
        if not os.path.exists(conf_name):
            raise Exception(f"缺少 {conf_name} 配置文件")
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

    def get_option(self,
                   cfg: configparser.ConfigParser,
                   section: str,
                   option: str,
                   default_value = None,
                   global_option = None,
                   allow_empty: bool = True,
                   ):
        """
        获取配置
        :param cfg: 配置对象
        :param section: 配置片段名
        :param option:  可选项名
        :param default_value: 默认值
        :param global_option: 全局参数
        :param allow_empty:是否允许为
        :return: 返回读取的值或默认值
        """
        if cfg.has_option(section, option):
            value = cfg.get(section, option)
            if global_option and not value:
                value = cfg.get("global", global_option)
            return default_value if not allow_empty and value == "" else value
        if global_option:
            value = cfg.get("global", global_option)
            return default_value if not allow_empty and value == "" else value
        return default_value

    def basic_token(self, username: str, password: str) -> str:
        """
        转换成 Basic token的样式 -->: Authorization: Basic base64encode(username:password)
        :param username: 用户名
        :param password: 密码
        :return: 返回 Basic token
        """
        return f"Basic {self.str_to_base64(f'{username}:{password}')}"

    def gzip_file(self, src: str = None, dest_name: str = None, dest_dir: str = None, gzip_level=9):
        """
        对文件压缩
        :param src: 文件地址
        :param dest_dir: 目标目录
        :param gzip_level: 压缩等级
        :return: 返回压缩后的字节流
        """
        dest_dir = self.get_parentdir(src) if dest_dir is None else dest_dir
        # 使用 gzip 压缩文件
        with open(src, "rb") as f_in:
            filename = self.get_filename(src) if dest_name is None else dest_name
            new_filename = f"{filename}.gz"
            output_file = f"{dest_dir}/{new_filename}"
            with gzip.open(output_file, "wb", compresslevel=gzip_level) as f_out:
                shutil.copyfileobj(f_in, f_out)
            return output_file

    def ungzip_file(self, src: str = None, dest_dir: str = None, gzip_level=9):
        """
        对文件解压缩
        :param src: 文件地址
        :param dest_dir: 目标目录
        :param gzip_level: 压缩等级
        :return: 返回压缩后的字节流
        """
        if os.path.exists(src):
            dest_dir = self.get_parentdir(src) if dest_dir is None else dest_dir
            with gzip.open(src, "rb", compresslevel=gzip_level) as f_in:
                filename = self.get_filename(src)
                dest = f'{dest_dir}/{filename.replace(".gz", "")}'
                self.createIfNotExist(dest_dir, dir=True)
                with open(dest, "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out)
                return dest

    def gzip(self, filepath: str = None, data: str = None, gzip_level=9):
        """
        gzip压缩数据
        :param filepath: 文件地址
        :param gzip_level: 压缩等级
        :return: 返回压缩后的字节流
        """
        if data is None and filepath is None:
            raise Exception("数据或文件不能全都空")
        gzip_io = io.BytesIO()
        try:
            if filepath is not None:
                with open(filepath, "rb+") as f_in:
                    shutil.copyfileobj(f_in, gzip_io)
                return gzip_io
            else:
                with gzip.GzipFile(
                        fileobj=gzip_io, mode="wb", compresslevel=gzip_level
                ) as gw:
                    gw.write(data.encode("utf-8"))
                return gzip_io
        finally:
            gzip_io.seek(0)

    def itr_symbol(self, symbol: str = '-', count: int = 150) -> str:
        """
        迭代符号
        :param symbol: 符号，默认 -
        :param count: 数量，默认150
        :return: 返回字符
        """
        return f"\n{''.join([symbol for i in range(count)])}\n"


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


class DatePreprocessor:
    """
    时间预处理
    """

    def process(self, date_str: str):
        """
        解析多种格式的日期字符串，返回统一的datetime格式
        """
        # 预处理：清理空格并识别AM/PM标记
        date_str = date_str.strip()

        # 识别中英文的AM/PM标记
        am_pm = None
        am_pm_indicators = {
            "AM": "AM",
            "PM": "PM",
            "am": "AM",
            "pm": "PM",
            "上午": "AM",
            "下午": "PM",
        }

        # 检查并移除AM/PM标记
        for indicator, value in am_pm_indicators.items():
            if indicator in date_str:
                am_pm = value
                date_str = date_str.replace(indicator, "").strip()
                break

        # 分割日期和时间部分
        if " " in date_str:
            date_part, time_part = date_str.split(" ", 1)
        else:
            date_part, time_part = date_str, ""
        # 解析日期部分
        year, month, day = self.__parse_date_part__(date_part)
        # 解析时间部分
        hour, minute, second = self.__parse_time_part__(time_part, am_pm)
        return f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:{minute:02d}:{second:02d}"

    def __parse_date_part__(self, date_str):
        """解析日期部分"""
        # 识别分隔符
        if "-" in date_str:
            parts = date_str.split("-")
        elif "/" in date_str:
            parts = date_str.split("/")
        elif "." in date_str:
            parts = date_str.split(".")
        else:
            raise ValueError(f"无法识别的日期格式: {date_str}")

        # 根据数字长度判断格式
        if len(parts) != 3:
            raise ValueError(f"日期格式错误: {date_str}")

        # 判断年份是2位还是4位
        year_str = parts[0]
        if len(year_str) == 2:
            # 2位年份，假设是20xx
            year = int(year_str) + 2000
            # 月-日-年 格式
            if len(parts[2]) == 4:  # 日-月-年格式，如 "30-09-2025"
                day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
            else:  # 年-月-日 格式
                month, day = int(parts[1]), int(parts[2])
        else:
            year = int(year_str)
            # 判断是 年-月-日 还是 月-日-年 格式
            if len(parts[2]) == 4:  # 月-日-年格式，如 "9/30/2025"
                month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
            else:  # 年-月-日 格式
                month, day = int(parts[1]), int(parts[2])

        return year, month, day

    def __parse_time_part__(self, time_str, am_pm):
        """解析时间部分"""
        if not time_str:
            return 0, 0, 0

        # 分割时间
        time_parts = time_str.split(":")
        if len(time_parts) < 2:
            return 0, 0, 0

        hour = int(time_parts[0])
        minute = int(time_parts[1])
        second = int(time_parts[2]) if len(time_parts) > 2 else 0

        # 处理AM/PM
        if am_pm:
            if am_pm == "PM" and hour < 12:
                hour += 12
            elif am_pm == "AM" and hour == 12:
                hour = 0

        return hour, minute, second


date_preprocessor = DatePreprocessor()


@singleton
class DateUtils:
    Ymd = "%Y-%m-%d"
    """
    日期：yyyy-MM-dd
    """
    YmdHM = "%Y-%m-%d %H:%M:%S"
    """
    日期：yyyy-MM-dd HH:mm
    """
    YmdHMS = "%Y-%m-%d %H:%M:%S"
    """
    日期：yyyy-MM-dd HH:mm:ss
    """
    YmdHMSF = "%Y-%m-%d %H:%M:%S.%f"
    """
    日期：yyyy-MM-dd HH:mm:ss.SSS
    """
    YmdHM_UTC = "%Y-%m-%dT%H:%MZ"
    """
    UTC日期：yyyy-MM-ddTHH:mmZ
    """
    YmdHMS_UTC = "%Y-%m-%dT%H:%M:%SZ"
    """
    UTC日期：yyyy-MM-ddTHH:mm:ssZ
    """
    YmdHMS_S_UTC = "%Y-%m-%dT%H:%M:%S.%fZ"
    """
    UTC日期：yyyy-MM-ddTHH:mm:ss.SZ
    """

    def __init__(self):
        """
        日期格式化工具
        """
        pass

    def now(self) -> float:
        """获取当前时间的时间戳"""
        return datetime.datetime.now().timestamp()

    def diff(self, time: float | int) -> float:
        """获取当前时间的时间戳"""
        return self.now() - time

    def fmts(self, date: datetime.datetime | float | int) -> str:
        return self.fmt(date, self.YmdHMSF, None)

    def fmt(
            self,
            date: datetime.datetime | float | int,
            pattern=YmdHMS,
            tz: str | datetime.tzinfo = None,
    ) -> str:
        """
        格式化时间，默认为：yyyy-MM-dd HH:mm:ss
        :param date: 时间
        :param pattern: 格式
        :param tz: 时区
        """
        if isinstance(date, int):
            date = float(date)
        if isinstance(date, float):
            date = datetime.datetime.fromtimestamp(date)
        if tz:
            date.astimezone(tz=tz)
        return date.strftime(pattern)

    def fmtnow(self) -> str:
        """
        格式化当前时间，默认：yyyy-MM-dd HH:mm:ss
        """
        return self.fmt(datetime.datetime.now())

    def fmtdate(self, date: datetime.datetime | float | int) -> str:
        """
        格式化日期: yyyy-MM-dd
        :param date: 时间
        """
        return self.fmt(date=date, pattern=self.Ymd)

    def fmtdatenow(self) -> str:
        """
        格式化当前日期: yyyy-MM-dd
        """
        return self.fmtdate(date=datetime.datetime.now())

    def fmtutc(self, date: datetime.datetime | float | int, pattern=YmdHMS_UTC) -> str:
        """
        格式化日期: yyyy-MM-dd HH:mm:ss
        :param date: 时间
        :param pattern: 格式，默认：yyyy-MM-ddTHH:mm:ssZ
        """
        if isinstance(date, int):
            date = float(date)
        if isinstance(date, float):
            date = datetime.datetime.fromtimestamp(date)
        return date.astimezone(datetime.UTC).strftime(pattern)

    def fmtutcnow(self) -> str:
        """
        格式化日期: yyyy-MM-dd HH:mm:ss
        """
        return self.fmtutc(date=datetime.datetime.now())

    def preprocess_date(self, date: str) -> str:
        """
        预处理日期 -> yyyy-MM-dd HH:mm:ss
        :param date: 日期
        [
                "2025-9-30 14:12:46PM",
                "2025-09-30 14:12:46",
                "25/10/9 9:07:16上午",
                "25/10/9 13:26:44下午",
                "2023/12/25 11:59:59 PM",
                "2025-9-30 14:12:46",
                "9/30/2025 2:12:46 AM",
                "9/30/2025 2:12:46 PM",
                "30-09-2025 14:12:46",
                "2025.09.30 14:12:46",
        ]
        :return: yyyy-MM-dd HH:mm:ss
        """
        return date_preprocessor.process(date)

    def parse2(self, date: str) -> datetime.datetime:
        """
        解析时间
        :param date: 时间字符串
        """
        new_date = self.preprocess_date(date)
        return self.parse(new_date, self.YmdHMS)

    def parse(self, date: str, pattern=YmdHMS) -> datetime.datetime:
        """
        解析时间
        :param date: 时间字符串
        :param pattern: 格式，默认：yyyy-MM-dd HH:mm:ss
        """
        return datetime.datetime.strptime(date, pattern)

    def parsedate(self, date: str) -> datetime.datetime:
        """
        解析日期
        :param date: 日期字符串
        """
        return self.parse(date=date, pattern=self.Ymd)

    def parseutc(self, date: str, pattern=YmdHMS_UTC) -> datetime.datetime:
        """
        解析UTC时间
        :param date: 日期字符串
        """
        return self.parse(date=date, pattern=pattern)

    def parseToLong(self, date: str, pattern=YmdHMS) -> int:
        """
        解析时间
        :param date: 时间字符串
        :param pattern: 格式，默认：yyyy-MM-dd HH:mm:ss
        """
        return int(datetime.datetime.strptime(date, pattern).timestamp() * 1000)

    def parse_cn(self, time_str: str, pattern: str = None):
        """
        解析中文时间
        :param time_str: 时间格式
        :param pattern: yy-MM-dd HH:mm:ss
        :return: 返回解析的时间
        """
        is_pm = "下午" in time_str or "PM" in time_str
        time_str = (
            time_str.replace("上午", "")
            .replace("AM", "")
            .replace("下午", "")
            .replace("PM", "")
        )
        if len(time_str) == 0:
            return None
        if pattern is None:
            arr1 = time_str.split(" ")[0].split("/")
            pattern = "%y" if len(arr1[0]) == 2 else "%Y"
            pattern = pattern + ("/%M" if len(arr1[1]) == 2 else "/%m")
            pattern = pattern + "/%d"
            if len(time_str.split(" ")) >= 2:
                pattern = pattern + " %H:%M:%S"
        # 解析时间, '%Y/%m/%d %H:%M:%S'  '%y/%m/%d %H:%M:%S'
        dt = datetime.datetime.strptime(time_str, pattern)
        if is_pm:
            dt = dt.replace(hour=dt.hour + 12) if dt.hour < 12 else dt
        return dt

    def get_specific_day(self, year=None, month=None, day=None):
        """
        获取具体时间
        :param year: 年
        :param month: 月
        :param day: 天
        :returns 返回时间戳
        """
        return self.get_specific_time(year=year, month=month, day=day, hour=0, minute=0, second=0, microsecond=0)

    def get_specific_time(self,
                          year=None,
                          month=None,
                          day=None,
                          hour=None,
                          minute=None,
                          second=None,
                          microsecond=None,
                          ):
        """
        获取具体时间
        :param year: 年
        :param month: 月
        :param day: 天
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param microsecond: 毫秒
        :returns 返回时间戳
        """
        t1 = datetime.datetime.now()
        t2 = t1.replace(
            year=year if year is not None else t1.year,
            month=month if month is not None else t1.month,
            day=day if day is not None else t1.day,
            hour=hour if hour is not None else t1.hour,
            minute=minute if minute is not None else t1.minute,
            second=second if second is not None else t1.second,
            microsecond=microsecond if microsecond is not None else t1.microsecond,
        )
        return t2.timestamp()

    def get_yesterday(self, hour=None, minute=None, second=None, microsecond=None):
        """
        获取昨天的时间
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param microsecond: 毫秒
        :returns 返回时间戳
        """
        return self.get_after(days=-1, hour=hour, minute=minute, second=second, microsecond=microsecond)

    def get_tomorrow(self, hour=None, minute=None, second=None, microsecond=None):
        """
        获取明天的时间
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param microsecond: 毫秒
        :returns 返回时间戳
        """
        return self.get_after(days=1, hour=hour, minute=minute, second=second, microsecond=microsecond)

    def get_after(self, days=None, hour=None, minute=None, second=None, microsecond=None):
        """
        获取某个天数后的时间
        :param days: 天，如3天前就是days=-3，3天后就是days=3
        :param hour: 时
        :param minute: 分
        :param second: 秒
        :param microsecond: 毫秒
        :returns 返回时间戳
        """
        t1 = datetime.datetime.now() + datetime.timedelta(days=days)
        t2 = t1.replace(
            hour=hour if hour is not None else t1.hour,
            minute=minute if minute is not None else t1.minute,
            second=second if second is not None else t1.second,
            microsecond=microsecond if microsecond is not None else t1.microsecond,
        )
        return t2.timestamp()


dateutils = DateUtils()
"""
日期格式化的工具
"""


# 自定义 JSON 编码器处理 datetime 类型的对象
class JsonEncoder(json.JSONEncoder):
    def __init__(self,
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
        super().__init__(skipkeys=skipkeys,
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
        try:
            return json.JSONEncoder.default(self, obj)
        except TypeError as e:
            print(f"json序列化错误: {obj}", e)
            raise e

    @staticmethod
    def dumps(obj,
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
        return json.dumps(obj,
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
    def dumps2(obj,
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
        return JsonEncoder.dumps(obj,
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
    def load(file: str, mode="r", encoding="UTF-8", remove_comments: bool = False):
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
            elif not in_string and i + 1 < n and json_str[i: i + 2] == "//":
                # 找到行尾
                while i < n and json_str[i] != "\n":
                    i += 1
                # 保留换行符
                if i < n and json_str[i] == "\n":
                    result.append("\n")
            elif not in_string and i + 1 < n and json_str[i: i + 2] == "/*":
                # 找到注释结束
                while i + 1 < n and json_str[i: i + 2] != "*/":
                    i += 1
                i += 2  # 跳过 '*/'
                continue
            else:
                result.append(char)

            i += 1

        return "".join(result)
