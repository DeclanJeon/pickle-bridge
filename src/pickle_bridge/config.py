"""설정 파일 위치와 읽기/쓰기 (Windows·macOS·Linux 공통)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

APP_DIR = "pickle-bridge"
FILENAME = "config.json"


class ConfigError(Exception):
    """설정이 없거나 깨졌을 때."""


def config_dir() -> Path:
    """OS별 설정 폴더. PICKLE_BRIDGE_HOME 으로 덮어쓸 수 있다."""
    override = os.environ.get("PICKLE_BRIDGE_HOME")
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        base = os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / APP_DIR


def config_path() -> Path:
    return config_dir() / FILENAME


def load() -> dict:
    path = config_path()
    if not path.exists():
        raise ConfigError(
            "설정이 없습니다: %s\n먼저 실행하세요: pickle setup   (또는 pickle config --url '<배포URL>' --token '<TOKEN>')"
            % path
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError("설정 파일이 깨졌습니다(%s): %s" % (path, exc)) from exc
    if not data.get("url") or not data.get("token"):
        raise ConfigError("설정에 url/token 이 비어 있습니다. pickle setup 또는 pickle config 로 다시 넣어 주세요.")
    return data


def save(url: Optional[str] = None, token: Optional[str] = None, **extra) -> Path:
    path = config_path()
    data: dict = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
    if url:
        data["url"] = url.strip()
    if token:
        data["token"] = token.strip()
    data.update(extra)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass  # Windows 에서는 무시
    return path


def masked() -> dict:
    """token 을 가린 사본 (출력용)."""
    try:
        data = json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    if data.get("token"):
        tok = data["token"]
        data["token"] = tok[:4] + "*" * max(0, len(tok) - 8) + tok[-4:] if len(tok) > 8 else "***"
    return data
