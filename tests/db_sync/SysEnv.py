
from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

import psycopg2
from psycopg2.extensions import connection as Connection

from pylib import utils

cfg = utils.load_config(names=f'{os.getcwd()}/conf.ini', dev=True)
src_cfg = cfg['src']
dest_cfg = cfg['dest']

@dataclass(frozen=True)
class DbConfig:
    host: str
    port: int
    database: str
    user: str
    password: str
    schema: str

    def connect(self) -> Connection:
        return psycopg2.connect(
            host=self.host,
            port=self.port,
            dbname=self.database,
            user=self.user,
            password=self.password,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync PostgreSQL functions and dependent triggers between databases.",
    )
    parser.add_argument("--source-host", default=os.getenv("PG_SOURCE_HOST", src_cfg['host']))
    parser.add_argument("--source-port", type=int, default=int(os.getenv("PG_SOURCE_PORT", src_cfg['port'])))
    parser.add_argument("--source_database", default=os.getenv("PG_DATABASE", src_cfg['db']))
    parser.add_argument("--source_user", default=os.getenv("PG_USER", src_cfg['username']))
    parser.add_argument("--source_password", default=os.getenv("PG_PASSWORD", src_cfg['password']), help="Database password.")
    parser.add_argument("--source_schema", default=os.getenv("PG_SCHEMA", src_cfg['schema']))
    parser.add_argument("--target-host", default=os.getenv("PG_TARGET_HOST", dest_cfg['host']))
    parser.add_argument("--target-port", type=int, default=int(os.getenv("PG_TARGET_PORT", dest_cfg['port'])))
    parser.add_argument("--target_database", default=os.getenv("PG_DATABASE", dest_cfg['db']))
    parser.add_argument("--target_user", default=os.getenv("PG_USER", dest_cfg['username']))
    parser.add_argument("--target_password", default=os.getenv("PG_PASSWORD", dest_cfg['password']), help="Database password.")
    parser.add_argument("--target_schema", default=os.getenv("PG_SCHEMA", dest_cfg['schema']))
    parser.add_argument(
        "--function",
        action="append",
        default=[],
        help="Only sync specified function name(s), e.g. update_hs_cpet_filter",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print actions without executing on target.")
    parser.add_argument(
        "--include-extension",
        action="store_true",
        help="Also sync extension-owned functions (ltree/hstore/uuid-ossp/...); not recommended.",
    )
    parser.add_argument(
        "--matview",
        action="append",
        default=[],
        help="Only sync specified materialized view name(s), e.g. mv_sys_depart_with_parent_info",
    )
    parser.add_argument(
        "--recreate",
        action="store_true",
        help="Drop and recreate materialized views that already exist on target.",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Refresh materialized views on target after sync.",
    )
    return parser.parse_args()

def build_configs(args: argparse.Namespace) -> tuple[DbConfig, DbConfig]:
    source = DbConfig(
        host=args.source_host,
        port=args.source_port,
        database=args.source_database,
        user=args.source_user,
        password=args.source_password,
        schema=args.source_schema,
    )
    target = DbConfig(
        host=args.target_host,
        port=args.target_port,
        database=args.target_database,
        user=args.target_user,
        password=args.target_password,
        schema=args.target_schema,
    )
    return source, target

