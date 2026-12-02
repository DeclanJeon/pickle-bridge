"""pickle-bridge 동작 테스트 (실제 구글 없이 목 웹앱으로)."""
from __future__ import annotations

import json
import os

import pytest

from pickle_bridge import cli, config, wizard
from pickle_bridge.client import Bridge, BridgeError, status_ko


def test_ping(bridge_server):
    assert Bridge().ping()["sheet"] == "Tasks"


def test_add_and_get_transitions(bridge_server):
    bridge = Bridge()
    row = bridge.add("회의록 정리")
    assert row["status"] == "pending"
    states = []
    for _ in range(3):
        states.append(bridge.get(row["id"])["status"])
    assert states == ["running", "done", "done"]


def test_list_and_cancel(bridge_server):
    bridge = Bridge()
    row = bridge.add("첫번째")
    rows = bridge.rows(5)
    assert [r["id"] for r in rows] == [row["id"]]
    cancelled = bridge.cancel(row["id"])
    assert cancelled["status"] == "failed"


def test_bad_token_raises(bridge_server):
    with pytest.raises(BridgeError):
        Bridge(token="wrong").ping()


def test_status_ko():
    assert status_ko("pending") == "대기"
    assert status_ko("기타") == "기타"


def test_cli_ask_no_wait_and_show(bridge_server, capsys):
    assert cli.main(["ask", "테스트 작업", "--no-wait"]) == 0
    task_id = capsys.readouterr().out.strip()
    assert len(task_id) == 8

    assert cli.main(["show", task_id, "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["task"] == "테스트 작업"

    assert cli.main(["list"]) == 0
    assert task_id in capsys.readouterr().out


def test_cli_ask_waits_for_result(bridge_server, capsys):
    code = cli.main(["ask", "결과까지 대기", "--wait", "30", "--interval", "0.1"])
    out = capsys.readouterr().out
    assert code == 0
    assert "처리 완료했습니다." in out
    assert "https://example.com" in out


def test_cli_cancel(bridge_server, capsys):
    row = Bridge().add("취소할 일")
    assert cli.main(["cancel", row["id"]]) == 0
    assert "실패" in capsys.readouterr().out


def test_cli_ping_without_config(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("PICKLE_BRIDGE_HOME", str(tmp_path / "empty"))
    assert cli.main(["ping"]) == 1
    assert "설정이 없습니다" in capsys.readouterr().err


def test_doctor_reports_pending(bridge_server, capsys):
    Bridge().add("대기중 작업")
    cli.main(["doctor"])
    out = capsys.readouterr().out
    assert "정상" in out or "확인 필요" in out


def test_render_prompt_and_script():
    prompt = wizard.render_prompt("https://docs.google.com/spreadsheets/d/abc/edit")
    assert "docs.google.com" in prompt and "5분마다" in prompt
    script = wizard.render_script("tok123")
    assert "const TOKEN = 'tok123';" in script and "{{TOKEN}}" not in script


def test_config_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("PICKLE_BRIDGE_HOME", str(tmp_path / "cfg2"))
    path = config.save(url="https://x/exec", token="abc")
    assert path.exists()
    data = config.load()
    assert data["url"] == "https://x/exec" and data["token"] == "abc"
    masked = config.masked()["token"]
    assert masked == "***"  # 짧은 토큰은 가린다
    if os.name != "nt":
        assert (path.stat().st_mode & 0o777) == 0o600
