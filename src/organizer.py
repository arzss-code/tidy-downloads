"""
Tidy Downloads - Core Organizer

Features:
- Organize one or more folders
- Watch one or more folders in real time
- Categorize files by keyword rules and extension rules
- Prevent duplicate filename overwrite
- No file deletion

Author: Atsiila Arya Nabiih
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


TEMP_DOWNLOAD_EXTENSIONS = {
    ".crdownload",
    ".tmp",
    ".download",
    ".part",
}


def get_app_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent

def get_bundled_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent

PROJECT_ROOT = get_app_dir()
DEFAULT_DOWNLOADS_PATH = Path.home() / "Downloads"
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "rules.json"


@dataclass
class OrganizerConfig:
    folders: list[str]
    extension_rules: dict[str, str]
    keyword_rules: list[dict[str, Any]]
    fallback_folder: str
    log_file: str
    watch_paths: list[str]


def resolve_user_path(path_text: str) -> Path:
    """Resolve a user path with support for ~ and environment-like user home path."""
    return Path(path_text).expanduser().resolve()


def load_config(config_path: Path = DEFAULT_CONFIG_PATH) -> OrganizerConfig:
    """Load organizer rules from JSON config."""
    if not config_path.exists():
        bundled_config = get_bundled_dir() / "config" / "rules.json"
        if bundled_config.exists():
            config_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(bundled_config, config_path)
        else:
            raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return OrganizerConfig(
        folders=data.get("folders", []),
        extension_rules={key.lower(): value for key, value in data.get("extension_rules", {}).items()},
        keyword_rules=data.get("keyword_rules", []),
        fallback_folder=data.get("fallback_folder", "Lainnya/Belum Terkategori"),
        log_file=data.get("log_file", "Lainnya/organizer-log.txt"),
        watch_paths=data.get("watch_paths", []),
    )


def create_folders(base_path: Path, config: OrganizerConfig) -> None:
    """Create all configured folders inside a base path."""
    for folder in config.folders:
        (base_path / folder).mkdir(parents=True, exist_ok=True)


def get_log_path(base_path: Path, config: OrganizerConfig) -> Path:
    return base_path / config.log_file


def write_log(base_path: Path, config: OrganizerConfig, message: str) -> None:
    """Write activity log to the target folder log file."""
    log_path = get_log_path(base_path, config)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_path.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {message}\n")


def is_temporary_download(file_path: Path) -> bool:
    """Return True if file is a temporary/incomplete browser download."""
    return file_path.suffix.lower() in TEMP_DOWNLOAD_EXTENSIONS


def is_file_ready(file_path: Path, checks: int = 3, delay: float = 0.5) -> bool:
    """
    Return True if file size is stable.

    This helps avoid moving incomplete downloads.
    """
    if not file_path.exists() or not file_path.is_file():
        return False

    if is_temporary_download(file_path):
        return False

    previous_size = -1

    for _ in range(checks):
        try:
            current_size = file_path.stat().st_size
        except FileNotFoundError:
            return False

        if current_size == previous_size:
            return True

        previous_size = current_size
        time.sleep(delay)

    return True


def get_unique_destination(destination_folder: Path, filename: str) -> Path:
    """Return destination path without overwriting an existing file."""
    destination_folder.mkdir(parents=True, exist_ok=True)

    destination = destination_folder / filename

    if not destination.exists():
        return destination

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1

    while True:
        destination = destination_folder / f"{stem} ({counter}){suffix}"
        if not destination.exists():
            return destination
        counter += 1


def match_keyword_rule(file_path: Path, config: OrganizerConfig) -> str | None:
    """Match file using keyword rules. Keyword rules have higher priority."""
    filename = file_path.name.lower()

    for rule in config.keyword_rules:
        target_folder = rule.get("folder")
        keywords = rule.get("keywords", [])

        if not target_folder:
            continue

        for keyword in keywords:
            if str(keyword).lower() in filename:
                return target_folder

    return None


def match_extension_rule(file_path: Path, config: OrganizerConfig) -> str | None:
    """Match file using extension rules."""
    filename = file_path.name.lower()

    if filename.endswith(".blade.php"):
        return config.extension_rules.get(".blade.php")

    return config.extension_rules.get(file_path.suffix.lower())


def get_target_folder(file_path: Path, config: OrganizerConfig) -> str:
    """Return target folder based on keyword, extension, or fallback rules."""
    keyword_target = match_keyword_rule(file_path, config)
    if keyword_target:
        return keyword_target

    extension_target = match_extension_rule(file_path, config)
    if extension_target:
        return extension_target

    return config.fallback_folder


def organize_file(file_path: Path, base_path: Path, config: OrganizerConfig, dry_run: bool = False) -> bool:
    """Organize a single file inside a base folder."""
    if not file_path.exists() or not file_path.is_file():
        return False

    try:
        if file_path.resolve() == get_log_path(base_path, config).resolve():
            return False
    except FileNotFoundError:
        pass

    if is_temporary_download(file_path):
        return False

    if not is_file_ready(file_path):
        return False

    target_folder = get_target_folder(file_path, config)
    target_path = base_path / target_folder
    destination = get_unique_destination(target_path, file_path.name)
    message = f"{file_path.name} -> {target_folder}"

    if dry_run:
        print(f"[DRY RUN] {base_path.name}: {message}")
        return True

    try:
        shutil.move(str(file_path), str(destination))
        print(f"[OK] {base_path.name}: {message}")
        write_log(base_path, config, f"Moved: {message}")
        return True
    except Exception as exc:
        print(f"[FAILED] {file_path.name}: {exc}")
        write_log(base_path, config, f"Failed: {file_path.name} | {exc}")
        return False


def organize_existing(base_path: Path, config: OrganizerConfig, dry_run: bool = False) -> int:
    """Organize all files directly inside a base folder."""
    if not base_path.exists():
        raise FileNotFoundError(f"Folder not found: {base_path}")

    create_folders(base_path, config)

    moved_count = 0

    for file_path in list(base_path.iterdir()):
        if file_path.is_file():
            if organize_file(file_path, base_path, config, dry_run=dry_run):
                moved_count += 1

    print(f"Finished {base_path}. Processed {moved_count} file(s).")
    return moved_count


def get_watch_paths_from_config(config: OrganizerConfig, fallback_path: Path = DEFAULT_DOWNLOADS_PATH) -> list[Path]:
    """Return configured watch paths, or fallback to Downloads."""
    if not config.watch_paths:
        return [fallback_path.expanduser().resolve()]

    paths: list[Path] = []

    for raw_path in config.watch_paths:
        path = Path(raw_path).expanduser().resolve()
        if path.exists() and path.is_dir():
            paths.append(path)

    return paths or [fallback_path.expanduser().resolve()]


def organize_multiple(paths: list[Path], config: OrganizerConfig, dry_run: bool = False) -> int:
    """Organize multiple folders once."""
    total = 0
    for path in paths:
        total += organize_existing(path, config, dry_run=dry_run)
    return total


def watch_paths(paths: list[Path], config: OrganizerConfig, dry_run: bool = False, interval: float = 3.0) -> None:
    """
    Watch multiple folders using simple polling.

    This avoids external dependencies and keeps the project lightweight.
    """
    for path in paths:
        create_folders(path, config)

    print("Watching folders:")
    for path in paths:
        print(f"- {path}")

    print("\nOrganizing existing files first...\n")
    organize_multiple(paths, config, dry_run=dry_run)

    seen_files: dict[Path, set[Path]] = {
        path: {item.resolve() for item in path.iterdir() if item.is_file()}
        for path in paths
    }

    print("\nAuto organizer is running. Press CTRL + C to stop.\n")

    try:
        while True:
            for path in paths:
                current_files = {item.resolve() for item in path.iterdir() if item.is_file()}
                new_files = current_files - seen_files.get(path, set())

                for file_resolved in new_files:
                    organize_file(Path(file_resolved), path, config, dry_run=dry_run)

                seen_files[path] = {item.resolve() for item in path.iterdir() if item.is_file()}

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\nAuto organizer stopped.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Organize your folders automatically.")

    parser.add_argument(
        "--path",
        type=Path,
        default=None,
        help="Single folder path to organize. If omitted, config watch_paths or Downloads will be used.",
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="Path to rules.json config file.",
    )

    parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch folder(s) and organize new files automatically.",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview moves without moving files.",
    )

    parser.add_argument(
        "--interval",
        type=float,
        default=3.0,
        help="Polling interval in seconds for watch mode.",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_config(args.config.expanduser().resolve())

    if args.path:
        paths = [args.path.expanduser().resolve()]
    else:
        paths = get_watch_paths_from_config(config)

    if args.watch:
        watch_paths(paths, config, dry_run=args.dry_run, interval=args.interval)
    else:
        organize_multiple(paths, config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
