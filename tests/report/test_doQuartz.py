#!/usr/bin/env python3
"""
循环调用 doQuartz 接口:
  http://pr.sensecho.com/support/api/report/doQuartz?reportId=<id>

用法:
  python do_quartz.py
  python do_quartz.py 101 102 103
  python do_quartz.py --ids 101,102,103
  python do_quartz.py --file report_ids.txt
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "http://pr.sensecho.com/support/api/report/doQuartz"

# 默认 reportId 列表，按需修改
REPORT_IDS: list[str] = [
""
]


def call_do_quartz(report_id: str, timeout: float = 30.0) -> tuple[int, str]:
    params = urllib.parse.urlencode({"reportId": report_id})
    url = f"{BASE_URL}?{params}"

    req = urllib.request.Request(url, method="POST")
    req.add_header("Accept", "application/json")

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        return resp.status, body


def parse_ids_from_file(path: Path) -> list[str]:
    ids: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        ids.append(line)
    return ids


def collect_report_ids(args: argparse.Namespace) -> list[str]:
    if args.file:
        return parse_ids_from_file(Path(args.file))
    if args.ids:
        return [x.strip() for x in args.ids.split(",") if x.strip()]
    if args.report_ids:
        return [str(x) for x in args.report_ids]
    return REPORT_IDS


def main() -> int:
    parser = argparse.ArgumentParser(description="循环调用 doQuartz 接口")
    parser.add_argument(
        "report_ids",
        nargs="*",
        help="reportId 列表，例如: python do_quartz.py 101 102",
    )
    parser.add_argument("--ids", help="逗号分隔的 reportId，例如: 101,102,103")
    parser.add_argument("--file", help="从文本文件读取 reportId，每行一个")
    parser.add_argument("--timeout", type=float, default=30.0, help="请求超时秒数，默认 30")
    parser.add_argument("--delay", type=float, default=0.5, help="每次请求间隔秒数，默认 0.5")
    args = parser.parse_args()

    report_ids = collect_report_ids(args)
    if not report_ids:
        print("未提供 reportId，请在 REPORT_IDS 中配置或传入参数。", file=sys.stderr)
        return 1

    ok_count = 0
    fail_count = 0
    total = len(report_ids)

    print(f"开始调用，共 {total} 个 reportId\n")

    for index, report_id in enumerate(report_ids, start=1):
        prefix = f"[{index}/{total}] reportId={report_id}"
        try:
            status, body = call_do_quartz(report_id, timeout=args.timeout)
            ok_count += 1
            preview = body.replace("\n", " ")
            if len(preview) > 300:
                preview = preview[:300] + "..."
            print(f"{prefix} -> HTTP {status}: {preview}")

            # 若是 JSON，尝试格式化打印
            try:
                data = json.loads(body)
                print(f"  JSON: {json.dumps(data, ensure_ascii=False)}")
            except json.JSONDecodeError:
                pass

            time.sleep(5)

        except urllib.error.HTTPError as e:
            fail_count += 1
            err_body = e.read().decode("utf-8", errors="replace")
            print(f"{prefix} -> HTTP 错误 {e.code}: {err_body[:300]}", file=sys.stderr)

        except urllib.error.URLError as e:
            fail_count += 1
            print(f"{prefix} -> 网络错误: {e.reason}", file=sys.stderr)

        except Exception as e:
            fail_count += 1
            print(f"{prefix} -> 失败: {e}", file=sys.stderr)

        if index < total and args.delay > 0:
            time.sleep(args.delay)

    print(f"\n完成: 成功 {ok_count}, 失败 {fail_count}, 总计 {total}")
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
