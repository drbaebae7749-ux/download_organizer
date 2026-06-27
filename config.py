from pathlib import Path

DOWNLOADS_DIR: Path = Path.home() / "Downloads"
ARCHIVE_AGE_DAYS: int = 90

CATEGORIES: dict = {
    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp",
        ".ico", ".tiff", ".tif", ".heic", ".heif", ".raw", ".cr2",
        ".nef", ".arw", ".dng",
    },
    "Documents": {
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".txt", ".md", ".csv", ".json", ".xml", ".odt", ".ods",
        ".odp", ".rtf", ".pages", ".numbers", ".keynote", ".epub",
        ".hwp", ".hwpx",
    },
    "Videos": {
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm",
        ".m4v", ".mpg", ".mpeg", ".3gp", ".ts", ".vob",
    },
    "Audio": {
        ".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma",
        ".opus", ".alac", ".aiff", ".mid", ".midi",
    },
    "Archives": {
        ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz",
        ".tgz", ".cab", ".iso",
    },
    "Code": {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css",
        ".java", ".cpp", ".c", ".h", ".go", ".rs", ".rb", ".php",
        ".sh", ".bat", ".ps1", ".swift", ".kt", ".sql", ".r",
        ".scala", ".dart", ".lua", ".yaml", ".toml", ".ini",
    },
    "Applications": {
        ".exe", ".dmg", ".pkg", ".deb", ".rpm", ".msi", ".apk", ".ipa",
    },
}

# 프로그램이 관리하는 하위 폴더 이름 (이 폴더 안의 파일은 재분류하지 않음)
MANAGED_FOLDERS: set = set(CATEGORIES.keys()) | {"Others", "Archive"}

# 다운로드 중인 임시 파일 확장자 (분류에서 제외)
TEMP_EXTENSIONS: set = {
    ".crdownload", ".part", ".download", ".tmp", ".!ut", ".partial",
}
