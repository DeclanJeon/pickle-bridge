"""`pickle setup` 마법사와 공용 문자열/클립보드 도우미."""
from __future__ import annotations

import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

from . import config
from .client import Bridge, BridgeError

ASSETS = Path(__file__).resolve().parent / "assets"
PLACEHOLDER_SHEET = "<시트 링크>"


def read_asset(name: str) -> str:
    return (ASSETS / name).read_text(encoding="utf-8")


def render_script(token: str) -> str:
    """TOKEN 이 채워진 Code.gs 본문."""
    return read_asset("Code.gs").replace("{{TOKEN}}", token)


def render_prompt(sheet_url: Optional[str] = None) -> str:
    return read_asset("prompt.txt").replace("{{SHEET_URL}}", sheet_url or PLACEHOLDER_SHEET)


def copy_to_clipboard(text: str) -> bool:
    """OS 별 클립보드 명령을 시도. 실패하면 False."""
    if os.name == "nt":
        candidates = [["clip"]]
    elif sys.platform == "darwin":
        candidates = [["pbcopy"]]
    else:
        candidates = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for cmd in candidates:
        if shutil.which(cmd[0]) is None:
            continue
        try:
            subprocess.run(cmd, input=text.encode("utf-8"), check=True, timeout=5)
            return True
        except (subprocess.SubprocessError, OSError):
            continue
    return False


def _ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def run(out_dir: Optional[str] = None) -> int:
    if not sys.stdin.isatty():
        print(
            "대화형 설정은 터미널에서 실행해 주세요.\n"
            "비대화형이면: pickle config --url '<배포URL>' --token '<TOKEN>'\n"
            "Code.gs 가 필요하면: pickle setup --out .  (터미널에서)",
            file=sys.stderr,
        )
        return 1

    token = secrets.token_hex(24)
    target = Path(out_dir or ".").expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    script_path = target / "Code.gs"
    script_path.write_text(render_script(token), encoding="utf-8")
    try:
        os.chmod(script_path, 0o600)
    except OSError:
        pass

    print("=" * 66)
    print(" 피클(Pickle) CLI 브리지 설치 — 4단계")
    print("=" * 66)
    print("\n[1] 구글 시트 만들기")
    print("    https://sheets.new 를 열어 새 스프레드시트를 만드세요.")
    print("    시트 이름은 자유. 탭 이름을 'Tasks' 로 바꾸면 더 좋습니다(없으면 자동 생성).")
    print("\n[2] Apps Script 붙여넣기")
    print("    시트에서 확장 프로그램 > Apps Script 를 열고 기본 코드를 지운 뒤,")
    print("    아래 파일 내용 전체를 붙여넣으세요:  %s" % script_path)
    print("\n[3] 웹 앱으로 배포")
    print("    배포 > 새 배포 > 유형: 웹 앱")
    print("      · 다음 사용자로 실행: 나")
    print("      · 액세스 권한: 모든 사용자")
    print("    배포 후 나오는 .../exec 주소를 복사하세요.")
    print("\n    ※ 처음 한 번은 브라우저에서 그 주소를 열어 '허용'을 눌러야 합니다.")
    print("\n[4] 주소 입력")
    url = _ask("\n배포 URL(.../exec): ")
    if not url:
        print("URL 이 없습니다. 나중에: pickle config --url '<배포URL>' --token '%s'" % token, file=sys.stderr)
        return 1
    if not url.startswith("https://"):
        print("https:// 로 시작하는 주소를 넣어 주세요.", file=sys.stderr)
        return 1

    print("\n연결 확인 중…")
    try:
        info = Bridge(url=url, token=token).ping()
    except BridgeError as exc:
        print("실패: %s" % exc, file=sys.stderr)
        print("배포 액세스가 '모든 사용자'인지, 브라우저에서 '허용'을 눌렀는지 확인하세요.", file=sys.stderr)
        print("(나중에 다시: pickle config --url '%s' --token '%s')" % (url, token), file=sys.stderr)
        return 1

    path = config.save(url=url, token=token)
    print("연결 OK (sheet=%s) · 설정 저장: %s" % (info.get("sheet"), path))

    sheet = _ask("\n구글 시트 주소(엔터=나중에): ")
    prompt = render_prompt(sheet or None)
    if copy_to_clipboard(prompt):
        print("\n피클 앱에 붙여넣을 문장을 클립보드에 복사했습니다.")
    else:
        print("\n아래 문장을 피클 앱 대화창에 붙여넣으세요:\n")
    print("-" * 66)
    print(prompt)
    print("-" * 66)
    print("\n피클이 '5분마다 확인하겠다'고 답하면 끝입니다. 확인: pickle ping, 테스트: pickle ask \"안녕\"")
    return 0
