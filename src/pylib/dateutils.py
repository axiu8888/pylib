import datetime
import pytz
from tzlocal import get_localzone

# 1. 获取当前系统的本地时区（返回一个 pytz 时区对象）
LOCAL_TZ = get_localzone()   # 例如：<DstTzInfo 'Asia/Shanghai' LMT+8:06:00 STD>
UTC = pytz.UTC


def default_tz(date: datetime.datetime, tz=LOCAL_TZ):
    # 2. 示例：将 UTC 时间转换为本地时区
    # dt_utc_aware = UTC.localize(date)
    # dt_local = dt_utc_aware.astimezone(tz)
    # return dt_local
    try:
        return date.replace(tzinfo=datetime.timezone.utc).astimezone(tz)
    except Exception as e:
        return date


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


def now() -> float:
    """获取当前时间的时间戳"""
    return datetime.datetime.now().timestamp()


def diff(time: float | int) -> float:
    """获取当前时间的时间戳"""
    return now() - time


def fmts(date: datetime.datetime | float | int) -> str:
    return fmt(date, YmdHMSF, None)


def fmt(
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


def fmtnow(pattern=YmdHMS, tz: str | datetime.tzinfo = None,) -> str:
    """
    格式化当前时间，默认：yyyy-MM-dd HH:mm:ss
    """
    return fmt(datetime.datetime.now(), pattern=pattern, tz=tz)


def fmtdate(date: datetime.datetime | float | int) -> str:
    """
    格式化日期: yyyy-MM-dd
    :param date: 时间
    """
    return fmt(date=date, pattern=Ymd)


def fmtdatenow() -> str:
    """
    格式化当前日期: yyyy-MM-dd
    """
    return fmtdate(date=datetime.datetime.now())


def fmtutc(date: datetime.datetime | float | int, pattern=YmdHMS_UTC) -> str:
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


def fmtutcnow() -> str:
    """
    格式化日期: yyyy-MM-dd HH:mm:ss
    """
    return fmtutc(date=datetime.datetime.now())


def preprocess_date(date: str) -> str:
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


def parse2(date: str) -> datetime.datetime:
    """
    解析时间
    :param date: 时间字符串
    """
    new_date = preprocess_date(date)
    return parse(new_date, YmdHMS)


def parse(date: str, pattern=YmdHMS) -> datetime.datetime:
    """
    解析时间
    :param date: 时间字符串
    :param pattern: 格式，默认：yyyy-MM-dd HH:mm:ss
    """
    return datetime.datetime.strptime(date, pattern)


def parsedate(date: str) -> datetime.datetime:
    """
    解析日期
    :param date: 日期字符串
    """
    return parse(date=date, pattern=Ymd)


def parseutc(date: str, pattern=YmdHMS_UTC) -> datetime.datetime:
    """
    解析UTC时间
    :param date: 日期字符串
    """
    return parse(date=date, pattern=pattern)


def parseToLong(date: str, pattern=YmdHMS) -> int:
    """
    解析时间
    :param date: 时间字符串
    :param pattern: 格式，默认：yyyy-MM-dd HH:mm:ss
    """
    return int(datetime.datetime.strptime(date, pattern).timestamp() * 1000)


def parse_cn(time_str: str, pattern: str = None):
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


def get_specific_day(year=None, month=None, day=None):
    """
    获取具体时间
    :param year: 年
    :param month: 月
    :param day: 天
    :returns 返回时间戳
    """
    return get_specific_time(
        year=year, month=month, day=day, hour=0, minute=0, second=0, microsecond=0
    )


def get_specific_time(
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


def get_yesterday(hour=None, minute=None, second=None, microsecond=None):
    """
    获取昨天的时间
    :param hour: 时
    :param minute: 分
    :param second: 秒
    :param microsecond: 毫秒
    :returns 返回时间戳
    """
    return get_after(
        days=-1, hour=hour, minute=minute, second=second, microsecond=microsecond
    )


def get_tomorrow(hour=None, minute=None, second=None, microsecond=None):
    """
    获取明天的时间
    :param hour: 时
    :param minute: 分
    :param second: 秒
    :param microsecond: 毫秒
    :returns 返回时间戳
    """


def get_after(days=None, hour=None, minute=None, second=None, microsecond=None):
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


"""
日期格式化的工具
"""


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
