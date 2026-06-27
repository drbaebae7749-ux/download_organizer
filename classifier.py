from pathlib import Path
from typing import TYPE_CHECKING, List, Optional, Tuple

from config import CATEGORIES, TEMP_EXTENSIONS
from file_utils import get_month_str, is_hidden_or_system, move_preserving_metadata

if TYPE_CHECKING:
    from history import Session


def get_category(file: Path) -> str:
    """파일 확장자로 카테고리 이름을 결정한다. 해당 없으면 'Others'."""
    suffix = file.suffix.lower()
    for category, extensions in CATEGORIES.items():
        if suffix in extensions:
            return category
    return "Others"


def is_classifiable(file: Path, downloads_dir: Path) -> bool:
    """Downloads 루트에 있고, 분류 가능한 파일인지 확인."""
    if file.parent != downloads_dir:
        return False
    if not file.is_file():
        return False
    if is_hidden_or_system(file):
        return False
    if file.suffix.lower() in TEMP_EXTENSIONS:
        return False
    return True


def get_classifiable_files(downloads_dir: Path) -> List[Path]:
    """Downloads 루트에서 분류 가능한 파일 목록을 반환."""
    return [f for f in downloads_dir.iterdir() if is_classifiable(f, downloads_dir)]


def classify_file(file: Path, downloads_dir: Path) -> Tuple[Path, str, Path]:
    """
    단일 파일을 카테고리/YYYY-MM/ 폴더로 이동한다.
    반환값: (원본 경로, 카테고리 이름, 이동 후 경로)
    """
    category = get_category(file)
    month = get_month_str(file)
    dst_dir = downloads_dir / category / month
    dst = move_preserving_metadata(file, dst_dir)
    return file, category, dst


def get_reorganizable_files(downloads_dir: Path) -> List[Path]:
    """카테고리 폴더 직하위에 있는 파일 (아직 월별 폴더 미적용)."""
    files = []
    category_names = set(CATEGORIES.keys()) | {"Others"}
    for name in category_names:
        cat_dir = downloads_dir / name
        if not cat_dir.exists():
            continue
        for item in cat_dir.iterdir():
            if item.is_file() and not is_hidden_or_system(item):
                files.append(item)
    return files


def classify_all(
    downloads_dir: Path, session: Optional["Session"] = None
) -> List[Tuple[str, str, str, str]]:
    """
    Downloads 루트 파일을 카테고리/YYYY-MM/ 폴더로 이동한다.
    반환값: [(파일명, 카테고리, 월, 상태), ...]
    """
    results = []
    for file in get_classifiable_files(downloads_dir):
        try:
            _, category, dst = classify_file(file, downloads_dir)
            month = dst.parent.name
            if session:
                session.record(file, dst)
            results.append((file.name, category, month, "완료"))
        except Exception as e:
            results.append((file.name, "오류", "-", str(e)))
    return results


def reorganize_existing(
    downloads_dir: Path, session: Optional["Session"] = None
) -> List[Tuple[str, str, str, str]]:
    """
    카테고리 폴더 직하위 파일을 YYYY-MM 월별 폴더로 재정렬한다.
    반환값: [(파일명, 카테고리, 월, 상태), ...]
    """
    results = []
    for file in get_reorganizable_files(downloads_dir):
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
