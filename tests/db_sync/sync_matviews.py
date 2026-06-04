#!/usr/bin/env python3
"""
Sync PostgreSQL materialized views and their indexes from source to target.

Usage:
  python sync_matviews.py
  python sync_matviews.py --dry-run
  python sync_matviews.py --recreate
  python sync_matviews.py --matview mv_sys_depart_with_parent_info
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Iterable

from psycopg2 import sql
from psycopg2.extensions import connection as Connection

from tests.db_sync import SysEnv


@dataclass(frozen=True)
class MatviewInfo:
    schema: str
    name: str
    definition: str


@dataclass(frozen=True)
class IndexInfo:
    schema: str
    table_name: str
    index_name: str
    indexdef: str


def fetch_matviews(conn: Connection, schema: str, only_names: Iterable[str] | None = None) -> list[MatviewInfo]:
    query = """
        SELECT
            n.nspname AS schemaname,
            c.relname AS matviewname,
            pg_get_viewdef(c.oid, true) AS definition
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relkind = 'm'
          AND n.nspname = %s
    """
    params: list[object] = [schema]
    if only_names:
        names = list(only_names)
        query += " AND c.relname = ANY(%s)"
        params.append(names)
    query += " ORDER BY c.relname"

    with conn.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()

    return [MatviewInfo(schema=row[0], name=row[1], definition=row[2]) for row in rows]


def fetch_indexes(conn: Connection, schema: str, table_names: list[str]) -> list[IndexInfo]:
    if not table_names:
        return []

    query = """
        SELECT schemaname, tablename, indexname, indexdef
        FROM pg_indexes
        WHERE schemaname = %s
          AND tablename = ANY(%s)
        ORDER BY tablename, indexname
    """
    with conn.cursor() as cur:
        cur.execute(query, (schema, table_names))
        rows = cur.fetchall()

    return [
        IndexInfo(schema=row[0], table_name=row[1], index_name=row[2], indexdef=row[3])
        for row in rows
    ]


def matview_exists(conn: Connection, schema: str, name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM pg_matviews
            WHERE schemaname = %s AND matviewname = %s
            """,
            (schema, name),
        )
        return cur.fetchone() is not None


def index_exists(conn: Connection, schema: str, index_name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM pg_indexes
            WHERE schemaname = %s AND indexname = %s
            """,
            (schema, index_name),
        )
        return cur.fetchone() is not None


def drop_matview(conn: Connection, schema: str, name: str, dry_run: bool) -> None:
    stmt = sql.SQL("DROP MATERIALIZED VIEW IF EXISTS {}.{} CASCADE").format(
        sql.Identifier(schema),
        sql.Identifier(name),
    )
    print(f"  DROP MATERIALIZED VIEW {schema}.{name}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(stmt)
        conn.commit()


def create_matview(conn: Connection, matview: MatviewInfo, dry_run: bool) -> None:
    stmt = sql.SQL("CREATE MATERIALIZED VIEW {}.{} AS\n{}").format(
        sql.Identifier(matview.schema),
        sql.Identifier(matview.name),
        sql.SQL(matview.definition),
    )
    print(f"  CREATE MATERIALIZED VIEW {matview.schema}.{matview.name}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(stmt)
        conn.commit()


def create_index(conn: Connection, index: IndexInfo, dry_run: bool) -> None:
    print(f"  {index.indexdef}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(index.indexdef)
        conn.commit()


def refresh_matview(conn: Connection, schema: str, name: str, dry_run: bool) -> None:
    stmt = sql.SQL("REFRESH MATERIALIZED VIEW {}.{}").format(
        sql.Identifier(schema),
        sql.Identifier(name),
    )
    print(f"  REFRESH MATERIALIZED VIEW {schema}.{name}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(stmt)
        conn.commit()


def sync_matviews(
    source: SysEnv.DbConfig,
    target: SysEnv.DbConfig,
    schema: str,
    only_names: list[str] | None,
    dry_run: bool,
    recreate: bool,
    refresh: bool,
) -> int:
    source_conn = source.connect()
    target_conn = target.connect()
    errors = 0

    try:
        matviews = fetch_matviews(source_conn, schema, only_names)
        if not matviews:
            print(f"No materialized views found in schema '{schema}'.")
            return 0

        print(f"Found {len(matviews)} materialized view(s) on source:")
        for mv in matviews:
            print(f"  - {mv.schema}.{mv.name}")

        print("\n[1/3] Sync materialized views")
        for mv in matviews:
            print(f"\n=> {mv.schema}.{mv.name}")
            try:
                exists = matview_exists(target_conn, mv.schema, mv.name)
                if exists and recreate:
                    drop_matview(target_conn, mv.schema, mv.name, dry_run)
                    exists = False

                if exists:
                    print("  SKIP: already exists on target")
                else:
                    create_matview(target_conn, mv, dry_run)
            except Exception as exc:
                errors += 1
                target_conn.rollback()
                print(f"  ERROR creating materialized view: {exc}", file=sys.stderr)

        index_names = [mv.name for mv in matviews]
        indexes = fetch_indexes(source_conn, schema, index_names)

        print(f"\n[2/3] Sync indexes ({len(indexes)} found on source)")
        for index in indexes:
            print(f"\n=> {index.index_name} ON {index.schema}.{index.table_name}")
            try:
                if not matview_exists(target_conn, index.schema, index.table_name):
                    errors += 1
                    print(
                        f"  ERROR: materialized view {index.schema}.{index.table_name} "
                        "does not exist on target",
                        file=sys.stderr,
                    )
                    continue

                if index_exists(target_conn, index.schema, index.index_name):
                    print("  SKIP: index already exists on target")
                    continue

                create_index(target_conn, index, dry_run)
            except Exception as exc:
                errors += 1
                target_conn.rollback()
                print(f"  ERROR creating index: {exc}", file=sys.stderr)

        if refresh:
            print("\n[3/3] Refresh materialized views")
            for mv in matviews:
                if not matview_exists(target_conn, mv.schema, mv.name) and dry_run:
                    print(f"  SKIP refresh (dry-run): {mv.schema}.{mv.name}")
                    continue
                if not matview_exists(target_conn, mv.schema, mv.name):
                    errors += 1
                    print(f"  ERROR refresh skipped, MV missing: {mv.schema}.{mv.name}", file=sys.stderr)
                    continue
                try:
                    refresh_matview(target_conn, mv.schema, mv.name, dry_run)
                except Exception as exc:
                    errors += 1
                    target_conn.rollback()
                    print(f"  ERROR refreshing materialized view: {exc}", file=sys.stderr)
        else:
            print("\n[3/3] Refresh skipped (use --refresh to populate data)")

    finally:
        source_conn.close()
        target_conn.close()

    return errors


def main() -> None:
    args = SysEnv.parse_args()
    source, target = SysEnv.build_configs(args)

    print("Source:", f"{source.host}:{source.port}/{source.database}")
    print("Target:", f"{target.host}:{target.port}/{target.database}")
    print("Schema:", source.schema)
    if args.dry_run:
        print("Mode: DRY RUN")

    only_names = args.matview or None
    errors = sync_matviews(
        source=source,
        target=target,
        schema=source.schema,
        only_names=only_names,
        dry_run=args.dry_run,
        recreate=args.recreate,
        refresh=args.refresh,
    )

    if errors:
        print(f"\nFinished with {errors} error(s).", file=sys.stderr)
        sys.exit(1)

    print("\nDone.")


if __name__ == "__main__":
    main()
