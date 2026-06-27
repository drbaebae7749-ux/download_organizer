import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

HISTORY_FILE = Path(__file__).parent / "history.json"


class Session:
    """파일 이동 한 세션(명령 1회 실행)을 기록하고 저장한다."""

    def __init__(self, operation: str) -> None:
        self.id = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.timestamp = datetime.now().isoformat(timespec="seconds")
        self.operation = operation
        self.moves: List[dict] = []

    def record(self, src: Path, dst: Path) -> None:
        self.moves.append({"src": str(src), "dst": str(dst)})

    def save(self) -> None:
        if not self.moves:
            return
        sessions = _load_raw()
        sessions.append({
            "id": self.id,
            "timestamp": self.timestamp,
            "operation": self.operation,
            "moves": self.moves,
        })
        _save_raw(sessions)


# ── 조회 ──────────────────────────────────────────────────────────────────────

def load_sessions() -> List[dict]:
    return _load_raw()


# ── 되돌리기 ──────────────────────────────────────────────────────────────────

def undo_last() -> Tuple[Optional[dict], List[Tuple[str, str, str]]]:
    """가장 최근 세션을 되돌린다. 반환값: (세션 정보, 결과 목록)"""
    sessions = _load_raw()
    if not sessions:
        return None, []
    target = sessions[-1]
    results = _reverse_moves(target["moves"])
    _remove_session(target["id"], sessions)
    return target, results


def undo_session(session_id: str) -> List[Tuple[str, str, str]]:
    """특정 세션의 모든 이동을 역순으로 되돌린다."""
    sessions = _load_raw()
    target = next((s for s in sessions if s["id"] == session_id), None)
    if target is None:
        return []
    results = _reverse_moves(target["moves"])
    _remove_session(session_id, sessions)
    return results


def undo_file(filename: str) -> List[Tuple[str, str, str]]:
    """특정 파일명의 가장 최근 이동을 되돌린다. 원본명·이동 후 이름 모두 검색."""
    sessions = _load_raw()
    for session in reversed(sessions):
        for move in reversed(session["moves"]):
            src_name = Path(move["src"]).name
            dst_name = Path(move["dst"]).name
            if filename not in (src_name, dst_name):
                continue
            result = _do_reverse(Path(move["src"]), Path(move["dst"]))
            if result[2] == "완료":
                session["moves"] = [m for m in session["moves"] if m["dst"] != move["dst"]]
                _save_raw([s for s in sessions if s["moves"]])
            return [result]
    return []


# ── 내부 헬퍼 ─────────────────────────────────────────────────────────────────

def _load_raw() -> List[dict]:
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_raw(sessions: List[dict]) -> None:
    HISTORY_FILE.write_text(
        json.dumps(sessions, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _remove_session(session_id: str, sessions: List[dict]) -> None:
    _save_raw([s for s in sessions if s["id"] != session_id])


def _reverse_moves(moves: List[dict]) -> List[Tuple[str, str, str]]:
    # 나중에 이동된 파일부터 역순으로 복원
    return [_do_reverse(Path(m["src"]), Path(m["dst"])) for m in reversed(moves)]


def _do_reverse(original_src: Path, current_dst: Path) -> Tuple[str, str, str]:
    """current_dst → original_src 방향으로 파일을 복원한다."""
    import os, shutil

    home = Path.home()
    try:
        direction = f"→ ~/{original_src.parent.relative_to(home)}/"
    except ValueError:
        direction = f"→ {original_src.parent}/"

    if not current_dst.exists():
        return (current_dst.name, direction, "건너뜀 (파일이 이미 없음)")
    if original_src.exists():
        return (current_dst.name, direction, "건너뜀 (원위치에 다른 파일 있음)")

    try:
        original_src.parent.mkdir(parents=True, exist_ok=True)
        stat_info = current_dst.stat()
        shutil.move(str(current_dst), str(original_src))
        os.utime(original_src, (stat_info.st_atime, stat_info.st_mtime))
        return (current_dst.name, direction, "완료")
    except Exception as e:
        return (current_dst.name, direction, f"오류: {e}")
