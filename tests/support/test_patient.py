
import random
from datetime import datetime, timedelta

import requests

from src.pylib import logger, excel, IO, JsonEncoder, dateutils

log = logger.get_logger()



def generate_datetimes(
    date_start: str,
    date_end: str,
    num_points: int,
    time_start: str,
    time_end: str,
    seed: int = None
):
    """
    在给定的日期范围内，每天的时间窗口内生成均匀分布的随机时间点。

    参数:
        date_start (str): 开始日期，格式 'YYYY-MM-DD'
        date_end (str): 结束日期，格式 'YYYY-MM-DD'
        num_points (int): 需要生成的随机时间点个数
        time_start (str): 每天的开始时间，格式 'HH:MM'
        time_end (str): 每天的结束时间，格式 'HH:MM'
        seed (int, optional): 随机数种子，用于复现结果

    返回:
        list[datetime]: 随机时间点列表（按时间顺序排序）
    """
    # 设置随机种子
    if seed is not None:
        random.seed(seed)

    # 解析日期和时间
    start_date = datetime.strptime(date_start, "%Y-%m-%d").date()
    end_date = datetime.strptime(date_end, "%Y-%m-%d").date()
    start_time = datetime.strptime(time_start, "%H:%M").time()
    end_time = datetime.strptime(time_end, "%H:%M").time()

    # 检查时间范围的有效性
    if start_time >= end_time:
        raise ValueError("结束时间必须晚于开始时间")
    if start_date > end_date:
        raise ValueError("结束日期必须晚于或等于开始日期")

    # 每天的有效时长（秒）
    daily_seconds = (datetime.combine(start_date, end_time) -
                     datetime.combine(start_date, start_time)).total_seconds()

    # 总天数（包含起始和结束日）
    total_days = (end_date - start_date).days + 1
    total_seconds = total_days * daily_seconds

    # 如果生成个数大于可能的总点数（按秒计），则报错（也可改为允许重复，但这里认为均匀分布应无重复）
    if num_points > total_seconds:
        raise ValueError(
            f"生成个数 {num_points} 超过了可能的总秒数 {int(total_seconds)}，无法保证不重复。"
        )

    # 生成随机偏移量（秒），并确保均匀分布
    offsets = random.sample(range(int(total_seconds)), num_points)

    # 将偏移量转换为具体时间点
    result = []
    for offset in offsets:
        # 计算属于第几天（从0开始）
        day_index = offset // daily_seconds
        # 当天内的偏移秒数
        within_day_sec = offset % daily_seconds

        # 计算目标日期
        target_date = start_date + timedelta(days=day_index)
        # 计算目标时间
        target_time = (datetime.combine(target_date, start_time) +
                       timedelta(seconds=within_day_sec)).time()

        result.append(datetime.combine(target_date, target_time))

    # 按时间排序，便于观察
    result.sort()
    return result

def test_generate_times():
    values = []
    values.extend([dateutils.fmt(v) for v in generate_datetimes("2025-10-01", "2025-12-31", int(303 / 2) + 1, "08:00", "11:00", 1)])
    values.extend([dateutils.fmt(v) for v in generate_datetimes("2025-10-01", "2025-12-31", int(303 / 2), "13:00", "15:00", 1)])
    log.info(f"\n{'\n'.join(values)}")
    pass



excel_path = "data/横扇卫生院批量导入数据.xlsx"
json_path = excel_path.replace('.xlsx', '.json')

def test():

    filepath = excel_path
    results = excel.read(filepath, "Sheet1", useName=False, useHead=False)

    rows = results[1:]

    admissionDateTimes = []
    admissionDateTimes.extend(generate_datetimes("2025-10-01", "2025-12-31", int(len(rows) * (2 / 3)) + 1, "08:00", "11:00", 1))
    admissionDateTimes.extend(generate_datetimes("2025-10-01", "2025-12-31", int(len(rows) / 3), "13:00", "15:00", 1))
    admissionDateTimeAt = 0

    his = {}

    patients = []
    for row in rows:
        log.info(f"{row}")
        columns = []
        columns.extend(row.values())

        create_time = columns[9][1]
        create_time = admissionDateTimes[admissionDateTimeAt]
        admissionDateTimeAt = admissionDateTimeAt + 1

        day = dateutils.fmt(create_time, pattern="%Y%m%d")
        if day not in his:
            his[day] = 1
        day_id = his[day]
        his_id = f"{day}{f'0{day_id}' if day_id < 10 else day_id}"
        his[day] = day_id + 1

        patients.append({
            "hisId": columns[0][1] if columns[0][1] else his_id,
            "personName": columns[1][1],
            "gender": columns[2][1],
            "height": columns[3][1],
            "weight": columns[4][1],
            "birthDate": dateutils.fmtdate(columns[5][1]),
            "phone": columns[6][1],
            "idCard": columns[7][1],
            "bedShownum": columns[8][1],
            "createTime": create_time,
            "inpNo": columns[10][1],
            #"护理等级": columns[11][1],,
            "status": "in_hospital",
            "admissionDateTime": create_time,
            "profession": None,
            "address": None,
            "diagnosis": [
                {
                    "dictId": "",
                    "dictName": "无"
                }
            ],
            "otherDiagnosis": [],
            "anaphylaxis": None,
            "visitId": None,
            "smoke": None,
            "smokeAge": 0,
            "smokeDay": 0,
            "smokeQuit": 0,
            "drink": None,
            "drinkAge": 0,
            "drinkDay": 0,
            "drinkQuit": 0,
            "groups": [],
            "stage": None,
        })
        log.info(f"{patients[-1]}")

    IO.write_file(json_path, JsonEncoder.dumps(patients))

    pass

base_url = 'http://198.sensecho.com/support/api'
token = 'eyJhbGciOiJIUzUxMiJ9.eyJvcmdJZCI6IjZkZjU5ZjNkMTIzMTQwOGViNGMzMmVkMTUzMThiOThmIiwicm9vdE9yZ0lkIjoiNmRmNTlmM2QxMjMxNDA4ZWI0YzMyZWQxNTMxOGI5OGYiLCJpc0FkbWluIjpmYWxzZSwianRpIjoiZTlkN2I5ZWE5N2JiNDhlYWI0ZjhhYWU4NjBiZjgzMjMiLCJzdWIiOiI3MDI0YWVjZDBiNDc2YTRiMDY2N2Q4YzdjODMxMjc2NCIsImlzcyI6ImhzcmciLCJpYXQiOjE3NzQ1ODEyOTMsImV4cCI6MTc3NTE4NjA5M30.2mJtResJ6M3pcAFe-MQIlNDr0xpuJgPM7m1q3tUmKrz_ushtE8DepK6FQdfzUNtXjGZ7Xdcu7NlgtU3BXuwYiQ'
# base_url = 'http://pr.sensecho.com/support/api'
# token = 'eyJhbGciOiJIUzUxMiJ9.eyJvcmdJZCI6Ijc4OTA2MGUzZDRlNjQ0NmFhNjZlYjFjZDBjNDA0ZjdhIiwicm9vdE9yZ0lkIjoiYjQ4ZDc0MzQyZTcyNDVhOWE3OWU1ZmNkODQwNWIxYWYiLCJpc0FkbWluIjpmYWxzZSwianRpIjoiNThiZjk0M2FmYTY1NDgxZDlhZDRhMmMwNWNlODA4ODYiLCJzdWIiOiI4YWRlZWY5M2FlNjUxMjZmZTY2ZDY2YjViMmJhNzcxYyIsImlzcyI6ImhzcmciLCJpYXQiOjE3NzQ1NzU4MDUsImV4cCI6MTc3NTE4MDYwNX0.ZjwsrJAWYy5Zrl6GBI7tQbaZd9XBUCQprt9ZrFp1Ppuhh2SlICX7jxjsJtO5DDSjTZEtXLXmEqCGy4mFtRCGiQ'
headers = {"x-access-token": token}


def test2():
    records = IO.read_as_json(json_path)
    for record in records:
        resp = requests.post(f"{base_url}/inpatient",
                              headers=headers,
                              json=record)
        log.info(f"{resp.status_code} {resp.text}")
        # break

    pass


def test3():
    resp = requests.get(f"{base_url}/inpatient/page?pageNo=1&pageSize=1000&status_MultiString=in_hospital&param=*20251*&groupsFilter=",
                        headers=headers)
    if int(resp.status_code / 200) == 1:
        result = JsonEncoder.loads(resp.content)['result']
        patientIds = [record['patientId'] for record in result['records']]
        log.info(f"{patientIds}")

        for patientId in patientIds:
            resp2 = requests.delete(f"{base_url}/inpatient/batch?ids={patientId}", headers=headers)
            log.info(f"delete [{patientId}] -> {resp2.status_code} {resp2.text}")
    else:
        log.error(f"{resp.status_code} {resp.text}")


if __name__ == '__main__':

    test()
    test2()
    # test3()

    pass
