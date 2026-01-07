import time

import looper.looper
import requests

from src.pylib import logger, utils, IO, JsonEncoder, looper

log = logger.get_logger()


def unwrap_result(resp: requests.Response):
    if int(resp.status_code / 200) == 1:
        content = resp.content.decode("utf-8")
        log.info(f"{resp.status_code} =>: {content}")
        result = JsonEncoder.loads(content)
        return result
        # if result['success']:
        #     return result
        # raise Exception(result['msg'])
    raise Exception(f"请求失败：{resp.status_code}, {resp.content.decode("utf-8")}")


def send(report: object, idx = ''):
    try:
        log.info(f"{idx} 开始发送请求... ")
        result = unwrap_result(
            requests.post(
                "http://192.168.1.204/support/api/thirdparty/ubreath/reportTest",
                json=report,
            )
        )
        log.info(f"{idx} 请求结果: {JsonEncoder.dumps2(result)}")
    except Exception as e:
        log.warning(f"[{idx}] 报错: {e}")
    pass


def test():
    # file = 'E:/.tmp/__Download/ubreath/ubreath_20260106.log'
    file = './data/ubreath_20260106.log'
    lines = IO.read_lines(file)
    idx = 0
    for line in lines:
        data = line.split(" -->: ")[1]
        report = JsonEncoder.loads(data)
        looper.executor.execute(command=lambda: send(report, f'{idx}'))
        # looper.start_thread(target=lambda: send(report, f'{idx}'))
        idx = idx + 1
    pass


if __name__ == '__main__':

    test()

    time.sleep(10)


    pass
