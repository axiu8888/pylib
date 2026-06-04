#!/usr/bin/env python3
"""
Sync PostgreSQL functions and their dependent triggers from source to target.

Handles the common sync error:
  cannot drop function ... because other objects depend on it (trigger ...)

Workflow per function:
  1. Drop dependent triggers on target
  2. CREATE OR REPLACE function from source definition
  3. Recreate triggers from source definition

Extension-owned functions (ltree, hstore, uuid-ossp, tablefunc, ...) are skipped by default.

Usage:
  python sync_functions.py --function update_hs_cpet_filter
  python sync_functions.py
  python sync_functions.py --dry-run
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Iterable

from psycopg2 import sql
from psycopg2.extensions import connection as Connection

from tests.db_sync import SysEnv


@dataclass(frozen=True)
class FunctionInfo:
    schema: str
    name: str
    identity_args: str
    definition: str


@dataclass(frozen=True)
class TriggerInfo:
    schema: str
    table_name: str
    trigger_name: str
    definition: str


def fetch_functions(
    conn: Connection,
    schema: str,
    only_names: Iterable[str] | None = None,
    include_extension: bool = False,
) -> list[FunctionInfo]:
    query = """
        SELECT
            n.nspname,
            p.proname,
            pg_get_function_identity_arguments(p.oid),
            pg_get_functiondef(p.oid)
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = %s
          AND p.prokind = 'f'
    """
    if not include_extension:
        # Skip functions owned by CREATE EXTENSION (ltree, hstore, uuid-ossp, tablefunc, ...)
        query += """
          AND NOT EXISTS (
              SELECT 1
              FROM pg_depend d
              WHERE d.objid = p.oid
                AND d.deptype = 'e'
          )
        """
    params: list[object] = [schema]
    if only_names:
        query += " AND p.proname = ANY(%s)"
        params.append(list(only_names))
    query += " ORDER BY p.proname, pg_get_function_identity_arguments(p.oid)"

    with conn.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()

    return [
        FunctionInfo(schema=row[0], name=row[1], identity_args=row[2], definition=row[3])
        for row in rows
    ]


def fetch_triggers_for_function(conn: Connection, schema: str, func: FunctionInfo) -> list[TriggerInfo]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                ns.nspname,
                c.relname,
                t.tgname,
                pg_get_triggerdef(t.oid, true)
            FROM pg_proc p
            JOIN pg_namespace fn ON fn.oid = p.pronamespace
            JOIN pg_trigger t ON t.tgfoid = p.oid
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace ns ON ns.oid = c.relnamespace
            WHERE fn.nspname = %s
              AND p.proname = %s
              AND pg_get_function_identity_arguments(p.oid) = %s
              AND NOT t.tgisinternal
            ORDER BY ns.nspname, c.relname, t.tgname
            """,
            (schema, func.name, func.identity_args),
        )
        rows = cur.fetchall()

    return [
        TriggerInfo(schema=row[0], table_name=row[1], trigger_name=row[2], definition=row[3])
        for row in rows
    ]


def function_exists(conn: Connection, func: FunctionInfo) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = %s
              AND p.proname = %s
              AND pg_get_function_identity_arguments(p.oid) = %s
            """,
            (func.schema, func.name, func.identity_args),
        )
        return cur.fetchone() is not None


def trigger_exists(conn: Connection, trigger: TriggerInfo) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = %s
              AND c.relname = %s
              AND t.tgname = %s
              AND NOT t.tgisinternal
            """,
            (trigger.schema, trigger.table_name, trigger.trigger_name),
        )
        return cur.fetchone() is not None


def drop_trigger(conn: Connection, trigger: TriggerInfo, dry_run: bool) -> None:
    stmt = sql.SQL("DROP TRIGGER IF EXISTS {} ON {}.{}").format(
        sql.Identifier(trigger.trigger_name),
        sql.Identifier(trigger.schema),
        sql.Identifier(trigger.table_name),
    )
    print(f"  DROP TRIGGER {trigger.trigger_name} ON {trigger.schema}.{trigger.table_name}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(stmt)
        conn.commit()


def replace_function(conn: Connection, func: FunctionInfo, dry_run: bool) -> None:
    """Apply source definition via CREATE OR REPLACE (keeps dependent views/defaults)."""
    signature = f"{func.schema}.{func.name}({func.identity_args})"
    print(f"  CREATE OR REPLACE FUNCTION {signature}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(func.definition)
        conn.commit()


def drop_function(conn: Connection, func: FunctionInfo, dry_run: bool) -> None:
    if func.identity_args:
        stmt = sql.SQL("DROP FUNCTION IF EXISTS {}.{}({})").format(
            sql.Identifier(func.schema),
            sql.Identifier(func.name),
            sql.SQL(func.identity_args),
        )
    else:
        stmt = sql.SQL("DROP FUNCTION IF EXISTS {}.{}()").format(
            sql.Identifier(func.schema),
            sql.Identifier(func.name),
        )
    signature = f"{func.schema}.{func.name}({func.identity_args})"
    print(f"  DROP FUNCTION {signature}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(stmt)
        conn.commit()


def create_trigger(conn: Connection, trigger: TriggerInfo, dry_run: bool) -> None:
    print(f"  {trigger.definition}")
    if not dry_run:
        with conn.cursor() as cur:
            cur.execute(trigger.definition)
        conn.commit()


def sync_one_function(
    source_conn: Connection,
    target_conn: Connection,
    func: FunctionInfo,
    dry_run: bool,
) -> int:
    errors = 0
    signature = f"{func.schema}.{func.name}({func.identity_args})"
    print(f"\n=> {signature}")

    source_triggers = fetch_triggers_for_function(source_conn, func.schema, func)
    target_triggers = fetch_triggers_for_function(target_conn, func.schema, func)

    if source_triggers:
        print(f"  Source triggers: {len(source_triggers)}")
        for trg in source_triggers:
            print(f"    - {trg.trigger_name} ON {trg.schema}.{trg.table_name}")
    else:
        print("  Source triggers: none")

    print("  [1/3] Drop dependent triggers on target")
    for trigger in target_triggers:
        try:
            drop_trigger(target_conn, trigger, dry_run)
        except Exception as exc:
            errors += 1
            target_conn.rollback()
            print(f"  ERROR dropping trigger: {exc}", file=sys.stderr)

    print("  [2/3] Replace function on target (CREATE OR REPLACE)")
    try:
        replace_function(target_conn, func, dry_run)
    except Exception as exc:
        errors += 1
        target_conn.rollback()
        print(f"  ERROR replacing function: {exc}", file=sys.stderr)
        if function_exists(target_conn, func):
            print(
                "  HINT: signature may have changed; drop the old overload manually, "
                "or use --include-extension only when you really intend to replace extension objects.",
                file=sys.stderr,
            )
        return errors

    print("  [3/3] Recreate triggers from source")
    for trigger in source_triggers:
        try:
            if trigger_exists(target_conn, trigger) and not dry_run:
                drop_trigger(target_conn, trigger, dry_run=False)
            create_trigger(target_conn, trigger, dry_run)
        except Exception as exc:
            errors += 1
            target_conn.rollback()
            print(f"  ERROR creating trigger {trigger.trigger_name}: {exc}", file=sys.stderr)

    return errors


def count_skipped_extension_functions(
    conn: Connection,
    schema: str,
    only_names: list[str] | None,
) -> int:
    all_funcs = fetch_functions(conn, schema, only_names, include_extension=True)
    user_funcs = fetch_functions(conn, schema, only_names, include_extension=False)
    return len(all_funcs) - len(user_funcs)


def sync_functions(
    source: SysEnv.DbConfig,
    target: SysEnv.DbConfig,
    only_names: list[str] | None,
    dry_run: bool,
    include_extension: bool = False,
) -> int:
    source_conn = source.connect()
    target_conn = target.connect()
    errors = 0

    try:
        skipped = 0 if include_extension else count_skipped_extension_functions(
            source_conn, source.schema, only_names
        )
        functions = fetch_functions(
            source_conn, source.schema, only_names, include_extension=include_extension
        )
        if not functions:
            print(f"No functions found in schema '{source.schema}'.")
            return 0

        if skipped:
            print(f"Skipped {skipped} extension-owned function(s) (ltree/hstore/uuid-ossp/tablefunc, ...).")
            print("Ensure target DB has matching extensions: CREATE EXTENSION IF NOT EXISTS ...;")

        print(f"Found {len(functions)} function(s) on source:")
        for func in functions:
            print(f"  - {func.schema}.{func.name}({func.identity_args})")

        for func in functions:
            errors += sync_one_function(source_conn, target_conn, func, dry_run)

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

    only_names = args.function or None
    errors = sync_functions(
        source=source,
        target=target,
        only_names=only_names,
        dry_run=args.dry_run,
        include_extension=args.include_extension,
    )

    if errors:
        print(f"\nFinished with {errors} error(s).", file=sys.stderr)
        sys.exit(1)

    print("\nDone.")


if __name__ == "__main__":
    main()
