"""터미널 명령: pickle ask / list / show / cancel / ping / config / setup / doctor / mcp."""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import List, Optional

from . import __version__, config, wizard
from .client import DONE, Bridge, BridgeError, status_ko

TIMEOUT_EXIT = 3
FAILED_EXIT = 2


def err(msg: str) -> None:
    print(msg, file=sys.stderr)


def print_row(row: dict) -> None:
    print("id      : %s" % row.get("id"))
    print("요청    : %s" % row.get("task"))
    print("상태    : %s" % status_ko(row.get("status")))
    print("등록    : %s" % row.get("createdAt"))
    if row.get("reply"):
        print("\n[피클 답변]\n%s" % row.get("reply"))
    if row.get("result"):
        print("\n[상세 결과]\n%s" % row.get("result"))


# ---------------------------------------------------------------- commands
def cmd_setup(args) -> int:
    return wizard.run(out_dir=args.out)


def cmd_config(args) -> int:
    if not args.url and not args.token:
        data = config.masked()
        if not data:
            err("설정 없음: %s\npickle setup 으로 시작하세요." % config.config_path())
            return 1
        print(json.dumps(data, indent=2, ensure_ascii=False))
        print("\n경로: %s" % config.config_path())
        return 0
    path = config.save(url=args.url, token=args.token)
    print("저장했습니다: %s" % path)
    return 0


def cmd_prompt(args) -> int:
    text = wizard.render_prompt(args.sheet)
    if args.copy and wizard.copy_to_clipboard(text):
        print("클립보드에 복사했습니다. 피클 앱 대화창에 붙여넣으세요.\n", file=sys.stderr)
    print(text)
    return 0


def cmd_ping(args) -> int:
    info = Bridge().ping()
    print("연결 OK (sheet=%s)" % info.get("sheet"))
    return 0


def cmd_ask(args) -> int:
    task = " ".join(args.task).strip()
    if not task:
        err('요청이 비어 있습니다. 예: pickle ask "내일 회의록 정리해줘"')
        return 1
    bridge = Bridge()
    row = bridge.add(task, category=args.category)
    task_id = row["id"]
    err("접수됨 · id=%s · 상태=%s" % (task_id, status_ko(row.get("status"))))
    if args.no_wait:
        print(task_id)
        return 0

    deadline = time.time() + args.wait
    last: Optional[str] = None
    while time.time() < deadline:
        time.sleep(args.interval)
        cur = bridge.get(task_id) or {}
        state = str(cur.get("status", "")).strip()
        if state != last:
            err("  … 상태=%s" % status_ko(state))
            last = state
        if state in DONE:
            if args.json:
                print(json.dumps(cur, ensure_ascii=False, indent=2))
            else:
                print_row(cur)
            return 0 if state in ("done", "완료") else FAILED_EXIT
    err("시간 초과(%ss). 진행중일 수 있습니다: pickle show %s" % (args.wait, task_id))
    return TIMEOUT_EXIT


def cmd_list(args) -> int:
    rows = Bridge().rows(args.limit)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0
    if not rows:
        print("작업 없음")
        return 0
    for row in rows:
        reply = str(row.get("reply") or "").replace("\n", " ")[:60]
        created = str(row.get("createdAt") or "").replace("T", " ")[:16]
        print("%s  %-4s  %s  %s" % (row.get("id"), status_ko(row.get("status")), created, str(row.get("task"))[:40]))
        if reply:
            print("          ↳ %s" % reply)
    return 0


def cmd_show(args) -> int:
    row = Bridge().get(args.id)
    if not row:
        err("id 를 찾을 수 없습니다: %s" % args.id)
        return 1
    if args.json:
        print(json.dumps(row, ensure_ascii=False, indent=2))
    else:
        print_row(row)
    return 0


def cmd_cancel(args) -> int:
    row = Bridge().cancel(args.id) or {}
    print("취소 표시됨 · id=%s · 상태=%s" % (args.id, status_ko(row.get("status"))))
    return 0


def cmd_doctor(args) -> int:
    ok = True
    path = config.config_path()
    print("설정 파일 : %s %s" % (path, "있음" if path.exists() else "없음"))
    try:
        cfg = config.load()
    except config.ConfigError as exc:
        err(str(exc))
        return 1
    print("웹앱 URL  : %s..." % cfg["url"][:60])
    try:
        info = Bridge().ping()
        print("연결      : OK (sheet=%s)" % info.get("sheet"))
    except BridgeError as exc:
        print("연결      : 실패 — %s" % exc)
        return 1
    try:
        rows = Bridge().rows(50)
        pending = [r for r in rows if str(r.get("status")).strip() == "pending"]
        running = [r for r in rows if str(r.get("status")).strip() == "running"]
        print("최근 작업 : %d건 (대기 %d, 진행중 %d)" % (len(rows), len(pending), len(running)))
        if pending:
            oldest = pending[-1]
            print("  ⚠ 대기 작업이 남아 있습니다: %s — 폰 피클이 시트를 확인 중인지(5분 스케줄) 확인하세요." % oldest.get("id"))
        if pending or running:
            ok = False
    except BridgeError as exc:
        print("조회      : 실패 — %s" % exc)
        return 1
    print("\n결과: %s" % ("정상" if ok else "확인 필요"))
    return 0 if ok else 0


def cmd_mcp(args) -> int:
    from .mcp import main as mcp_main

    return mcp_main()


# ---------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pickle",
        description="피클(Pickle) 모바일 AI 비서에게 터미널·AI 에이전트에서 일 맡기기",
        epilog="처음이면: pickle setup",
    )
    parser.add_argument("--version", action="version", version="pickle-bridge %s" % __version__)
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("setup", help="처음 설정 마법사 (시트·웹앱·토큰)")
    p.add_argument("--out", help="Code.gs 를 만들 폴더 (기본: 현재 폴더)")
    p.set_defaults(func=cmd_setup)

    p = sub.add_parser("config", help="URL/TOKEN 저장 또는 확인")
    p.add_argument("--url")
    p.add_argument("--token")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("prompt", help="피클 앱에 붙여넣을 연결 문장 출력")
    p.add_argument("--sheet", help="구글 시트 URL")
    p.add_argument("--copy", action="store_true", help="클립보드에도 복사")
    p.set_defaults(func=cmd_prompt)

    p = sub.add_parser("ping", help="연결 확인")
    p.set_defaults(func=cmd_ping)

    p = sub.add_parser("ask", help="일 맡기고 결과 기다리기")
    p.add_argument("task", nargs="+")
    p.add_argument("--no-wait", action="store_true", help="접수만 하고 id 출력")
    p.add_argument("--wait", type=int, default=900, help="최대 대기 초 (기본 900)")
    p.add_argument("--interval", type=float, default=20.0, help="확인 주기 초 (기본 20)")
    p.add_argument("--category", default="task", choices=["task", "briefing", "idea", "quick_action"])
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("list", help="최근 작업 목록")
    p.add_argument("--limit", type=int, default=15)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("show", help="작업 하나 보기")
    p.add_argument("id")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("cancel", help="대기 작업 취소 표시")
    p.add_argument("id")
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("doctor", help="설정·연결·대기 작업 점검")
    p.set_defaults(func=cmd_doctor)

    p = sub.add_parser("mcp", help="MCP 서버 실행(에이전트 연동)")
    p.set_defaults(func=cmd_mcp)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    try:
        return args.func(args)
    except config.ConfigError as exc:
        err(str(exc))
        return 1
    except BridgeError as exc:
        err(str(exc))
        return 1
    except KeyboardInterrupt:
        err("\n중단했습니다.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
