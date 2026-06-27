import os
import shutil
import stat
from datetime import datetime
from pathlib import Path


def is_hidden_or_system(path: Path) -> bool:
    """숨김 파일 또는 시스템 파일 여부 확인."""
    if path.name.startswith("."):
        return True
    # Windows 전용 hidden/system 속성 확인
    if os.name == "nt":
        try:
            attrs = os.stat(path).st_file_attributes
            hidden = stat.FILE_ATTRIBUTE_HIDDEN
            system = stat.FILE_ATTRIBUTE_SYSTEM
            if attrs & hidden or attrs & system:
                return True
        except (AttributeError, OSError):
            pass
    return False


def get_unique_path(path: Path) -> Path:
    """동일 이름 파일이 있을 때 고유 경로 반환 (파일명_1, 파일명_2 ...)."""
    counter = 1
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    while path.exists():
        path = parent / f"{stem}_{counter}{suffix}"
        counter += 1
    return path


def move_preserving_metadata(src: Path, dst_dir: Path) -> Path:
    """
    파일을 dst_dir로 이동하되 원본 타임스탬프를 유지한다.
    이름 충돌 시 자동으로 고유 이름을 부여한다.
    반환값: 이동 후 최종 경로
    """
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / src.name

    if dst.exists():
        dst = get_unique_path(dst)

    original_stat = src.stat()
    shutil.move(str(src), str(dst))

    # atime(접근), mtime(수정) 복원
    os.utime(dst, (original_stat.st_atime, original_stat.st_mtime))

    return dst


def get_month_str(file: Path) -> str:
    """파일의 수정 시각 기준 'YYYY-MM' 문자열 반환."""
    mtime = datetime.fromtimestamp(file.stat().st_mtime)
    return mtime.strftime("%Y-%m")


def format_size(size_bytes: int) -> str:
    """바이트를 사람이 읽기 쉬운 단위로 변환."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"
