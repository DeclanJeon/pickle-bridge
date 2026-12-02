"""Apps Script 웹앱을 흉내내는 로컬 목 서버 + 설정 픽스처."""
from __future__ import annotations

import json
import threading
import urllib.parse
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from pickle_bridge import config

TOKEN = "test-token"


class _State:
    def __init__(self) -> None:
        self.rows: dict = {}
        self.polls: dict = {}
        self.fail_next: bool = False


def _make_handler(state: _State):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # 조용히
            pass

        def do_GET(self):  # noqa: N802
            q = {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).items()}
            if q.get("token") != TOKEN:
                return self._json({"ok": False, "error": "unauthorized"})
            action = q.get("action", "list")
            if action == "ping":
                return self._json({"ok": True, "pong": True, "sheet": "Tasks"})
            if action == "add":
                rid = uuid.uuid4().hex[:8]
                state.polls[rid] = 0
                state.rows[rid] = {
                    "row": len(state.rows) + 2,
                    "id": rid,
                    "task": q.get("task"),
                    "status": "pending",
                    "category": q.get("category", "task"),
                    "reply": "",
                    "result": "",
                    "createdAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
                return self._json({"ok": True, "row": state.rows[rid]})
            if action == "get":
                row = state.rows.get(q.get("id"))
                if not row:
                    return self._json({"ok": True, "row": None})
                state.polls[row["id"]] = state.polls.get(row["id"], 0) + 1
                if state.polls[row["id"]] == 1:
                    row["status"] = "running"
                elif state.polls[row["id"]] >= 2:
                    row["status"] = "done"
                    row["reply"] = "처리 완료했습니다."
                    row["result"] = "1. 요약\n2. 링크 https://example.com"
                return self._json({"ok": True, "row": row})
            if action == "cancel":
                row = state.rows.get(q.get("id"))
                if row:
                    row["status"] = "failed"
                    row["reply"] = "PC에서 취소"
                return self._json({"ok": True, "row": row})
            if action == "list":
                return self._json({"ok": True, "rows": list(state.rows.values())[::-1]})
            return self._json({"ok": False, "error": "unknown action: %s" % action})

        def _json(self, obj):
            body = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


@pytest.fixture()
def bridge_server(tmp_path, monkeypatch):
    """목 서버를 띄우고, 설정 파일을 임시 폴더에 심는다."""
    state = _State()
    server = HTTPServer(("127.0.0.1", 0), _make_handler(state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = "http://127.0.0.1:%d/exec" % server.server_port

    monkeypatch.setenv("PICKLE_BRIDGE_HOME", str(tmp_path / "cfg"))
    config.save(url=url, token=TOKEN)

    yield {"url": url, "state": state}

    server.shutdown()
    server.server_close()
