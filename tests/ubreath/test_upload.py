import time

import looper.looper
import requests

from src.pylib import logger, IO, JsonEncoder, looper

log = logger.get_logger()


def unwrap_result(resp: requests.Response, tag=""):
    if int(resp.status_code / 200) == 1:
        content = resp.content.decode("utf-8")
        log.info(f"{tag} {resp.status_code} =>: {content}")
        result = JsonEncoder.loads(content)
        return result
        # if result['success']:
        #     return result
        # raise Exception(result['msg'])
    raise Exception(f"请求失败：{resp.status_code}, {resp.content.decode("utf-8")}")


def send(report: object, tag="", host: str = "192.168.1.204"):
    try:
        log.info(f"{tag} 开始发送请求... ")
        result = unwrap_result(requests.post(f"http://{host}/support/api/thirdparty/ubreath/reportTest", json=report), tag)
        log.info(f"{tag} 请求结果: {JsonEncoder.dumps2(result)}")
    except Exception as e:
        log.warning(f"[{tag}] 报错: {e}")
    pass


def test():
    # file = 'E:/.tmp/__Download/ubreath/ubreath_20260106.log'
    file = "./data/ubreath_20260106.log"
    lines = IO.read_lines(file)
    idx = 0
    for line in lines:
        data = line.split(" -->: ")[1]
        report = JsonEncoder.loads(data)
        looper.executor.execute(
            command=lambda *args, **kwargs: send(report, *args, **kwargs), tag=f"{idx}"
        )
        idx = idx + 1
    pass


def test2():
    filepath = "./data/ubreath江名玺.log"
    host = "pr.sensecho.com"
    lines = IO.read_lines(filepath)
    for line in lines:
        if len(line.strip()) <= 0: continue
        data = line.split(" -->: ")[1]
        report = JsonEncoder.loads(data)
        report_info = report['report_object']['report_info']
        if 'number' not in report_info or report_info['number'] == "":
            report_info['number'] = report_info['hospital_number']
        send(report, host=host)
    pass


if __name__ == "__main__":

    # test()
    test2()

    time.sleep(10)

    pass
