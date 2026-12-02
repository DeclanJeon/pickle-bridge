"""Apps Script 웹앱 HTTP 클라이언트 (표준 라이브러리만 사용)."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

from . import config

DONE = {"done", "failed", "완료", "실패"}
STATUS_KO = {"pending": "대기", "running": "진행중", "done": "완료", "failed": "실패"}
UA = "pickle-bridge-cli/0.1"


class BridgeError(Exception):
    """서버/네트워크/권한 오류."""


def status_ko(value: Any) -> str:
    text = str(value or "").strip()
    return STATUS_KO.get(text, text)


class Bridge:
    """웹앱 API 래퍼. 설정은 config 모듈에서 읽는다."""

    def __init__(self, url: Optional[str] = None, token: Optional[str] = None, timeout: float = 45) -> None:
        if url or token:
            cfg = {}
            try:
                cfg = config.load()
            except config.ConfigError:
                pass
            self.url = (url or cfg.get("url") or "").strip()
            self.token = (token or cfg.get("token") or "").strip()
            if not self.url or not self.token:
                raise config.ConfigError("url/token 이 필요합니다.")
        else:
            cfg = config.load()
            self.url, self.token = cfg["url"], cfg["token"]
        self.timeout = timeout

    def call(self, action: str, **params) -> dict:
        query = {"action": action, "token": self.token}
        query.update({k: v for k, v in params.items() if v is not None})
        sep = "&" if "?" in self.url else "?"
        full = self.url + sep + urllib.parse.urlencode(query)
        req = urllib.request.Request(full, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            raise BridgeError(
                "HTTP %s — 웹앱 배포 액세스가 '모든 사용자(Anyone)'인지 확인하세요." % exc.code
            ) from exc
        except urllib.error.URLError as exc:
            raise BridgeError("연결 실패: %s (인터넷/URL 확인)" % exc.reason) from exc
        if not raw.lstrip().startswith("{"):
            raise BridgeError(
                "JSON 이 아닌 응답을 받았습니다(권한 승인 필요).\n"
                "브라우저에서 배포 URL을 열어 '허용'을 한 번 눌러 주세요."
            )
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BridgeError("응답 파싱 실패: %s" % exc) from exc
        if not data.get("ok"):
            raise BridgeError("API 오류: %s" % data.get("error"))
        return data

    # --- 편의 메서드 -------------------------------------------------
    def ping(self) -> dict:
        return self.call("ping")

    def add(self, task: str, category: str = "task") -> dict:
        return self.call("add", task=task, category=category)["row"]

    def get(self, task_id: str) -> Optional[dict]:
        return self.call("get", id=task_id).get("row")

    def rows(self, limit: int = 15) -> list:
        return self.call("list", limit=limit)["rows"]

    def cancel(self, task_id: str) -> Optional[dict]:
        return self.call("cancel", id=task_id).get("row")
