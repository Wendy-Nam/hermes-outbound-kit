"""Read the active sales profile and apply its existing suppression list."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat

import pack_update
import paths

PROFILE_NAME = "outbound-profile.json"
DNC_NAME = "do-not-contact.txt"


def _read(path: Path, *, required: bool = False) -> str | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        if required:
            raise ValueError(f"설정 파일을 찾을 수 없습니다 · {path.name}") from None
        return None
    except OSError:
        raise ValueError(f"파일을 열 수 없습니다 · {path.name}") from None
    if (not stat.S_ISREG(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f"일반 파일을 사용하세요 · {path.name}")
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        raise ValueError(f"파일을 읽을 수 없습니다 · {path.name}") from None


def _read_profile(path: Path, *, required: bool = False) -> dict | None:
    raw = _read(path, required=required)
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError(f"설정 JSON 형식을 확인하세요 · {path.name}") from None
    if not isinstance(data, dict):
        raise ValueError(f"설정은 JSON 객체여야 합니다 · {path.name}")
    return data


def _home(config_file: Path, data: dict) -> Path:
    if config_file.name == PROFILE_NAME:
        return paths.normalize_home(config_file.parent.resolve())
    specified = data.get("install_home")
    if specified is not None and not isinstance(specified, str):
        raise ValueError("설정의 install_home 경로를 확인하세요.")
    if specified:
        return paths.normalize_home(specified)
    installed = pack_update.selected_home(None)
    if pack_update.has_pack(installed):
        return installed
    # Older versions may have only a profile or suppression list, with no manifest.
    environment_home = os.environ.get("HERMES_HOME")
    candidates = ([Path(environment_home).expanduser()] if environment_home else [])
    for folder in [*candidates, installed, Path.home() / ".hermes"]:
        if any((folder / name).exists() for name in (PROFILE_NAME, DNC_NAME, "sender-profile.json", "writing-style.json")):
            return paths.normalize_home(folder)
    return installed


def _dnc_items(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = re.split(r"[,\n]", value)
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ValueError("do_not_contact는 회사 이름 목록 또는 문자열로 입력하세요.")
    return [item.strip() for item in value if item.strip() and not item.lstrip().startswith("#")]


def load_search_profile(config=None, directory=None) -> dict:
    """Use setup data or the selected installed profile and retain suppression entries."""
    workspace = Path(directory).expanduser() if directory is not None else Path.cwd()
    if config is None:
        config_file = workspace / "setup.json"
    else:
        config_file = Path(config).expanduser()
        if not config_file.is_absolute():
            config_file = workspace / config_file
    config_file = config_file.absolute()
    active = _read_profile(config_file, required=config is not None)

    home = _home(config_file, active or {})
    installed_file = home / PROFILE_NAME
    installed = active if config_file == installed_file else _read_profile(installed_file)
    source = active if active is not None else installed
    merged = _dnc_items((source or {}).get("do_not_contact"))
    if active is not None and installed is not None and installed is not active:
        merged.extend(_dnc_items(installed.get("do_not_contact")))
    text = _read(home / DNC_NAME)
    if text is not None:
        merged.extend(_dnc_items(text.splitlines()))
    profile = dict(source or {})
    if merged or "do_not_contact" in profile:
        profile["do_not_contact"] = list(dict.fromkeys(merged))
    return profile
