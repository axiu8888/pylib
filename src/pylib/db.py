from typing import Any

import pymysql
import psycopg2
from psycopg2 import sql

from .core import singleton
from . import logger

log = logger.get_logger()


def connect_postgresql(conf: dict, **kwargs: Any):
    """
    连接 postgresql 数据库
    :param conf: 配置： host、port、username、password、db
    """
    return psycopg2.connect(
        host=conf["host"],
        port=conf["port"],
        user=conf["username"],
        password=conf["password"],
        dbname=conf["db"],
        **kwargs,
    )


def connect_mysql(conf: dict, **kwargs: Any):
    """
    连接 mysql 数据库
    :param conf: 配置： host、port、username、password、db
    """
    return pymysql.connect(
        host=conf["host"],
        port=conf["port"],
        user=conf["username"],
        password=conf["password"],
        database=conf["db"],
        **kwargs,
    )
    # import mysql.connector
    # return mysql.connector.connect(
    #     host=conf['host'],
    #     port=conf['port'],
    #     user=conf['username'],
    #     password=conf['password'],
    #     database=conf['db'],
    #     **kwargs
    # )


def select(conn, command: str, auto_close=True):
    """
    查询
    :param conn: 连接（MySQL 或 PostgreSQL）
    :param command: SQL语句
    :param auto_close: 是否自动关闭
    """
    # 创建一个游标对象
    cur = conn.cursor()
    try:
        # 执行查询
        log.debug(f"sql: {command}")
        cur.execute(command)
        columns = [column[0].encode().decode("utf-8") for column in cur.description]
        # 获取所有行数据
        results = cur.fetchall()
        arr = []
        # 遍历结果
        for row in results:
            record = {}
            for i, v in enumerate(columns):
                v = row[i]
                record[columns[i]] = v
            arr.append(record)
    finally:
        if auto_close:
            # 关闭游标和数据库连接
            cur.close()
    return arr


def count(conn, command: str):
    """
    查询
    :param conn: 连接（MySQL 或 PostgreSQL）
    :param command: SQL语句
    """
    arr = select(conn=conn, command=command)
    return arr[0] if len(arr) == 1 else arr


def insert_or_update(
    conn,
    table: str,
    records: list[object],
    primary_key: str = "id",
    auto_commit=True,
    auto_close=True,
):
    """
    数据库插入或更新
    :param conn: 连接（MySQL 或 PostgreSQL）
    :param table: 表
    :param records: 插入的记录
    :param primary_key: 主键的字段
    :param auto_commit: 是否自动提交
    :param auto_close: 是否自动关闭
    """
    if records is None or len(records) <= 0:
        return
    if table is None:
        raise Exception("缺少table参数!")
    # 创建一个游标对象
    cur = conn.cursor()
    try:
        # 构建 SQL 插入或更新语句
        for record in records:
            fields = [field for field in record]
            values = [record[name] for name in record]
            placeholder = ["%s" for field in record]
            if isinstance(conn, pymysql.Connection):
                update_fields = [
                    f"{field} = VALUES({field})"
                    for field in record
                    if field != primary_key
                ]
                insert_sql = f"""INSERT INTO {table} ({", ".join(fields)}) VALUES ({', '.join(placeholder)}) ON DUPLICATE KEY UPDATE {", ".join(update_fields)};"""
                log.debug(insert_sql)
                cur.execute(insert_sql, values)
            else:
                update_fields = [f"{field} = EXCLUDED.{field}" for field in record]
                insert_sql = f"""INSERT INTO {table} ({", ".join(fields)}) VALUES ({', '.join(placeholder)}) ON CONFLICT (id) DO UPDATE SET {", ".join(update_fields)};"""
                log.debug(insert_sql)
                # 执行插入或更新操作
                cur.execute(sql.SQL(insert_sql), [record[name] for name in record])
        if auto_commit:
            # 提交事务
            conn.commit()
    finally:
        if auto_close:
            # 关闭游标和连接
            cur.close()
    pass


def execute(
    conn, command: str, handle=None, fetchall=False, auto_commit=False, auto_close=True
):
    """
    执行SQL
    :param conn: 连接（MySQL 或 PostgreSQL）
    :param command: SQL
    :param auto_commit: 是否自动提交
    :param auto_close: 是否自动关闭
    :param handle: 结果处理
    :param fetchall: 是否拉取结果
    """
    if command is None:
        raise Exception("sql 不能为空!")
    log.debug(command)
    # 创建一个游标对象
    cur = conn.cursor()
    try:
        from psycopg2 import sql

        if isinstance(conn, pymysql.Connection):
            cur.execute(command)
        else:
            cur.execute(sql.SQL(command))

        if handle is not None:
            rows = cur.fetchall() if fetchall else None
            handle(cur, rows)

        if auto_commit:
            # 提交事务
            conn.commit()
    finally:
        if auto_close:
            # 关闭游标和连接
            cur.close()


def execute_sql(conn, command: str):
    """
    执行SQL语句
    :param conn: 连接（MySQL 或 PostgreSQL）
    :param command: SQL
    :return: 返回结果
    """
    try:
        return execute(
            conn=conn, command=command, auto_commit=True, handle=None, fetchall=False
        )
    except Exception as e:
        log.warn(f"exec error, sql: {command}")
        raise e


def parse_cmd_query(lines: list[str]):
    """
    解析命令行查询记录
    :param lines: 命令行结果
    :return: 返回解析的结果
    """
    split_pos = [i for i in range(len(lines)) if "----" in lines[i]]
    if len(split_pos) <= 0:
        return
    pos = split_pos[0]
    headers: list[str] = [v.strip() for v in lines[pos - 1].split(" | ")]
    records = []
    for i, line in enumerate(lines):
        if len(line.strip()) > 0 and i > pos:
            values = [v.strip() for v in line.split(" | ")]
            record = {}
            for j, header in enumerate(headers):
                record[header] = (
                    values[j] if j < len(values) and len(values[j]) > 0 else None
                )
            records.append(record)
    return records


def pg_table_comment_sql(table, comment):
    return f"COMMENT ON TABLE {table} IS '{comment}'"


"""
postgresql 表注释
"""

pg_column_comment_sql = (
    lambda table, column, comment: f"COMMENT ON COLUMN {table}.{column} IS '{comment}'"
)
"""
postgresql 字段注释
"""

pg_fk_comment_sql = (
    lambda table, fk_name, comment: f"COMMENT ON CONSTRAIN {fk_name} ON {table} IS '{comment}'"
)
"""
postgresql 外键注释
"""

pg_idx_comment_sql = (
    lambda idx_name, comment: f"COMMENT ON INDEX {idx_name} IS '{comment}'"
)
"""
postgresql 索引注释
"""


@singleton
class DbUtils(object):
    """
    数据库操作
    """

    def __init__(self): ...

    def connect_postgresql(self, conf: dict, **kwargs: Any):
        """
        连接 postgresql 数据库
        :param conf: 配置： host、port、username、password、db
        """
        return connect_postgresql(conf, **kwargs)

    def connect_mysql(self, conf: dict, **kwargs: Any):
        """
        连接 mysql 数据库
        :param conf: 配置： host、port、username、password、db
        """
        return connect_mysql(conf, **kwargs)

    def select(self, conn, command: str, auto_close=True):
        """
        查询
        :param conn: 连接（MySQL 或 PostgreSQL）
        :param command: SQL语句
        :param auto_close: 是否自动关闭
        """
        # 创建一个游标对象
        return select(conn=conn, command=command, auto_close=auto_close)

    def count(self, conn, command: str):
        """
        查询
        :param conn: 连接（MySQL 或 PostgreSQL）
        :param command: SQL语句
        """
        return count(conn=conn, command=command)

    def insert_or_update(
        self,
        conn,
        table: str,
        records: list[object],
        primary_key: str = "id",
        auto_commit=True,
        auto_close=True,
    ):
        """
        数据库插入或更新
        :param conn: 连接（MySQL 或 PostgreSQL）
        :param table: 表
        :param records: 插入的记录
        :param primary_key: 主键的字段
        :param auto_commit: 是否自动提交
        :param auto_close: 是否自动关闭
        """
        insert_or_update(
            conn=conn,
            table=table,
            records=records,
            primary_key=primary_key,
            auto_commit=auto_commit,
            auto_close=auto_close,
        )
        ...

    def execute(
        self,
        conn,
        command: str,
        handle=None,
        fetchall=False,
        auto_commit=False,
        auto_close=True,
    ):
        """
        执行SQL
        :param conn: 连接（MySQL 或 PostgreSQL）
        :param command: SQL
        :param auto_commit: 是否自动提交
        :param auto_close: 是否自动关闭
        :param handle: 结果处理
        """
        execute(
            conn=conn,
            command=command,
            handle=handle,
            fetchall=fetchall,
            auto_commit=auto_commit,
            auto_close=auto_close,
        )

    def execute_sql(self, conn, command: str):
        """
        执行SQL
        :param conn:
        :param command:
        :return:
        """
        return execute_sql(conn=conn, command=command)

    def parse_cmd_query(self, lines: list[str]):
        """
        解析命令行查询记录
        :param lines: 命令行结果
        :return: 返回解析的结果
        """
        return parse_cmd_query(lines)

    def convert_to_insert_sql(self, table: str, records: list):
        """基础方法：使用字符串格式化"""

        sql_statements = []
        for record in records:
            # 处理字段和值
            columns = []
            values = []
            for key, value in record.items():
                columns.append(key)
                if value is None:
                    values.append("NULL")
                elif isinstance(value, str):
                    # 转义单引号
                    escaped_value = value.replace("'", "''")
                    values.append(f"'{escaped_value}'")
                else:
                    values.append(f"'{value}'")
            # 构建INSERT语句
            columns_str = ", ".join(columns)
            values_str = ", ".join(values)
            sql = f"INSERT INTO {table} ({columns_str}) VALUES ({values_str});"
            sql_statements.append(sql)
        return sql_statements


@singleton
class PostgresUtils(object):

    def __init__(self): ...

    def table_comment_sql(self, table, comment):
        """
        表注释
        :param table: 表名
        :param comment: 注释
        :return: 返回SQL
        """
        return pg_table_comment_sql(table, comment)

    def column_comment_sql(self, table, column, comment):
        """
        字段注释
        :param table: 表名
        :param column: 字段
        :param comment: 注释
        :return: 返回SQL
        """
        return pg_column_comment_sql(table, column, comment)

    def fk_comment_sql(self, table, fk_name, comment):
        """
        postgresql 外键注释
        :param table: 表名
        :param fk_name: 外键名
        :param comment: 注释
        :return: 返回SQL
        """
        return pg_fk_comment_sql(table, fk_name, comment)

    def idx_comment_sql(self, idx_name, comment):
        """
        索引注释
        :param idx_name: 索引名
        :param comment: 注释
        :return: 返回SQL
        """
        return pg_idx_comment_sql(idx_name, comment)

    def create_table_sql(self, table: str, columns: list):
        """
        创建表
        :param table: 表名
        :param columns: 字段，如：[('id', 'bigint PRIMARY KEY', '主键'), ('name', 'varchar(100)', '姓名')]
        :return: 返回sql [创建表的SQL，注释的SQL]
        """
        columns_sql = ",\n\t".join([" ".join([c[0], c[1]]) for c in columns])
        return [
            f"CREATE TABLE IF NOT EXISTS {table}(\n\t{columns_sql}\n);",
            ";\n".join(
                [
                    self.column_comment_sql(table, c[0], c[2])
                    for c in columns
                    if len(c) >= 3
                ]
            )
            + ";",
        ]


dbutils = DbUtils()
"""
db 工具
"""

pg_utils = PostgresUtils()
"""
postgresql 工具
"""
