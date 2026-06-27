import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

import display
from classifier import classify_file, is_classifiable
from config import DOWNLOADS_DIR
from history import Session


class DownloadsHandler(FileSystemEventHandler):
    """Downloads 루트에 새 파일이 생성되면 즉시 분류하고 이력에 기록한다."""

    def __init__(self, downloads_dir: Path) -> None:
        self.downloads_dir = downloads_dir

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        self._handle(Path(event.src_path))

    def on_moved(self, event) -> None:
        # 브라우저가 임시 파일을 완성 파일로 이름 변경할 때 처리
        if event.is_directory:
            return
        self._handle(Path(event.dest_path))

    def _handle(self, file: Path) -> None:
        time.sleep(1.0)  # 파일 쓰기 완료 대기

        if not file.exists():
            return
        if not is_classifiable(file, self.downloads_dir):
            return

        try:
            _, category, dst = classify_file(file, self.downloads_dir)

            session = Session("watch")
            session.record(file, dst)
            session.save()

            display.show_watch_event(file.name, category, dst)
        except Exception as e:
            display.show_error(f"{file.name}: {e}")


def start_watcher(downloads_dir: Path = DOWNLOADS_DIR) -> Observer:
    """감시를 시작하고 Observer 인스턴스를 반환한다."""
    handler = DownloadsHandler(downloads_dir)
    observer = Observer()
    observer.schedule(handler, str(downloads_dir), recursive=False)
    observer.start()
    return observer
