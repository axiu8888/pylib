"""
influxdb工具
"""
from __future__ import annotations
import datetime
import gzip
import io
import json
import os.path
import random
import struct
import time
from enum import Enum

import msgpack
import pytz
import requests
import requests.exceptions
from influxdb import InfluxDBClient as Client
from influxdb.exceptions import InfluxDBServerError, InfluxDBClientError
from influxdb.resultset import ResultSet

from . import dateutils, IO, logger
from urllib.parse import unquote

log = logger.get_logger()


class Consistency(Enum):
    """
    保存数据时的一致性策略
    """

    all = "all"
    """ 写入全部节点 """

    any = "any"
    """ 写入任意节点 """

    one = "one"
    """ 写入至少一个主节点 """

    quorum = "quorum"
    """ 写入超过一半节点 """


class Precision(Enum):
    """
    保存数据的时间片类型
    hour -> 'h' 小时
    minute -> 'm' 分钟
    second -> 's' 秒
    milli -> 'ms' 毫秒
    micro -> 'u' 微秒
    nano -> 'n' 纳秒
    """

    h = "h"  # 小时
    """ 小时 """

    m = "m"  # 分钟
    """ 分钟 """

    s = "s"  # 秒
    """ 秒 """

    ms = "ms"  # 毫秒
    """ 毫秒 """

    u = "u"  # 微秒
    """ 微秒 """

    n = "n"  # 纳秒
    """ 纳秒 """


class InfluxDBClient(Client):
    """
    InfluxDB客户端
    """

    retention_policy: str
    precision: Precision
    consistency: Consistency

    def __init__(
        self,
        host="localhost",
        port=8086,
        username="root",
        password="admin",
        database=None,
        retention_policy="autogen",
        precision=Precision.n,
        consistency=Consistency.all,
        ssl=False,
        verify_ssl=False,
        timeout=None,
        retries=3,
        use_udp=False,
        udp_port=4444,
        proxies=None,
        pool_size=10,
        path="",
        cert=None,
        gzip=False,
        session=None,
        headers=None,
    ):
        super().__init__(
            host,
            port,
            username,
            password,
            database,
            ssl,
            verify_ssl,
            timeout,
            retries,
            use_udp,
            udp_port,
            proxies,
            pool_size,
            path,
            cert,
            gzip,
            session,
            headers,
        )
        self.retention_policy = retention_policy
        self.precision = precision
        self.consistency = consistency
        self._headers.update(
            {
                "Content-Type": "application/json;charset=utf-8",
                "Accept": "application/x-msgpack;charset=utf-8",
            }
        )
        username_password = f"{username}:{password}"
        self._token = f"Basic {str(username_password.encode('ISO-8859-1'))}"

    def query(
        self,
        query,
        params=None,
        bind_params=None,
        epoch=None,
        expected_response_code=200,
        database=None,
        raise_errors=True,
        chunked=False,
        chunk_size=0,
        method="GET",
        headers=None,
    ):
        """Send a query to InfluxDB.

        .. danger::
            In order to avoid injection vulnerabilities (similar to `SQL
            injection <https://www.owasp.org/index.php/SQL_Injection>`_
            vulnerabilities), do not directly include untrusted data into the
            ``query`` parameter, use ``bind_params`` instead.

        :param query: the actual query string
        :type query: str

        :param params: additional parameters for the request,
            defaults to {}
        :type params: dict

        :param bind_params: bind parameters for the query:
            any variable in the query written as ``'$var_name'`` will be
            replaced with ``bind_params['var_name']``. Only works in the
            ``WHERE`` clause and takes precedence over ``params['params']``
        :type bind_params: dict

        :param epoch: response timestamps to be in epoch format either 'h',
            'm', 's', 'ms', 'u', or 'ns',defaults to `None` which is
            RFC3339 UTC format with nanosecond precision
        :type epoch: str

        :param expected_response_code: the expected status code of response,
            defaults to 200
        :type expected_response_code: int

        :param database: database to query, defaults to None
        :type database: str

        :param raise_errors: Whether or not to raise exceptions when InfluxDB
            returns errors, defaults to True
        :type raise_errors: bool

        :param chunked: Enable to use chunked responses from InfluxDB.
            With ``chunked`` enabled, one ResultSet is returned per chunk
            containing all results within that chunk
        :type chunked: bool

        :param chunk_size: Size of each chunk to tell InfluxDB to use.
        :type chunk_size: int

        :param method: the HTTP method for the request, defaults to GET
        :type method: str

        :returns: the queried data
        :rtype: :class:`~.ResultSet`
        """
        if params is None:
            params = {}

        if bind_params is not None:
            params_dict = json.loads(params.get("params", "{}"))
            params_dict.update(bind_params)
            params["params"] = json.dumps(params_dict)

        params["q"] = query
        params["db"] = database or self._database

        if epoch is not None:
            params["epoch"] = epoch

        if chunked:
            params["chunked"] = "true"
            if chunk_size > 0:
                params["chunk_size"] = chunk_size

        if query.lower().startswith("select ") and " into " in query.lower():
            method = "POST"

        response = self.request(
            url="query",
            method=method,
            params=params,
            data=None,
            stream=chunked,
            expected_response_code=expected_response_code,
            headers=headers,
        )

        data = response._msgpack
        if not data:
            if chunked:
                lines = response.content.splitlines()
                if len(lines) == 0:
                    return []
                if len(lines) == 1:
                    data = json.loads(lines[0])
                    results = data.get("results", [])
                else:
                    return self.read_chunked_response(
                        lines=lines, is_msgpack=False, raise_errors=raise_errors
                    )
            else:
                data = response.json()
                results = data.get("results", [])
        else:
            results = [sub for sub in data][0]
        results = [ResultSet(r, raise_errors=raise_errors) for r in results]
        # TODO(aviau): Always return a list. (This would be a breaking change)
        if len(results) == 1:
            return results[0]
        return results

    def request(
        self,
        url,
        method="GET",
        params=None,
        data=None,
        stream=False,
        expected_response_code=200,
        headers=None,
    ):
        """Make a HTTP request to the InfluxDB API.

        :param url: the path of the HTTP request, e.g. write, query, etc.
        :type url: str
        :param method: the HTTP method for the request, defaults to GET
        :type method: str
        :param params: additional parameters for the request, defaults to None
        :type params: dict
        :param data: the data of the request, defaults to None
        :type data: str
        :param stream: True if a query uses chunked responses
        :type stream: bool
        :param expected_response_code: the expected response code of
            the request, defaults to 200
        :type expected_response_code: int
        :param headers: headers to add to the request
        :type headers: dict
        :returns: the response from the request
        :rtype: :class:`requests.Response`
        :raises InfluxDBServerError: if the response code is any server error
            code (5xx)
        :raises InfluxDBClientError: if the response code is not the
            same as `expected_response_code` and is not a server error code
        """
        url = f"{self._baseurl}/{url}"

        if headers is None:
            headers = self._headers.copy()

        headers.update(
            {
                "Content-Type": "application/json;charset=utf-8",
                # 'Accept': 'application/x-msgpack;charset=utf-8',
                "Accept": "application/json;charset=utf-8",
            }
        )

        if params is None:
            params = {}

        if isinstance(data, (dict, list)):
            data = json.dumps(data)

        if self._gzip:
            # Receive and send compressed data
            headers.update(
                {
                    "Accept-Encoding": "gzip",
                    "Content-Encoding": "gzip",
                }
            )
            if data is not None:
                # For Py 2.7 compatability use Gzipfile
                compressed = io.BytesIO()
                with gzip.GzipFile(compresslevel=9, fileobj=compressed, mode="w") as f:
                    f.write(data)
                data = compressed.getvalue()

        # Try to send the request more than once by default (see #103)
        retry = True
        _try = 0
        while retry:
            try:
                auth = (self._username, self._password)
                response = self._session.request(
                    method=method,
                    url=url,
                    auth=auth if None not in auth else None,
                    params=params,
                    data=data,
                    stream=stream,
                    headers=headers,
                    proxies=self._proxies,
                    verify=self._verify_ssl,
                    timeout=self._timeout,
                )
                break
            except (
                requests.exceptions.ConnectionError,
                requests.exceptions.HTTPError,
                requests.exceptions.Timeout,
            ):
                _try += 1
                if self._retries != 0:
                    retry = _try < self._retries
                if not retry:
                    raise
                if method == "POST":
                    time.sleep((2**_try) * random.random() / 100.0)

        type_header = response.headers and response.headers.get("Content-Type")
        if type_header == "application/x-msgpack" and response.content:
            response._msgpack = self.read_chunked_response(
                lines=response.content.splitlines(), is_msgpack=True, raise_errors=True
            )
        else:
            response._msgpack = None

        def reformat_error(response):
            if response._msgpack:
                return json.dumps(response._msgpack, separators=(",", ":"))
            else:
                return response.content

        # if there's not an error, there must have been a successful response
        if 500 <= response.status_code < 600:
            raise InfluxDBServerError(reformat_error(response))
        elif response.status_code == expected_response_code:
            return response
        else:
            err_msg = reformat_error(response)
            raise InfluxDBClientError(
                f"{err_msg}, url: {unquote(response.request.url)}",
                response.status_code,
            )

    def post_query(self, query: str, db: str = None):
        db = db if db else self._database
        url = f"{self._baseurl}/query"
        payload = {"db": db, "q": f"{query}"}
        resp = requests.post(
            url=url,
            headers={
                "Authorization": f"Token {self._token}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data=payload,
        )
        if int(resp.status_code / 200) == 1:
            return resp.content.decode("utf-8").replace("\n", "")
        raise Exception(f"{resp.status_code}: {resp.text}")

    def write_lines(
        self,
        lines: str = None,
        file: str = None,
        db=None,
        retention_policy=None,
        precision: Precision = None,
        consistency: Consistency = None,
        gzip: bool = False,
    ):
        """
        上传行协议数据
        :param lines: 行协议数据
        :param file: 行协议文件
        :param db: 数据库
        :param retention_policy: 保留策略
        :param precision: 保存的时间片类型
        :param consistency: 一致性
        :param gzip: 是否开启gzip压缩
        """
        db = db if db else self._database
        retention_policy = (
            retention_policy if retention_policy else self.retention_policy
        )
        precision = precision.value if precision else self.precision.value
        consistency = consistency.value if consistency else self.consistency.value
        # 文件或行协议文件
        file = file.replace("\\", "/").replace("//", "/") if file else None
        if gzip:
            data = (
                IO.gzip(file) if os.path.exists(file) else IO.gzip(data=lines)
            ).getvalue()
        else:
            data = (
                open(file, mode="rb+").read()
                if os.path.exists(file)
                else ("\n".join(lines) + "\n").encode("utf-8")
            )
        try:
            headers = self._headers.copy()
            headers.update(
                {
                    "Content-Type": "application/octet-stream",
                }
            )
            if gzip:
                headers["Content-Encoding"] = "gzip"
                headers["Content-Type"] = "application/octet-stream;"
            resp = self.request(
                url="write",
                method="POST",
                headers=headers,
                params={
                    "db": db,
                    "rp": retention_policy,
                    "precision": precision,
                    "consistency": consistency,
                },
                data=data,
                expected_response_code=204,
            )
            if int(resp.status_code / 200) == 1:
                return True
            raise Exception(resp.content.decode("utf-8"))
        except Exception as e:
            raise e
        finally:
            try:
                if not isinstance(data, str):
                    data.close()
            except Exception as ignored:
                ...

    def get_points(self, result, tag_keys: list[str] = None, tag_value_none=False) -> list[Point]:
        """
        解析成point
        {
            'time': float,
            'fields': dict({}),
            'tags': dict({}),
        }
        :param result:
        :param tag_keys:
        :param tag_value_none:
        :return: 返回解析后的point数组
        """
        return get_points(result, tag_keys, tag_value_none)

    def parse_points(
        self, result, tag_keys: list[str] = None, tag_value_none=True, handle=None
    ):
        """
        解析数据
        :param result: 结果集, ResultSet
        :param tag_keys: tag 键
        :param tag_value_none: 允许tag为None
        :param handle: 处理函数，参数: (point, series, columns, values)
        """
        parse_points(
            result=result,
            tag_keys=tag_keys,
            tag_value_none=tag_value_none,
            handle=handle,
        )

    def count_info(
        self,
        table: str,
        field: str,
        condition: str,
        starttime: float | datetime.datetime,
        endtime: float | datetime.datetime,
    ):
        """
        统计信息
        :param table: 表
        :param field: 字段
        :param condition: 其他条件
        :param starttime: 开始时间
        :param endtime: 结束时间
        :return: 返回统计的信息
        """
        return count_info(
            client=self,
            table=table,
            field=field,
            condition=condition,
            starttime=starttime,
            endtime=endtime,
        )

    @staticmethod
    def read_chunked_response(lines, is_msgpack=False, raise_errors=True):
        try:
            for line in lines:
                if is_msgpack:
                    if isinstance(line, bytes):
                        data = msgpack.unpackb(
                            packed=line, ext_hook=_msgpack_parse_hook, raw=False
                        )
                    else:
                        data = msgpack.unpack(
                            packed=line, ext_hook=_msgpack_parse_hook, raw=False
                        )
                else:
                    if isinstance(line, bytes):
                        line = line.decode("utf-8")
                    data = json.loads(line)
                result_set = {}
                for result in data.get("results", []):
                    for _key in result:
                        if isinstance(result[_key], list):
                            result_set.setdefault(_key, []).extend(result[_key])
                yield ResultSet(result_set, raise_errors=raise_errors)
        except Exception as e:
            log.exception(e)
            raise e

    def write_file(
        self,
        file: str,
        db: str = None,
        retention_policy: str = None,
        consistency=Consistency.all,
        precision=Precision.n,
        gzip: bool = None,
    ):
        self.write_lines(
            file=file,
            db=db,
            retention_policy=retention_policy,
            consistency=consistency,
            precision=precision,
            gzip=gzip if gzip is not None else self._gzip,
        )

    def show_retention_policies(self, db: str = None):
        """
        显示所有保存策略
        :param: db: 数据库名称
        :returns: [{'name': 'autogen', 'duration': '0s', 'shardGroupDuration': '168h0m0s', 'replicaN': 1, 'default': True}, {'name': 'rp_loss_retry', 'duration': '168h0m0s', 'shardGroupDuration': '24h0m0s', 'replicaN': 1, 'default': False}]
        """
        db = self._database if db is None else db
        return show_retention_policies(self, db=db)

    def show_measurements(self, db: str = None):
        """
        查询所有的测量表
        :param db: 数据库名称
        :returns ['hs_alarm', 'hs_all_rates', 'hs_base_package', 'hs_blood', 'hs_darma_mattress', 'hs_loss_package']
        """
        db = self._database if db is None else db
        return show_measurements(self, db=db)

    def show_field_keys(
        self,
        db: str = None,
        retention_policy=None,
        measurement: str = None,
    ):
        """
        查询所有的测量表
        :param db: 数据库名称
        :param retention_policy: 保存策略，为空使用数据库默认的
        :param measurement: 测量表
        :returns [{'fieldKey': 'deviceId', 'fieldType': 'string'}, {'fieldKey': 'hr', 'fieldType': 'integer'}, {'fieldKey': 'simulate', 'fieldType': 'boolean'}]
        """
        db = self._database if db is None else db
        return show_field_keys(
            self, db=db, retention_policy=retention_policy, measurement=measurement
        )

    def show_tag_keys(
        self,
        db: str = None,
        retention_policy=None,
        measurement: str = None,
    ):
        """
        查询测量表tag的键
        :param db: 数据库名称
        :param retention_policy: 保存策略，为空使用数据库默认的
        :param measurement: 测量表
        :param tag_key: 字段
        :returns ['data_type', 'device_id', 'org_id', 'patient_id', 'person_id', 'person_zid']
        """
        db = self._database if db is None else db
        return show_tag_keys(
            self, db=db, retention_policy=retention_policy, measurement=measurement
        )

    def show_tag_values(
        self,
        db: str = None,
        retention_policy=None,
        measurement: str = None,
        tag_key: str = None,
    ):
        """
        查询测量表tag的值
        :param db: 数据库名称
        :param retention_policy: 保存策略，为空使用数据库默认的
        :param measurement: 测量表
        :param tag_key: 字段
        :returns ['00000002', '00000004', '01000461', '01000856', '01000923']
        """
        db = self._database if db is None else db
        return show_tag_values(
            self,
            db=db,
            retention_policy=retention_policy,
            measurement=measurement,
            tag_key=tag_key,
        )

    def show_tag_key_values(
        self,
        db: str = None,
        retention_policy=None,
        measurement: str = None,
    ):
        """
        查询测量表tag value值
        :param db: 数据库名称
        :param retention_policy: 保存策略，为空使用数据库默认的
        :param measurement: 测量表
        :returns ['00000002', '00000004', '01000461', '01000856', '01000923']
        """
        db = self._database if db is None else db
        return show_tag_key_values(
            self, db=db, retention_policy=retention_policy, measurement=measurement
        )

    def export(
        self,
        dir,
        measurement: str,
        starttime: datetime,
        endtime: datetime,
        condition: str = "",
    ):
        """
        导出数据
        :param db: 数据库名称
        :param starttime: 开始时间
        :param endtime: 结束时间
        :param condition: 条件
        :returns path
        """
        return export(
            self,
            dir=dir,
            db=self._database,
            measurement=measurement,
            starttime=starttime,
            endtime=endtime,
            condition=condition,
        )

    def list_lines(self, dir: str, multi_level=False):
        """
        列出所有的 line 文件
        :param dir: 目录
        :param multi_level: 是否列出多层级
        :return: 返回line文件
        """
        return InfluxDBClient.list_lines(dir=dir, multi_level=multi_level)

    @staticmethod
    def connect(conf: dict):
        """
        连接数据库
        :param conf 配置： host、port、username、password、db
        """
        client = InfluxDBClient(
            host=conf["host"],
            port=conf["port"] if "port" in conf else 8086,
            username=conf["username"] if "username" in conf else "",
            password=conf["password"] if "password" in conf else "",
            database=conf["db"],
            gzip=conf["gzip"] if "gzip" in conf else True,
            retention_policy=(
                conf["retentionPolicy"] if "retentionPolicy" in conf else None
            ),
            precision=Precision[conf["precision"]] if "precision" in conf else None,
            consistency=(
                Consistency[conf["consistency"]] if "consistency" in conf else None
            ),
        )
        client.create_database(client._database)  # 创建数据库
        return client

    @staticmethod
    def list_lines(dir: str, multi_level=False):
        """
        列出所有的 line 文件
        :param dir: 目录
        :param multi_level: 是否列出多层级
        :return: 返回line文件
        """
        dir = dir.replace("\\", "/").replace("//", "/")
        files = IO.list_files(dir=dir, multi_level=multi_level)
        return [f for f in files if f.endswith(".line")]

class Point:
    """点数据"""
    def __init__(self, measurement: str = None, time: float = None, tags=None, fields=None):
        """
        初始化方法，用于创建一个新的测量数据点对象

        参数:
            measurement (str, optional): 测量名称/指标名称，默认为None
            time (datetime.datetime, optional): 时间戳，表示测量发生的时间，默认为None
            tags (dict, optional): 标签字典，用于存储该测量的标签信息，默认为None
            fields (dict, optional): 字段字典，用于存储该测量的实际数值数据，默认为None
        """
        self.measurement = measurement  # 存储测量名称/指标名称
        self.time = time  # 存储时间戳
        self.tags = tags  # 存储标签信息
        self.fields = fields  # 存储测量数值数据


def _msgpack_parse_hook(code, data):
    if code == 5:
        (epoch_s, epoch_ns) = struct.unpack(">QI", data)
        timestamp = datetime.datetime.utcfromtimestamp(epoch_s)
        timestamp += datetime.timedelta(microseconds=(epoch_ns / 1000))
        return timestamp.isoformat() + "Z"
    return msgpack.ExtType(code, data)


class LineProtocol:
    """行协议数据包"""

    def __init__(
        self,
        measurement: str = None,
        timestamp: int = None,
        tags=None,
        fields=None,
    ):
        if fields is None:
            fields = dict({})
        if tags is None:
            tags = dict({})
        self.measurement = measurement
        self.time = timestamp
        self.tags = tags
        self.fields = fields

    @staticmethod
    def parse(line: str):
        """
        解析行协议数据
        :line :行协议字符串
        """
        if line is None or line.strip() == "":
            raise Exception("数据不能为空")
        line_protocol = LineProtocol()
        stage = 0
        # 引号
        has_single_quote = False
        has_double_quote = False
        escape = False
        i = 0
        start_at = 0
        size = len(line)
        while i < size:
            ch = line[i : i + 1]
            if escape or ch == "\\":
                # 有转义符，跳过
                escape = not escape
            else:
                if has_single_quote or has_double_quote:
                    # 有引号，需要退出引号后记录
                    if has_single_quote and ch == "/":
                        has_single_quote = False
                    if has_double_quote and ch == '"':
                        has_double_quote = False
                else:
                    if ch == " " or ch == ",":
                        # 0 =>: tag和字段的分割
                        if stage == 0:
                            line_protocol.measurement = line[start_at:i]
                            stage += 1  # tag
                        elif stage == 1:
                            _str = line[start_at:i]
                            if _str == "" or _str == " ":
                                continue
                            splits = _str.split("=")
                            line_protocol.tags[splits[0]] = splits[1]
                        elif stage == 2:
                            _str = line[start_at:i]
                            if _str == "" or _str == " ":
                                continue
                            splits = _str.split("=")
                            line_protocol.fields[splits[0]] = LineProtocol._parse_value(
                                splits[1]
                            )  # 待解析
                        elif stage == 3:
                            line_protocol.time = int(line[start_at : len(line)])
                        stage = stage + (1 if ch == " " else 0)
                        start_at = i + 1
                    else:
                        if ch == "'":
                            has_single_quote = True
                        if ch == '"':
                            has_double_quote = True
            i += 1
        spaceLastIndexOf = line.rindex(" ")
        if spaceLastIndexOf >= 0:
            line_protocol.time = float(line[spaceLastIndexOf : len(line)].strip()) / (
                10**9
            )  # 纳秒的时间转换为毫秒，python中毫秒为小数点后3位
        else:
            raise Exception("缺少时间戳")
        return line_protocol

    @staticmethod
    def _parse_value(value: str):
        """
        解析值：整型、浮点数、布尔、字符串
        """
        if value.startswith('"') and value.endswith('"'):
            return value[1 : len(value) - 1]
        elif value.endswith("i"):
            return int(value[0 : len(value) - 1])
        elif value.lower() == "true":
            return True
        elif value.lower() == "false":
            return False
        else:
            return float(value)

    def to_line(self):
        """
        转换为行协议文本
        """
        tag_keys = sorted(self.tags.keys())
        tag = ",".join(
            [
                f"{key}={self.tags[key]}"
                for key in tag_keys
                if self.tags[key] is not None
            ]
        )
        fields_keys = sorted(self.fields.keys())
        field = ",".join(
            [
                f"{key}={self._to_value(key, self.fields[key])}"
                for key in fields_keys
                if self.fields[key] is not None
            ]
        )
        return f"{self.measurement},{tag} {field} {int(self.time * 10 ** 9)}"

    @staticmethod
    def _to_value(k, v):
        if isinstance(v, bool):
            return f"{'true' if v == False else 'false'}"
        elif isinstance(v, int):
            return f"{v}i"
        elif isinstance(v, float):
            return f"{v}"
        else:
            return f'"{v}"'

    @staticmethod
    def parse_point(point, keys) -> Point:
        """
        转换为字段
        """
        lp = LineProtocol()
        lp.measurement = point.__dict__["measurement"]
        lp.time = point.__dict__["time"]
        lp.fields = point.__dict__["fields"]
        lp.tags = dict({}) if point.__dict__["tags"] is None else point.__dict__["tags"]
        for tk in keys:
            tv = lp.fields.pop(tk)
            if tv is not None:
                lp.tags.setdefault(tk, tv)
        return lp


def parse_points(result, tag_keys: list[str] = None, tag_value_none=True, handle=None):
    """
    解析数据
    :param result: 结果集, ResultSet
    :param tag_keys: tag 键
    :param tag_value_none: 允许tag为None
    :param handle: 处理函数，参数: (point, series, columns, values)
    """
    if tag_keys is None:
        tag_keys = []
    if isinstance(result, ResultSet):
        _point_handle(handle, result, tag_keys, tag_value_none)
    else:
        for r in result:
            if isinstance(r, ResultSet):
                _point_handle(handle, r, tag_keys, tag_value_none)
            else:
                raise Exception(f"不是 ResultSet 对象: {json.dumps(r)}")


def get_points(result, tag_keys: list[str] = None, tag_value_none=False) -> list[Point]:
    """
    解析成 points
    """
    points: list[Point] = []

    def _handle(point, series, columns, values):
        return points.append(point)

    parse_points(
        result=result,
        tag_keys=tag_keys,
        tag_value_none=tag_value_none,
        handle=_handle,
    )
    return points


def _point_handle(handle, r, tag_keys: list[str], tag_value_none=True):
    try:
        if len(r) == 0:
            return
        for series in r.raw["series"]:
            columns = series["columns"]
            for values in series["values"]:
                i = 0
                point = Point(measurement=series["name"],
                              time=float(datetime.datetime.fromisoformat(values[0].replace("Z", "+00:00")).timestamp()),
                              tags=series["tags"] if "tags" in series else dict({}),
                              fields= dict({}),
                              )
                for col in columns:
                    if tag_keys is not None and col in tag_keys:
                        point.tags.setdefault(col, values[i])
                    elif col != "time":
                        point.fields.setdefault(col, values[i])
                    i += 1
                if not tag_value_none:
                    del_tags = []
                    for tag in point.tags:
                        if point.tags[tag] is None:
                            del_tags.append(tag)
                    for tag in del_tags:
                        del point.tags[tag]
                handle(point, series, columns, values)
    except Exception as e:
        raise e


def write_file(client: InfluxDBClient, file, db: str):
    """
    写入文件
    """
    with open(file=file, mode="r+", encoding="utf-8") as f:
        # 上传最后的数据
        client.write_lines(file=file, db=db)


def show_retention_policies(client: InfluxDBClient, db: str = None):
    """
    显示所有保存策略
    :param: client: 客户端
    :param: db: 数据库名称
    :returns: [{'name': 'autogen', 'duration': '0s', 'shardGroupDuration': '168h0m0s', 'replicaN': 1, 'default': True}, {'name': 'rp_loss_retry', 'duration': '168h0m0s', 'shardGroupDuration': '24h0m0s', 'replicaN': 1, 'default': False}]
    """
    sql = f"SHOW RETENTION POLICIES ON {db}"
    result = client.query(method="POST", query=sql, database=db)
    values = [v for r in result for v in r]
    return values


def show_measurements(client: InfluxDBClient, db: str):
    """
    查询所有的测量表
    :param  client: 客户端
    :param db: 数据库名称
    :returns ['hs_alarm', 'hs_all_rates', 'hs_base_package', 'hs_blood', 'hs_darma_mattress', 'hs_loss_package']
    """
    result = client.query(f"SHOW MEASUREMENTS ON {db};")
    measurements = [m["name"] for r in result for m in r]
    return measurements


def show_field_keys(
    client: InfluxDBClient,
    db: str = None,
    retention_policy=None,
    measurement: str = None,
):
    """
    查询所有的测量表
    :param client: 客户端
    :param db: 数据库名称
    :param retention_policy: 保存策略，为空使用数据库默认的
    :param measurement: 测量表
    :returns [{'fieldKey': 'deviceId', 'fieldType': 'string'}, {'fieldKey': 'hr', 'fieldType': 'integer'}, {'fieldKey': 'simulate', 'fieldType': 'boolean'}]
    """
    retention_policy = (
        '"' + retention_policy + '".' if retention_policy is not None else ""
    )
    sql = f'SHOW FIELD KEYS FROM {retention_policy}"{measurement}"'
    result = client.query(query=sql, database=db)
    values = [v for r in result for v in r]
    return values


def show_tag_keys(
    client: InfluxDBClient,
    db: str = None,
    retention_policy=None,
    measurement: str = None,
):
    """
    查询测量表tag的键
    :param client: 客户端
    :param db: 数据库名称
    :param retention_policy: 保存策略，为空使用数据库默认的
    :param measurement: 测量表
    :param tag_key: 字段
    :returns ['data_type', 'device_id', 'org_id', 'patient_id', 'person_id', 'person_zid']
    """
    retention_policy = (
        '"' + retention_policy + '".' if retention_policy is not None else ""
    )
    sql = f'SHOW TAG KEYS FROM {retention_policy}"{measurement}"'
    result = client.query(query=sql, database=db)
    values = [v["tagKey"] for r in result for v in r]
    return values


def show_tag_values(
    client: InfluxDBClient,
    db: str = None,
    retention_policy=None,
    measurement: str = None,
    tag_key: str = None,
):
    """
    查询测量表tag的值
    :param client: 客户端
    :param db: 数据库名称
    :param retention_policy: 保存策略，为空使用数据库默认的
    :param measurement: 测量表
    :param tag_key: 字段
    :returns ['00000002', '00000004', '01000461', '01000856', '01000923']
    """
    retention_policy = (
        '"' + retention_policy + '".' if retention_policy is not None else ""
    )
    sql = (
        f'SHOW TAG VALUES FROM {retention_policy}"{measurement}" WITH KEY = "{tag_key}"'
    )
    result = client.query(query=sql, database=db)
    values = [v["value"] for r in result for v in r]
    return values


def show_tag_key_values(
    client: InfluxDBClient,
    db: str = None,
    retention_policy=None,
    measurement: str = None,
):
    """
    查询测量表tag value值
    :param client: 客户端
    :param db: 数据库名称
    :param retention_policy: 保存策略，为空使用数据库默认的
    :param measurement: 测量表
    :returns dict({'key':['value']})
    """
    keys = show_tag_keys(client, db, retention_policy, measurement)
    kvs = dict({})
    for key in keys:
        kvs[key] = show_tag_values(client, db, retention_policy, measurement, key)
    return kvs


def export(
    client: InfluxDBClient,
    dir,
    db: str = None,
    measurement: str = None,
    starttime: datetime = None,
    endtime: datetime = None,
    condition: str = "",
):
    """
    导出数据
    :param client: 客户端
    :param db: 数据库名称
    :param starttime: 开始时间
    :param endtime: 结束时间
    :param condition: 条件
    :returns path
    """
    if measurement is None:
        raise Exception("measurement 不能为空！")
    st = (
        starttime.astimezone(pytz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if starttime
        else None
    )
    et = (
        endtime.astimezone(pytz.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if endtime else None
    )
    condition = "" if condition is None else condition
    clause_st = f"time >= '{st}'" if st else ""
    clause_et = f"AND time <= '{et}'" if et else ""
    sql = f"SELECT * FROM {measurement} WHERE {clause_st} {clause_et} {condition}"
    keys = client.show_tag_keys(measurement=measurement)
    log.debug(f"sql =>: {sql}, keys =>: {keys}")
    result = client.query(
        query=sql,
        database=db,
        chunked=True,
        chunk_size=100,
        method="POST",
    )
    line_file = f"{dir}/{measurement}.line"
    with open(line_file, mode="w+", encoding="utf-8", newline="\n") as f:

        def handle(point, *args):
            try:
                lp = LineProtocol.parse_point(point, keys)
                line = lp.to_line()
                f.write(line)
                f.write("\n")
                f.flush()
            except Exception as e:
                log.error(f"{e}")

        parse_points(result=result, handle=handle)

    if os.path.getsize(line_file) > 0:
        return line_file
    else:
        os.remove(line_file)
        return None


def count_info(
    client,
    table: str,
    field: str,
    condition: str,
    starttime: float | datetime.datetime,
    endtime: float | datetime.datetime,
):
    """
    统计信息
    :param client: influxdb客户端
    :param table: 表
    :param field: 字段
    :param condition: 其他条件
    :param starttime: 开始时间
    :param endtime: 结束时间
    :return: 返回统计的信息
    """
    suffix = (
        f"FROM {table} WHERE time > '{dateutils.fmtutc(starttime)}' AND time <= '{dateutils.fmtutc(endtime)}'"
        f"{'' if condition is None else f' {condition.strip()}'};"
    )
    sql = (
        f"SELECT COUNT({field}) AS count {suffix}"
        f"\nSELECT first({field}) AS start_time {suffix}"
        f"\nSELECT last({field}) AS end_time {suffix}"
    )
    log.info(f"sql --> {sql}")
    points = get_points(client.query(sql))
    info = {
        "count": 0,
        "start_time": None,
        "end_time": None,
        "table": table,
        "sql": sql,
    }
    for point in points:
        fields = point.fields
        if "count" in fields:
            info["count"] = fields["count"]
        if "start_time" in fields:
            info["start_time"] = int(point.time * 1000)
        if "end_time" in fields:
            info["end_time"] = int(point.time * 1000)
    return info
