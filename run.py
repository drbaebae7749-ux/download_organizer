"""
진입점. 필요한 패키지를 자동으로 설치한 뒤 main()을 실행한다.
"""
import subprocess
import sys
from pathlib import Path

REQUIRED = ["watchdog", "rich"]


def _install_missing() -> None:
    missing = []
    for package in REQUIRED:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if not missing:
        return

    print(f"필요한 패키지를 설치합니다: {', '.join(missing)}")

    # --user 설치 시도 → 실패 시 --break-system-packages 로 재시도 (Homebrew Python 환경 대응)
    base_cmd = [sys.executable, "-m", "pip", "install", *missing, "-q"]
    for extra_flags in ([["--user"], ["--break-system-packages"]]):
        result = subprocess.run(base_cmd + extra_flags, capture_output=True)
        if result.returncode == 0:
            break
    else:
        # 두 방법 모두 실패하면 오류 출력 후 종료
        sys.stderr.write(result.stderr.decode())
        sys.exit(1)

    print("설치 완료.\n")


def _ensure_project_in_path() -> None:
    project_dir = str(Path(__file__).parent.resolve())
    if project_dir not in sys.path:
        sys.path.insert(0, project_dir)


if __name__ == "__main__":
    _install_missing()
    _ensure_project_in_path()

    from main import main
    main()
