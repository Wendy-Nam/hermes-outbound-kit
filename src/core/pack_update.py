"""Install or refresh kit files while preserving user-owned content."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from typing import NamedTuple

import paths


ROOT = Path(__file__).resolve().parents[2]
STATE = ".outbound-kit"
MANIFEST = f"{STATE}/pack.json"


def _digest(raw: bytes) -> str:
    # Older installers wrote platform-native newlines, including on Windows.
    return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()


def _path_stat(path: Path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def _is_regular(path: Path) -> bool:
    info = _path_stat(path)
    return info is not None and stat.S_ISREG(info.st_mode)


def _is_link(path: Path) -> bool:
    info = _path_stat(path)
    if info is None:
        return False
    return (stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def has_pack(home: Path) -> bool:
    return _is_regular(home / MANIFEST) or (
        _is_regular(home / "outbound-profile.json")
        and any(_is_regular(home / "skills" / name / "SKILL.md") for name in
                ("outbound", "overseas-partner-research", "korean-public-research"))
    )


def selected_home(home: str | Path | None) -> Path:
    if home is not None:
        return paths.normalize_home(home)
    dedicated = paths.normalize_home()
    env = os.environ.get("HERMES_HOME")
    native = Path.home() / ".hermes"
    for candidate in (Path(env).expanduser() if env else dedicated, dedicated, native):
        if has_pack(candidate):
            return paths.normalize_home(candidate)
    return dedicated


def _under(home: Path, relative: str) -> Path:
    child = Path(relative)
    if child.is_absolute() or ".." in child.parts:
        raise ValueError(f"지원되지 않는 설치 대상입니다 · {relative}")
    target = home / child
    if any(_is_link(path) for path in (target, *target.parents)):
        raise ValueError(f"설치 대상에 링크가 있습니다 · {relative}")
    if target.exists() and not _is_regular(target):
        raise ValueError(f"설치 대상 파일 형식을 확인하세요 · {relative}")
    return target


def _read(home: Path, relative: str) -> tuple[bytes | None, int]:
    path = _under(home, relative)
    if not path.exists():
        return None, 0o644
    return path.read_bytes(), stat.S_IMODE(path.stat().st_mode)


def _replace(home: Path, relative: str, raw: bytes, mode: int) -> None:
    target = _under(home, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(prefix=".pack-", dir=target.parent)
    stage = Path(filename)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(stage, mode)
        os.replace(stage, _under(home, relative))
    finally:
        stage.unlink(missing_ok=True)


@contextmanager
def _lock(home: Path):
    lockfile = _under(home, f"{STATE}/pack.lock")
    lockfile.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with lockfile.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt

            if stream.seek(0, os.SEEK_END) == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class Change(NamedTuple):
    relative: str
    before: bytes | None
    after: bytes
    mode: int


def _assets(pack: Path, folders: set[str]):
    for path in sorted(pack.rglob("*")):
        relative = path.relative_to(pack)
        if relative.parts[0] not in folders or "__pycache__" in relative.parts or path.suffix == ".pyc":
            continue
        if path.is_symlink():
            raise ValueError(f"배포 파일에 링크가 있습니다 · {relative}")
        if path.is_file():
            yield relative.as_posix(), path.read_bytes()


def _plan(home: Path, pack: Path, *, seed_vault: bool = False):
    # The distribution includes original file digests from the Git release history
    # so existing installations can upgrade without an earlier manifest or a Git checkout.
    history = json.loads(Path(__file__).with_name("pack_history.json").read_text(encoding="utf-8"))
    previous, manifest_mode = _read(home, MANIFEST)
    tracked = {}
    if previous is not None:
        old = json.loads(previous)
        if not isinstance(old, dict) or old.get("version") != 1 or not isinstance(old.get("files"), dict):
            raise ValueError("업데이트 기록의 형식을 확인하세요.")
        tracked = old["files"]
    report = {key: [] for key in ("installed", "updated", "unchanged", "preserved")}
    owned = {}
    changes = []
    for relative, desired in _assets(pack, {"skills", "presets"}):
        current, mode = _read(home, relative)
        digest = _digest(desired)
        if current is None:
            action = "installed"
        elif _digest(current) == digest:
            action = "unchanged"
        elif _digest(current) in history.get(relative, []) or _digest(current) == tracked.get(relative):
            action = "updated"
        else:
            action = "preserved"
        report[action].append(relative)
        if action == "preserved":
            if relative in tracked:
                owned[relative] = tracked[relative]
        else:
            owned[relative] = digest
        if action in {"installed", "updated"}:
            changes.append(Change(relative, current, desired, mode))
    if not any(report.values()):
        raise ValueError("설치할 스킬 팩이 없습니다.")
    if seed_vault and not has_pack(home):
        for relative, desired in _assets(pack, {"vault"}):
            current, mode = _read(home, relative)
            if current is None:
                changes.append(Change(relative, None, desired, mode))
                report["installed"].append(relative)
    manifest = (json.dumps({"version": 1, "files": owned}, indent=2, sort_keys=True) + "\n").encode()
    if previous != manifest:
        changes.append(Change(MANIFEST, previous, manifest, 0o600 if previous is None else manifest_mode))
    return report, changes


def _apply(home: Path, changes: list[Change]) -> Path | None:
    existing = [change for change in changes if change.before is not None]
    backup = None
    if existing:
        backup_dir = _under(home, f"{STATE}/backups/snapshot").parent
        backup_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        backup = Path(tempfile.mkdtemp(prefix="pack-", dir=backup_dir))
        for change in existing:
            relative = (backup.relative_to(home) / change.relative).as_posix()
            _replace(home, relative, change.before, change.mode)
    applied = []
    try:
        for change in changes:
            if _read(home, change.relative)[0] != change.before:
                raise ValueError(f"수정 중인 설치 파일을 발견했습니다 · {change.relative}")
            _replace(home, change.relative, change.after, change.mode)
            applied.append(change)
    except BaseException:
        failed = []
        for change in reversed(applied):
            try:
                if _read(home, change.relative)[0] != change.after:
                    raise ValueError("갱신 후 외부에서 변경됨")
                if change.before is None:
                    _under(home, change.relative).unlink()
                else:
                    _replace(home, change.relative, change.before, change.mode)
            except (OSError, ValueError):
                failed.append(change.relative)
        if failed:
            location = str(backup) if backup else "새 설치 경로"
            raise ValueError(f"자동 복구 중 확인이 필요한 파일 · {', '.join(failed)}\n백업 위치 · {location}") from None
        raise
    return backup


def update(home: str | Path, *, dry_run: bool = False, pack: Path | None = None,
           seed_vault: bool = False) -> dict:
    home = paths.normalize_home(home)
    pack = pack if pack is not None else ROOT / "pack"
    backup = None
    if dry_run:
        report, _ = _plan(home, pack, seed_vault=seed_vault)
    else:
        home.mkdir(parents=True, exist_ok=True, mode=0o700)
        with _lock(home):
            report, changes = _plan(home, pack, seed_vault=seed_vault)
            backup = _apply(home, changes)
    return dict(report, home=str(home), dry_run=dry_run, backup=str(backup) if backup else None)


def print_report(report: dict) -> None:
    print("스킬 팩 업데이트 예정" if report["dry_run"] else "스킬 팩 준비 완료")
    print(f"대상 · {report['home']}")
    labels = {"installed": "추가", "updated": "갱신", "unchanged": "동일", "preserved": "사용자 수정 보존"}
    print(" · ".join(f"{text} {len(report[key])}개" for key, text in labels.items()))
    for relative in report["preserved"]:
        print(f"사용자 파일 유지 · {relative}")
    if report["preserved"]:
        print("유지한 파일의 최신 지침은 다운로드한 키트의 pack 폴더에서 확인하세요.")
    if report["backup"]:
        print(f"교체 전 백업 · {report['backup']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="사용자 파일을 보존하며 Hermes 스킬과 프리셋을 갱신합니다.")
    parser.add_argument("--home", help="대상 Hermes 폴더")
    parser.add_argument("--dry-run", action="store_true", help="파일을 쓰지 않고 예정 변경만 표시")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력")
    args = parser.parse_args(argv)
    try:
        report = update(selected_home(args.home), dry_run=args.dry_run)
    except (OSError, ValueError) as exc:
        print(f"스킬 팩 업데이트 실패 · {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0
