import gzip
import hashlib
import io
import json
import os
import shutil
import tempfile
import zipfile
from inspect import isfunction
from typing import Any

B = (1, "B")
KB = (1024 * B[0], "KB")
MB = (1024 * KB[0], "MB")
GB = (1024 * MB[0], "GB")
TB = (1024 * GB[0], "TB")
PB = (1024 * TB[0], "PB")
UNITS = [B, KB, MB, GB, TB, PB]


def get_size(path: str, multi_level=True):
    """
    获取文件大小
    :param path: 路径
    :param multi_level: 如果是目录，是否递归所有文件
    :return: 返回文件大小
    """
    if os.path.exists(path):
        if os.path.isdir(path):
            files = list_files(path, multi_level=multi_level, only_file=True)
            size = 0
            for f in files:
                size = size + os.path.getsize(f)
            return size
        else:
            return os.path.getsize(path)
    return 0


def split_size(path: str, multi_level=True):
    """
    格式化文件大小
    :param path: 路徑
    :param multi_level: 如果是目录，是否递归多层级
    :return: 返回文件大小的长度数组
    """
    size = get_size(path, multi_level)
    units = UNITS[:]
    units.reverse()

    available = size
    arr = []
    for u in units:
        u_size = u[0]
        if available > u_size:
            v = int(available / u_size)
            available = available % u_size
            arr.append([v, u[1]])
    return arr


def fmt_size(size: int, ndigits=3):
    """
    格式化文件大小
    :param size: 大小
    :param ndigits: 保留的小数位
    :return: 返回格式化的大小
    """
    units = UNITS[:]
    units.reverse()

    available = size
    for u in units:
        if available > u[0]:
            return f"{round(available / u[0], ndigits)}{u[1]}"
    return ""


def md5_file(file: str):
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


def decode(data: bytes, encoding: str = "utf-8", strip=False):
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


def exist(path: str):
    return path is not None and os.path.exists(path)


def isfile(path: str):
    return path is not None and os.path.isfile(path)


def isdir(path: str):
    return path is not None and os.path.isdir(path)


def filepath(path: str, ifNone: str = ""):
    """
    格式化文件路径
    """
    if path is None:
        return ifNone
    return path.replace("\\", "/").replace("//", "/").replace("/./", "/")


def get_filename(path: str, trim_suffix: bool = False):
    """
    获取文件名
    """
    if path is None:
        return ""
    path = filepath(path)
    name = path[max(path.rfind("/") + 1, 0) :]
    if trim_suffix and "." in name:
        return name[0 : name.rindex(".")]
    return name


def get_parentdir(path: str):
    """
    获取父目录
    """
    if path is None:
        return ""
    path = filepath(path)
    return path[: max(path.rfind("/"), 0)]


def get_tmpdir():
    """
    获取临时目录
    """
    return tempfile.gettempdir()


def delete_if_empty(path: str | list):
    """
    删除文件或目录
    """
    if isinstance(path, list):
        for file in path:
            delete_if_empty(file)
        return
    if os.path.isdir(path):
        if len(os.listdir(path)) > 0:
            return
        delete(path)


def delete(path: str | list):
    """
    删除文件或目录
    """
    if path is None:
        return
    if isinstance(path, list):
        for file in path:
            delete(file)
    if os.path.isdir(path):
        subfiles = list_files(path, multi_level=False, only_file=False)
        for subfile in subfiles:
            delete(subfile)
        os.removedirs(path)
    else:
        if os.path.exists(path):
            os.remove(path=path)


def get_suffix(path: str, seperator="."):
    """
    获取文件后缀
    :param path: 文件路径
    :param seperator: 后缀分隔符
    :return:
    """
    if path is None:
        return None
    name = get_filename(path)
    return name[name.rindex(seperator) :] if name.rindex(seperator) >= 0 else None


def mkdirs(path: str):
    """
    创建目录
    """
    return create_if_not_exist(path, True)


def newfile(path: str):
    """
    创建文件
    """
    return create_if_not_exist(path, False)


def create_if_not_exist(path: str, dir=False):
    """
    创建文件或目录，如果不存在，就创建
    """
    path = filepath(path)
    if os.path.exists(path):
        return path
    elif dir:
        os.makedirs(path)
    else:
        path = filepath(path)
        if path.rfind("/") > 0:
            parent_dir = path[0 : path.rfind("/")]
            if not os.path.exists(parent_dir):
                os.makedirs(parent_dir)
    if not dir:
        with open(path, "w") as f:
            pass
    return path


def list_dirs(dir: str, multi_level: bool = False) -> list[str]:
    """
    列出所有的目录
    :param dir: 目录
    :param multi_level: 多层级
    :return: 返回列出的目录
    """
    return list_files(dir=dir, multi_level=multi_level, only_dir=True)

def list_files(dir: str, multi_level: bool = False, only_file: bool = False, only_dir: bool = False) -> list[str]:
    """
    列出全部的子文件或目录
    :param dir: 目录
    :param multi_level: 多层级
    :param only_file: 仅文件
    :param only_dir: 仅目录
    :return: 返回列出的子文件
    """
    if only_file and only_dir: raise Exception("only_file 和 only_dir 只能有一个是 true")
    if not os.path.isdir(dir):
        return []
    dir = filepath(dir)
    sub_files = []
    for file in [f"{dir}/{name}" for name in os.listdir(dir)]:
        if only_file and os.path.isfile(file):
            sub_files.append(file)
        elif only_dir and os.path.isdir(file):
            sub_files.append(file)
        elif not only_file and not only_dir:
            sub_files.append(file)
        if multi_level and os.path.isdir(file):
            sub_files.extend(list_files(dir=file, multi_level=multi_level))
    return [sf.replace("\\", "/").replace("//", "/") for sf in sub_files]


def open_utf8(
    file: str, auto_create: bool = False, mode="a+", encoding="utf-8", newline="\n"
):
    """
    打开文件
    :param file: 文件
    :return: 返回文件流
    """
    if auto_create:
        create_if_not_exist(file)
    return open(file=file, mode=mode, encoding=encoding, newline=newline)


def write_file(filename: str, data, mode=None, encoding="utf-8", newline="\n"):
    """
    写入文件
    :param filename: 文件
    :param data:  文件
    :param mode:  模式 r、w、x、a、b、t、+
    :param encoding: 编码格式
    """
    newfile(filename)
    if isinstance(data, str):
        mode = ("w" if isinstance(data, str) else "w+") if mode is None else mode
        with open(filename, mode=mode, encoding=encoding, newline=newline) as f:
            f.write(data)
            f.flush()
    else:
        with open(filename, mode="w+b") as f:
            f.write(data)
            f.flush()


def read_file(path: str, mode="rb+", encoding=None):
    """
    读取文件
    :param path: 文件路径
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
    if not exist(path):
        raise Exception(f"文件不存在: {path}")
    with open(path, mode=mode, encoding=encoding) as f:
        return f.read()


def read_as_encode(path: str, encoding="utf-8") -> str:
    """
    读取文件
    :param path: 文件路径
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
    data = read_file(path=path)
    return decode(data, encoding=encoding)


def read_as_utf8(path: str) -> str:
    """读取文件"""
    return read_as_encode(path=path, encoding="utf-8")


def read_as_json(filename: str, encoding="utf-8") -> Any:
    """读取文件为json"""
    return json.loads(read_as_encode(path=filename, encoding=encoding))


def read_lines(path: str, encoding="utf-8", strip=False) -> list[str]:
    """
    读取文件行
    :param path: 文件路径
    :param encoding: 编码格式
    :param strip: 是否移除换行符
    :param handle: 处理函数，如果有则不返回读取的行
    :return: 返回读取的行
    """
    lines: list[str] = []

    def handle(line: str, line_number: int):
        lines.append(line)

    read_lines_handle(path, handle, encoding, strip)
    return lines


def read_lines_handle(path: str, handle, encoding="utf-8", strip=False):
    """
    读取文件行
    :param path: 文件路径
    :param encoding: 编码格式
    :param strip: 是否移除换行符
    :param handle: 处理函数，handle(line: str, line_number: int)
    :return: 返回读取的行
    """
    if not exist(path):
        raise IOError(f"文件不存在: {path}")
    if not isfunction(handle):
        raise BaseException("handle必须是函数，不支持其他类型")
    with open(path, mode="rb+") as f:
        line_number = 0
        while True:
            line = f.readline()
            if line is None or len(line) == 0:
                break
            line_str = (line.strip() if strip else line).decode(encoding)
            line_number += 1
            handle(line_str, line_number)
    pass


def copy(src: str, dest: str):
    """
    拷贝文件或目录
    """
    if os.path.exists(src):
        if os.path.isdir(src):
            shutil.copytree(src, dest, dirs_exist_ok=os.path.exists(dest))
        else:
            mkdirs(get_parentdir(dest))
            shutil.copy2(src, dest)


def move(src: str, dest: str):
    """
    拷贝文件或目录
    """
    if os.path.exists(src):
        if os.path.isdir(src):
            shutil.copytree(src, dest, dirs_exist_ok=os.path.exists(dest))
        else:
            mkdirs(get_parentdir(dest))
            shutil.move(src, dest)


def split_file(
    path: str,
    encoding="utf-8",
    max_size: int = 100 * (1024 << 10),
    dest_dir: str = None,
    newline="\n",
):
    """
    文件分隔板
    :param path: 文件全路径
    :param encoding: 文件编码
    :param max_size: 最大长度
    :param dest_dir: 目标目录
    :return: 返回分割的文件地址
    """
    if os.path.exists(path) and os.path.getsize(path) > max_size:
        dest_dir = os.path.dirname(path) if dest_dir is None else dest_dir
        out_files = []
        with open(path, mode="r+", encoding=encoding) as fr:
            fw = None
            index = 1
            while True:
                line = fr.readline()
                if line is None or line == "" or len(line) == 0:
                    break
                if fw is None:
                    filename = get_filename(path)
                    suffix = get_suffix(filename)
                    line_file = (
                        f"{dest_dir}/{filename.replace(suffix, '')}__{index}{suffix}"
                    )
                    index = index + 1
                    out_files.append(line_file)
                    newfile(line_file)
                    fw = open(line_file, mode="w+", encoding=encoding, newline=newline)
                fw.write(line)
                fw.flush()
                if os.path.getsize(fw.name) >= max_size:
                    fw.close()
                    fw = None
        if fw is not None:
            fw.close()
        return out_files
    return []


def gzip_file(
    src: str = None, dest_name: str = None, dest_dir: str = None, gzip_level=9
):
    """
    对文件压缩
    :param src: 文件地址
    :param dest_dir: 目标目录
    :param gzip_level: 压缩等级
    :return: 返回压缩后的字节流
    """
    dest_dir = get_parentdir(src) if dest_dir is None else dest_dir
    # 使用 gzip 压缩文件
    with open(src, "rb") as f_in:
        filename = get_filename(src) if dest_name is None else dest_name
        new_filename = f"{filename}.gz"
        output_file = newfile(f"{dest_dir}/{new_filename}")
        with gzip.open(output_file, "wb", compresslevel=gzip_level) as f_out:
            shutil.copyfileobj(f_in, f_out)
        return output_file


def ungzip_file(src: str = None, dest_dir: str = None, gzip_level=9):
    """
    对文件解压缩
    :param src: 文件地址
    :param dest_dir: 目标目录
    :param gzip_level: 压缩等级
    :return: 返回压缩后的字节流
    """
    if not os.path.exists(src):
        raise Exception(f"{src} 文件不存在")
    dest_dir = get_parentdir(src) if dest_dir is None else dest_dir
    with gzip.open(src, "rb", compresslevel=gzip_level) as f_in:
        filename = get_filename(src)
        dest = newfile(f'{dest_dir}/{filename.replace(".gz", "")}')
        with open(dest, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
        return dest


def gzip(path: str = None, data: str = None, gzip_level=9):
    """
    gzip压缩数据
    :param path: 文件地址
    :param gzip_level: 压缩等级
    :return: 返回压缩后的字节流
    """
    if data is None and path is None:
        raise Exception("数据或文件不能全都空")
    gzip_io = io.BytesIO()
    try:
        if path is not None:
            with open(path, "rb+") as f_in:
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


def zip(path: str, zip_name: str = None):
    """
    压缩文件或目录
    :param path: 文件或目录的地址
    :param zip_name: 被压缩的文件名 xxx.zip
    :return: 返回压缩后的文件
    """
    if os.path.isfile(path):
        suffix = get_suffix(path)
        zip_name = (
            filepath(
                f"{get_parentdir(path)}/{get_filename(path).replace(suffix, '.zip')}"
            )
            if zip_name is None
            else zip_name
        )
        with zipfile.ZipFile(zip_name, "w") as zipf:
            zipf.write(path)
            return zip_name
    else:
        zip_name = newfile(
            filepath(f"{get_parentdir(path)}/{get_filename(path)}.zip")
            if zip_name is None
            else zip_name
        )
        with zipfile.ZipFile(zip_name, "w", zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(path):
                for file in files:
                    file_path = os.path.join(root, file)
                    # 在zip文件中保持相对路径
                    arcname = os.path.relpath(file_path, os.path.dirname(path))
                    zipf.write(file_path, arcname)
        return zip_name


def unzip(path: str, new_path: str = None):
    if not os.path.isfile(path):
        raise Exception(f"压缩包不存在: {path}")
    new_path = f"{mkdirs(get_parentdir(path))}" if new_path is None else new_path
    with zipfile.ZipFile(path, "r") as zipf:
        zipf.extractall(new_path)
        return new_path
