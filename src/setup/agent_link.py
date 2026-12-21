"""Connect an existing coding agent to the current Outbound Kit checkout."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile


ROOT = Path(__file__).resolve().parents[2]
NAME = "hermes-outbound-kit"
HOSTS = {
    "hermes": (".hermes", "HERMES_HOME"),
    "claude": (".claude", "CLAUDE_CONFIG_DIR"),
    "codex": (".agents", None),
}
MARKER = "<!-- hermes-outbound-kit connector v1 "
INVOCATION = {
    "hermes": "/hermes-outbound-kit",
    "claude": "/hermes-outbound-kit",
    "codex": "$hermes-outbound-kit",
}


def skill_text(root: Path) -> str:
    # Escape values that would break the Markdown comment or code block.
    def literal(value: Path) -> str:
        return json.dumps(str(value), ensure_ascii=False).replace("<", "\\u003c").replace(
            ">", "\\u003e").replace("`", "\\u0060")

    metadata = literal(root).replace("--", "\\u002d\\u002d")
    return f"""---
name: {NAME}
description: 국내·해외 영업기회를 공개 원문으로 조사하고 보고서로 정리합니다.
---

{MARKER}{metadata} -->

# Hermes Outbound Kit

다음 JSON 문자열을 파일 경로로 읽고 이 안내에 따라 진행하세요.

    {literal(root / "AGENT-QUICKSTART.md")}

안내 파일이 없으면 사용자가 옮긴 키트 폴더에서 연결 명령을 다시 실행하도록 알려 주세요.
현재 대화 에이전트가 제품 분석, 조사 계획, 도구 실행과 결과 검토를 담당합니다.
Python 명령은 안내 파일이 있는 폴더에서 실행하고 공개 원문과 근거를 확인합니다.
별도의 모델 설치나 다른 AI 세션 실행은 필요 없습니다.
"""


def _is_managed(contents: str) -> bool:
    for line in contents.splitlines():
        if line.startswith(MARKER) and line.endswith(" -->"):
            try:
                old_root = json.loads(line[len(MARKER):-4])
                return isinstance(old_root, str) and contents == skill_text(Path(old_root))
            except (TypeError, ValueError):
                return False
    return False


def _check_path(path: Path) -> None:
    parts = (path, *path.parents)
    if any(part.is_symlink() for part in parts) or (
        hasattr(Path, "is_junction") and any(part.is_junction() for part in parts)
    ):
        raise ValueError("연결 대상 또는 상위 폴더에 심볼릭 링크가 있습니다.")
    if any(part.exists() and not part.is_dir() for part in path.parents):
        raise ValueError("스킬을 설치할 상위 폴더를 사용할 수 없습니다.")


def _status(target: Path, desired: str) -> str:
    _check_path(target)
    if not target.exists():
        return "installed"
    if not target.is_file() or target.stat().st_size > 64 * 1024:
        return "preserved"
    try:
        existing = target.read_text(encoding="utf-8")
    except UnicodeError:
        return "preserved"
    if existing == desired:
        return "current"
    return "updated" if _is_managed(existing) else "preserved"


def connect(host: str, home: Path | None = None, *, dry_run: bool = False) -> dict:
    root = ROOT.resolve()
    if not (root / "AGENT-QUICKSTART.md").is_file() or not (root / "outbound.py").is_file():
        raise ValueError("GitHub에서 키트 전체를 받아 압축을 풀고 다시 연결하세요.")
    default, variable = HOSTS[host]
    override = os.environ.get(variable) if variable else None
    directory = (home or (Path(override) if override else Path.home() / default)).expanduser().absolute()
    if directory == Path(directory.anchor):
        raise ValueError("파일시스템 루트는 에이전트 폴더로 사용할 수 없습니다.")
    target = directory / "skills" / NAME / "SKILL.md"
    desired = skill_text(root)
    result = {"agent": host, "path": str(target), "kit": str(root),
              "invocation": INVOCATION[host], "dry_run": dry_run, "status": _status(target, desired)}
    if dry_run or result["status"] not in {"installed", "updated"}:
        return result

    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    _check_path(target)
    lock = target.parent / ".connect.lock"
    with lock.open("x"):
        pass
    try:
        result["status"] = _status(target, desired)
        if result["status"] not in {"installed", "updated"}:
            return result
        descriptor, path = tempfile.mkstemp(dir=target.parent, prefix=".skill-")
        temporary = Path(path)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(desired)
            _check_path(target)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    finally:
        lock.unlink(missing_ok=True)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="사용 중인 에이전트에 헤르메스 키트 스킬 연결")
    parser.add_argument("agent", choices=HOSTS)
    parser.add_argument("--home", type=Path, help="skills 폴더가 있는 에이전트 설정 경로")
    parser.add_argument("--dry-run", action="store_true", help="설치할 위치와 변경 여부만 확인")
    parser.add_argument("--json", action="store_true", help="결과를 JSON으로 출력")
    args = parser.parse_args(argv)
    try:
        result = connect(args.agent, args.home, dry_run=args.dry_run)
    except (OSError, ValueError) as error:
        if args.json:
            print(json.dumps({"status": "error", "message": str(error)}, ensure_ascii=False))
        else:
            print(f"에이전트 연결을 완료하지 못했습니다. {error}")
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        status = {
            "installed": "새 스킬 연결",
            "updated": "스킬 연결 주소 갱신",
            "current": "이미 연결된 스킬",
            "preserved": "내가 수정하거나 다른 도구가 만든 스킬이 있어 기존 파일을 보존했습니다.",
        }
        print(("연결 미리보기 · " if args.dry_run else "") + status[result["status"]])
        print(result["path"])
        if result["status"] == "preserved":
            print("현재 대화에서 키트 폴더를 열고 AGENT-QUICKSTART.md를 읽도록 요청하세요.")
        elif not args.dry_run:
            print(f"새 대화에서 {result['invocation']} 스킬을 선택하세요.")
            print("스킬이 보이지 않으면 앱을 다시 열거나 AGENT-QUICKSTART.md를 읽도록 요청하세요.")
    return 2 if result["status"] == "preserved" else 0
