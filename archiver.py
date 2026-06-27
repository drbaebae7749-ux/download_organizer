from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional, Tuple

from config import ARCHIVE_AGE_DAYS
from classifier import get_category
from file_utils import get_month_str, is_hidden_or_system, move_preserving_metadata

if TYPE_CHECKING:
    from history import Session


def is_old_enough(file: Path, days: int) -> bool:
    """파일의 수정 시각이 기준 일수보다 오래됐는지 확인."""
    mtime = datetime.fromtimestamp(file.stat().st_mtime)
    return datetime.now() - mtime > timedelta(days=days)


def get_archivable_files(downloads_dir: Path, days: int) -> List[Path]:
    """
    Downloads 내 모든 파일 중 기준 일수 이상 된 파일 목록을 반환.
    Archive 폴더 내 파일은 제외한다.
    """
    archive_dir = downloads_dir / "Archive"
    result = []
    for item in downloads_dir.rglob("*"):
        if not item.is_file():
            continue
        if is_hidden_or_system(item):
            continue
        try:
            item.relative_to(archive_dir)
            continue  # 이미 Archive 안에 있는 파일
        except ValueError:
            pass
        if is_old_enough(item, days):
            result.append(item)
    return result


def archive_file(file: Path, downloads_dir: Path) -> Tuple[Path, str, Path]:
    """
    단일 파일을 Archive/<카테고리>/YYYY-MM/ 폴더로 이동한다.
    반환값: (원본 경로, 카테고리 이름, 이동 후 경로)
    """
    category = get_category(file)
    month = get_month_str(file)
    dst_dir = downloads_dir / "Archive" / category / month
    dst = move_preserving_metadata(file, dst_dir)
    return file, category, dst


def get_archive_reorganizable_files(downloads_dir: Path) -> List[Path]:
    """Archive/<카테고리>/ 직하위 파일 (아직 월별 폴더 미적용)."""
    archive_dir = downloads_dir / "Archive"
    if not archive_dir.exists():
        return []
    files = []
    for cat_dir in archive_dir.iterdir():
        if not cat_dir.is_dir():
            continue
        for item in cat_dir.iterdir():
            if item.is_file() and not is_hidden_or_system(item):
                files.append(item)
    return files


def archive_all(
    downloads_dir: Path,
    days: int = ARCHIVE_AGE_DAYS,
    session: Optional["Session"] = None,
) -> List[Tuple[str, str, str, str]]:
    """
    Downloads 내 오래된 파일을 Archive/<카테고리>/YYYY-MM/ 으로 이동한다.
    반환값: [(파일명, 카테고리, 월, 상태), ...]
    """
    results = []
    for file in get_archivable_files(downloads_dir, days):
        try:
            _, category, dst = archive_file(file, downloads_dir)
            month = dst.parent.name
            if session:
                session.record(file, dst)
            results.append((file.name, category, month, "완료"))
        except Exception as e:
            results.append((file.name, "오류", "-", str(e)))
    return results


def reorganize_archive(
    downloads_dir: Path, session: Optional["Session"] = None
) -> List[Tuple[str, str, str, str]]:
    """
    Archive 폴더 내 카테고리 직하위 파일을 YYYY-MM 월별 폴더로 재정렬한다.
    반환값: [(파일명, 카테고리, 월, 상태), ...]
    """
    results = []
    for file in get_archive_reorganizable_files(downloads_dir):
        category = file.parent.name
        month = get_month_str(file)
        dst_dir = file.parent / month
        try:
            dst = move_preserving_metadata(file, dst_dir)
            if session:
                session.record(file, dst)
            results.append((file.name, category, month, "완료"))
        except Exception as e:
            results.append((file.name, category, "-", str(e)))
    return results
