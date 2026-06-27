from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import CATEGORIES
from file_utils import format_size

console = Console()

_OP_LABELS = {
    "classify": "분류",
    "archive": "아카이브",
    "all": "전체",
    "watch": "실시간",
    "reorganize": "재정렬",
}


# ── 헤더 / 공통 ───────────────────────────────────────────────────────────────

def show_header(downloads_dir: Path) -> None:
    console.print(
        Panel.fit(
            f"[bold cyan]Downloads Organizer[/]\n[dim]{downloads_dir}[/]",
            border_style="cyan",
        )
    )


def show_info(message: str) -> None:
    console.print(f"[cyan]{message}[/]")


def show_error(message: str) -> None:
    console.print(f"[red]오류:[/] {message}")


# ── 분류 결과 ─────────────────────────────────────────────────────────────────

def show_classify_results(results: List[Tuple[str, str, str, str]]) -> None:
    if not results:
        console.print("[yellow]분류할 파일이 없습니다.[/]")
        return
    _show_file_table("파일 분류 결과", results, done_label="완료")


def show_archive_results(results: List[Tuple[str, str, str, str]], days: int) -> None:
    if not results:
        console.print(f"[yellow]{days}일 이상 된 파일이 없습니다.[/]")
        return
    _show_file_table(f"아카이브 결과 (기준: {days}일 이상)", results, done_label="아카이브 완료")


def show_reorganize_results(
    results: List[Tuple[str, str, str, str]], title: str = "월별 재정렬 결과"
) -> None:
    if not results:
        return
    _show_file_table(title, results, done_label="재정렬 완료")


def _show_file_table(
    title: str,
    results: List[Tuple[str, str, str, str]],
    done_label: str,
) -> None:
    table = Table(title=title, header_style="bold magenta", show_lines=True)
    table.add_column("파일명", style="white", overflow="fold", ratio=5)
    table.add_column("카테고리", style="cyan", justify="center", ratio=2)
    table.add_column("월", style="yellow", justify="center", ratio=2)
    table.add_column("상태", justify="center", ratio=1)

    success = 0
    for filename, category, month, status in results:
        ok = status == "완료"
        status_str = f"[green]✓ {status}[/]" if ok else f"[red]✗ {status}[/]"
        table.add_row(filename, category, month, status_str)
        if ok:
            success += 1

    console.print(table)
    console.print(f"\n[green]{done_label} {success}개[/] / 전체 {len(results)}개")


# ── 이력 / 되돌리기 ───────────────────────────────────────────────────────────

def show_history(sessions: List[dict]) -> None:
    if not sessions:
        console.print("[yellow]이동 이력이 없습니다.[/]")
        return

    table = Table(title="파일 이동 이력", header_style="bold magenta")
    table.add_column("세션 ID", style="dim")
    table.add_column("일시", style="white")
    table.add_column("작업", style="cyan", justify="center")
    table.add_column("파일 수", justify="right", style="yellow")

    for s in reversed(sessions):  # 최근 순
        op_label = _OP_LABELS.get(s["operation"], s["operation"])
        table.add_row(s["id"], s["timestamp"], op_label, str(len(s["moves"])))

    console.print(table)
    console.print(
        "\n[dim]최근 세션 되돌리기: python3 main.py undo\n"
        "특정 세션 되돌리기: python3 main.py undo --id <세션ID>\n"
        "특정 파일 되돌리기: python3 main.py undo --file <파일명>[/]"
    )


def show_undo_results(results: List[Tuple[str, str, str]], title: str = "되돌리기 결과") -> None:
    if not results:
        console.print("[yellow]되돌릴 이동 내역을 찾지 못했습니다.[/]")
        return

    table = Table(title=title, header_style="bold magenta", show_lines=True)
    table.add_column("파일명", style="white", overflow="fold", ratio=3)
    table.add_column("복원 위치", style="dim", overflow="fold", ratio=4)
    table.add_column("상태", justify="center", ratio=3)

    success = 0
    for filename, direction, status in results:
        ok = status == "완료"
        if ok:
            status_str = f"[green]✓ {status}[/]"
            success += 1
        elif "건너뜀" in status:
            status_str = f"[yellow]⚠ {status}[/]"
        else:
            status_str = f"[red]✗ {status}[/]"
        table.add_row(filename, direction, status_str)

    console.print(table)
    console.print(f"\n[green]복원 완료 {success}개[/] / 전체 {len(results)}개")


# ── 실시간 감시 ───────────────────────────────────────────────────────────────

def show_watch_start(downloads_dir: Path) -> None:
    console.print(
        Panel(
            f"[bold green]실시간 감시 시작[/]\n"
            f"[dim]{downloads_dir}[/]\n\n"
            f"새 파일이 감지되면 자동으로 분류됩니다.\n"
            f"[yellow]Ctrl+C[/] 를 눌러 종료",
            border_style="green",
        )
    )


def show_watch_event(filename: str, category: str, dst: Path) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    month = dst.parent.name  # YYYY-MM
    console.print(
        f"[dim]{ts}[/]  [green]✓[/]  [white]{filename}[/]  →  [cyan]{category}/{month}/[/]"
    )


# ── 상태 ──────────────────────────────────────────────────────────────────────

def show_status(downloads_dir: Path) -> None:
    table = Table(title="현재 Downloads 폴더 상태", header_style="bold magenta")
    table.add_column("폴더", style="cyan")
    table.add_column("파일 수", justify="right")
    table.add_column("크기", justify="right", style="yellow")

    total_files = 0
    total_size = 0

    root_files = [
        f for f in downloads_dir.iterdir()
        if f.is_file() and not f.name.startswith(".")
    ]
    root_size = sum(f.stat().st_size for f in root_files)
    table.add_row("[bold]루트 (미분류)[/]", str(len(root_files)), format_size(root_size))
    total_files += len(root_files)
    total_size += root_size

    all_folders = list(CATEGORIES.keys()) + ["Others", "Archive"]
    for name in all_folders:
        folder = downloads_dir / name
        if not folder.exists():
            continue
        files = [f for f in folder.rglob("*") if f.is_file() and not f.name.startswith(".")]
        size = sum(f.stat().st_size for f in files)
        table.add_row(name, str(len(files)), format_size(size))
        total_files += len(files)
        total_size += size

    console.print(table)
    console.print(f"\n[bold]총계:[/] {total_files}개 파일 / {format_size(total_size)}")
