import json
import os.path
from configparser import ConfigParser

import requests
from typing_extensions import override

from src.pylib import (
    get_logger,
    utils,
    looper,
    TimeUnit,
    JsonEncoder,
    file_listen,
    FileEventHandler,
)

log = get_logger()

cfg_path = f"{os.getcwd()}/conf.ini"
if os.path.exists(f"{os.getcwd()}/conf-dev.ini"):
    cfg_path = f"{os.getcwd()}/conf-dev.ini"
if not os.path.exists(cfg_path):
    log.warning("缺少 conf.ini 配置文件")
    raise Exception("缺少 conf.ini 配置文件")

#  实例化configParser对象
cfg = ConfigParser()
cfg.read(cfg_path, encoding="utf-8")


def get_conf(section: str, option: str, global_option: str = None, default_value=None):
    value = None
    if cfg.has_section(section) and cfg.has_option(section, option):
        value = cfg.get(section=section, option=option, raw=True)
    if global_option is not None and (value is None or value == ""):
        if cfg.has_section("global") and cfg.has_option("global", global_option):
            value = cfg.get(section="global", option=global_option, raw=True)
    return value if value is not None else default_value


logLevel = get_conf(section="config", option="logLevel")
url = get_conf(section="config", option="url")
username = get_conf(section="config", option="username")
password = get_conf(section="config", option="password")
listenDir = get_conf(section="config", option="listenDir")
types = get_conf(section="config", option="types").split(",")
multiLevel = get_conf(section="config", option="multiLevel").lower() == "true"
delay = float(get_conf(section="config", option="delay"))
interval = int(get_conf(section="config", option="interval", default_value="5"))
log.info(
    f"\nurl: {url}"
    f"\nlogLevel: {logLevel}"
    f"\nusername: {username}"
    f"\npassword: {password}"
    f"\nlistenDir: {listenDir}"
    f"\nmultiLevel: {multiLevel}"
    f"\ndelay: {delay}s"
    f"\ninterval: {interval}"
)

log.setLevel(logLevel.upper())


# 文件监听
class SimpleHandler(FileEventHandler):

    timers = {}

    @override
    def process(self, path: str):
        try:
            fname = utils.get_filename(path)
            if fname.startswith("~$") or fname.endswith(".del"):
                return  # 忽略 ~$ 开头的文件，可能是正在编辑中的文件

            break_now = True
            for ext in types:
                if path.endswith(ext):
                    break_now = False
                    break
            if break_now:
                return  # 不支持的类型，直接返回

            if path in self.timers:
                self.timers[path].cancel()
                del self.timers[path]

            # 延迟执行
            def run():
                move_flag = False
                try:
                    if not os.path.exists(path):
                        return  # 不存在，忽略

                    parent_dir_name = utils.get_filename(utils.get_parentdir(path))

                    log.debug(f"{path}, size: {os.path.getsize(path)}")
                    if os.path.getsize(path) > 10:
                        # 测试
                        filename: str = utils.get_filename(path)
                        # 构造 multipart/form-data 请求
                        files = []
                        for i, file_path in enumerate([path]):
                            # 添加多个文件
                            files.append(("files",(f"{utils.get_filename(file_path)}", open(file_path, "rb"))))
                        # Authorization: Basic base64encode(username:password)
                        resp = requests.post(
                            url,
                            headers={
                                "token": f"Basic {utils.str_to_base64(f'{username}:{password}')}",
                            },
                            files=files,
                            data={
                                "json_data": JsonEncoder.dumps2(
                                    {
                                        "filename": filename,
                                        "parentDir": parent_dir_name,
                                    }
                                ),
                            },
                        )
                        if int(resp.status_code / 200) == 1:
                            result = json.loads(resp.content.decode("UTF-8"))
                            log.info(f"请求结果 -> ok, content: {result}")
                            if result["success"]:
                                move_flag = True
                            else:
                                utils.move_file(path, f"{path}__fail")
                        else:
                            log.warning(
                                f"请求失败: {resp.reason}, file: {path}, content: {resp.content}"
                            )
                except Exception as e:
                    log.exception("处理文件报错", e)
                finally:
                    try:
                        if move_flag:
                            move(path)  # 移动文件
                    except Exception as e:
                        log.exception(f"{path} 移动文件失败", e)
                        utils.writefile(filename=f"{path}.del", data=f"{path}")

                    if path in self.timers:
                        self.timers[path].cancel()
                        del self.timers[path]

            # 延迟2秒读取文件
            self.timers[path] = looper.executor.schedule(
                command=run, delay=delay, unit=TimeUnit.SECONDS
            )
        except Exception as e:
            log.exception(f"on_created error --->\n", e)

    def on_created(self, event):
        try:
            path = event.src_path.replace("\\", "/")
            log.debug(f"File created: {path}, size: {os.path.getsize(path)}")
            self.process(path)
        except Exception as e:
            log.exception(f"on_created error --->\n", e)
        ...


def move(path: str):
    dir = listenDir.replace("\\", "/").replace("//", "/")
    dest = f'{dir}__备份_勿删/{path.replace(dir, "")}'
    log.info(f"move [{path}] -> {dest}")
    utils.move_file(path, dest)
    utils.delete_file(f"{path}.del")
    log.info(f"移动已上传的文件: {path}")
    ...


if __name__ == "__main__":

    file_listen.start(
        listenDir=listenDir,
        handler=SimpleHandler(),
        interval=interval,
        multiLevel=multiLevel,
    )

    pass
