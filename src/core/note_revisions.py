"""Safely reuse generated notes or save a separate revision if the original changed."""
from hashlib import sha256
from pathlib import Path
import stat


def vault_directory(directory: Path) -> None:
    directory.mkdir(exist_ok=True)
    info = directory.lstat()
    if (not stat.S_ISDIR(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise ValueError(f"일반 볼트 폴더를 사용하세요: {directory.name}")


def _same_or_create_note(path: Path, body: bytes) -> bool:
    """Write a fresh note exclusively, or reuse an unchanged existing note."""
    try:
        with path.open("xb") as file:
            file.write(body)
        return True
    except FileExistsError:
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f"일반 볼트 파일을 사용하세요: {path.name}") from None
        return info.st_size == len(body) and path.read_bytes() == body


def save_vault_note(path: Path, body: str, updates: Path) -> Path:
    content = body.encode("utf-8")
    if _same_or_create_note(path, content):
        return path
    vault_directory(updates)
    digest = sha256(content).hexdigest()[:16]
    for number in range(1, 1000):
        suffix = f"-{number}" if number > 1 else ""
        note = updates / f"{path.stem}-{digest}{suffix}{path.suffix}"
        if _same_or_create_note(note, content):
            return note
    raise ValueError("영업 노트의 저장 파일 이름이 충돌했습니다.")
