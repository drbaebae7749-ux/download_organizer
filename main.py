import argparse
import sys
import time

import display
from archiver import archive_all, reorganize_archive
from classifier import classify_all, reorganize_existing
from config import ARCHIVE_AGE_DAYS, DOWNLOADS_DIR
from history import Session, load_sessions, undo_file, undo_last, undo_session
from watcher import start_watcher


# ── 명령 핸들러 ───────────────────────────────────────────────────────────────

def cmd_classify(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    session = Session("classify")

    display.show_info("파일 분류 중...")
    results = classify_all(DOWNLOADS_DIR, session=session)
    display.show_classify_results(results)

    reorg = reorganize_existing(DOWNLOADS_DIR, session=session)
    display.show_reorganize_results(reorg)

    session.save()


def cmd_archive(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    session = Session("archive")

    display.show_info(f"{args.days}일 이상 된 파일을 Archive 폴더로 이동 중...")
    results = archive_all(DOWNLOADS_DIR, days=args.days, session=session)
    display.show_archive_results(results, args.days)

    reorg = reorganize_archive(DOWNLOADS_DIR, session=session)
    display.show_reorganize_results(reorg, "Archive 월별 재정렬 결과")

    session.save()


def cmd_watch(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    display.show_watch_start(DOWNLOADS_DIR)
    observer = start_watcher(DOWNLOADS_DIR)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        display.console.print("\n[yellow]실시간 감시를 종료했습니다.[/]")
    observer.join()


def cmd_all(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    session = Session("all")

    display.show_info("1단계: 파일 분류 + 월별 정렬 중...")
    classify_results = classify_all(DOWNLOADS_DIR, session=session)
    display.show_classify_results(classify_results)
    reorg = reorganize_existing(DOWNLOADS_DIR, session=session)
    display.show_reorganize_results(reorg)

    display.console.print()
    display.show_info(f"2단계: {args.days}일 이상 된 파일 아카이브 중...")
    archive_results = archive_all(DOWNLOADS_DIR, days=args.days, session=session)
    display.show_archive_results(archive_results, args.days)
    archive_reorg = reorganize_archive(DOWNLOADS_DIR, session=session)
    display.show_reorganize_results(archive_reorg, "Archive 월별 재정렬 결과")

    session.save()


def cmd_status(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    display.show_status(DOWNLOADS_DIR)


def cmd_history(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)
    sessions = load_sessions()
    display.show_history(sessions)


def cmd_undo(args: argparse.Namespace) -> None:
    display.show_header(DOWNLOADS_DIR)

    if args.file:
        results = undo_file(args.file)
        display.show_undo_results(results, f"'{args.file}' 되돌리기")

    elif args.id:
        results = undo_session(args.id)
        if not results:
            display.show_info(f"세션 ID '{args.id}'를 찾지 못했습니다. 'history' 명령으로 확인하세요.")
        else:
            display.show_undo_results(results, f"세션 [{args.id}] 되돌리기")

    else:
        session_info, results = undo_last()
        if session_info is None:
            display.show_info("되돌릴 이력이 없습니다.")
        else:
            op_label = {"classify": "분류", "archive": "아카이브", "all": "전체", "watch": "실시간"}.get(
                session_info["operation"], session_info["operation"]
            )
            title = f"최근 세션 되돌리기 [{session_info['id']} / {op_label}]"
            display.show_undo_results(results, title)


# ── CLI 파서 ──────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="organizer",
        description="Downloads 폴더 자동 정리 프로그램",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python main.py classify            파일을 카테고리/YYYY-MM/ 폴더로 분류
  python main.py archive             90일 이상 된 파일을 Archive로 이동
  python main.py archive --days 30   30일 이상 된 파일을 Archive로 이동
  python main.py watch               실시간 감시 및 자동 분류 시작
  python main.py all                 분류 + 아카이브 순서로 모두 실행
  python main.py status              현재 Downloads 폴더 상태 확인
  python main.py history             파일 이동 이력 확인
  python main.py undo                가장 최근 작업 되돌리기
  python main.py undo --id <ID>      특정 세션 되돌리기
  python main.py undo --file <파일명> 특정 파일만 되돌리기
        """,
    )

    sub = parser.add_subparsers(dest="command", metavar="명령어")

    sub.add_parser("classify", help="파일을 카테고리/YYYY-MM/ 폴더로 분류")

    archive_p = sub.add_parser("archive", help="오래된 파일을 Archive 폴더로 이동")
    archive_p.add_argument(
        "--days", type=int, default=ARCHIVE_AGE_DAYS, metavar="N",
        help=f"아카이브 기준 일수 (기본값: {ARCHIVE_AGE_DAYS})",
    )

    sub.add_parser("watch", help="실시간 감시 모드 (새 파일 자동 분류)")

    all_p = sub.add_parser("all", help="분류 + 아카이브 한 번에 실행")
    all_p.add_argument(
        "--days", type=int, default=ARCHIVE_AGE_DAYS, metavar="N",
        help=f"아카이브 기준 일수 (기본값: {ARCHIVE_AGE_DAYS})",
    )

    sub.add_parser("status", help="현재 Downloads 폴더 상태 확인")
    sub.add_parser("history", help="파일 이동 이력 확인")

    undo_p = sub.add_parser("undo", help="파일 이동 되돌리기")
    undo_group = undo_p.add_mutually_exclusive_group()
    undo_group.add_argument("--id", metavar="세션ID", help="특정 세션 되돌리기")
    undo_group.add_argument("--file", metavar="파일명", help="특정 파일만 되돌리기")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    dispatch = {
        "classify": cmd_classify,
        "archive": cmd_archive,
        "watch": cmd_watch,
        "all": cmd_all,
        "status": cmd_status,
        "history": cmd_history,
        "undo": cmd_undo,
    }
    dispatch[args.command](args)


if __name__ == "__main__":
    main()
