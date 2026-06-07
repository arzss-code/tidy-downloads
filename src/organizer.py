"""
Tidy Downloads

A lightweight downloads organizer that can:
- Organize existing files in the Downloads folder
- Watch the Downloads folder in real time
- Move files into structured folders based on file extension and filename keywords
- Avoid overwriting duplicate filenames

Author: Atsiila Arya Nabiih
"""

from __future__ import annotations

import argparse
import json
import shutil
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


DEFAULT_DOWNLOADS_PATH = Path.home() / "Downloads"
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "rules.json"


@dataclass
class OrganizerConfig:
    folders: list[str]
    extension_rules: dict[str, str]
    keyword_rules: list[dict[str, Any]]
    fallback_folder: str
    log_file: str


def load_config(config_path: Path) -> OrganizerConfig:
    """Load organizer rules from a JSON config file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return OrganizerConfig(
        folders=data.get("folders", []),
        extension_rules={k.lower(): v for k, v in data.get("extension_rules", {}).items()},
        keyword_rules=data.get("keyword_rules", []),
        fallback_folder=data.get("fallback_folder", "Lainnya/Belum Terkategori"),
        log_file=data.get("log_file", "Lainnya/organizer-log.txt"),
    )


def create_folders(downloads_path: Path, config: OrganizerConfig) -> None:
    """Create all target folders."""
    for folder in config.folders:
        (downloads_path / folder).mkdir(parents=True, exist_ok=True)


def write_log(downloads_path: Path, config: OrganizerConfig, message: str) -> None:
    """Write activity log to a text file."""
    log_path = downloads_path / config.log_file
    log_path.parent.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with log_path.open("a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {message}\n")


def is_temporary_download(file_path: Path) -> bool:
    """Check whether the file is still a temporary browser download."""
    return file_path.suffix.lower() in TEMP_DOWNLOAD_EXTENSIONS


def is_file_ready(file_path: Path, checks: int = 3, delay: float = 1.0) -> bool:
    """Check whether a file is ready to be moved by waiting until size is stable."""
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
    """Return a safe destination path that does not overwrite an existing file."""
    destination_folder.mkdir(parents=True, exist_ok=True)

    destination = destination_folder / filename

    if not destination.exists():
        return destination

    stem = Path(filename).stem
    suffix = Path(filename).suffix
    counter = 1

    while True:
        new_name = f"{stem} ({counter}){suffix}"
        destination = destination_folder / new_name

        if not destination.exists():
            return destination

        counter += 1


def match_keyword_rule(file_path: Path, config: OrganizerConfig) -> str | None:
    """Match file by filename keyword rules."""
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
    """Match file by extension rules."""
    filename = file_path.name.lower()

    if filename.endswith(".blade.php"):
        return config.extension_rules.get(".blade.php")

    suffix = file_path.suffix.lower()
    return config.extension_rules.get(suffix)


def get_target_folder(file_path: Path, config: OrganizerConfig) -> str:
    """Determine target folder from keyword rules, then extension rules."""
    keyword_target = match_keyword_rule(file_path, config)

    if keyword_target:
        return keyword_target

    extension_target = match_extension_rule(file_path, config)

    if extension_target:
        return extension_target

    return config.fallback_folder


def organize_file(file_path: Path, downloads_path: Path, config: OrganizerConfig, dry_run: bool = False) -> bool:
    """Organize a single file."""
    if not file_path.exists() or not file_path.is_file():
        return False

    try:
        log_path = (downloads_path / config.log_file).resolve()
        if file_path.resolve() == log_path:
            return False
    except FileNotFoundError:
        pass

    if is_temporary_download(file_path):
        return False

    if not is_file_ready(file_path):
        return False

    target_folder = get_target_folder(file_path, config)
    target_path = downloads_path / target_folder
    destination = get_unique_destination(target_path, file_path.name)

    message = f"{file_path.name} -> {target_folder}"

    if dry_run:
        print(f"[DRY RUN] {message}")
        return True

    try:
        shutil.move(str(file_path), str(destination))
        print(f"[OK] {message}")
        write_log(downloads_path, config, f"Moved: {message}")
        return True
    except Exception as exc:
        print(f"[FAILED] {file_path.name}: {exc}")
        write_log(downloads_path, config, f"Failed: {file_path.name} | {exc}")
        return False


def organize_existing(downloads_path: Path, config: OrganizerConfig, dry_run: bool = False) -> None:
    """Organize all files directly inside Downloads."""
    create_folders(downloads_path, config)

    files = [path for path in downloads_path.iterdir() if path.is_file()]

    if not files:
        print("No files found in the root Downloads folder.")
        return

    moved_count = 0

    for file_path in files:
        if organize_file(file_path, downloads_path, config, dry_run=dry_run):
            moved_count += 1

    print(f"Finished. Processed {moved_count} file(s).")


def watch_downloads(downloads_path: Path, config: OrganizerConfig, dry_run: bool = False, interval: float = 3.0) -> None:
    """Watch Downloads using simple polling, with no external dependency."""
    create_folders(downloads_path, config)

    print(f"Watching: {downloads_path}")
    print("Press CTRL + C to stop.")
    print("Organizing existing files first...\n")

    organize_existing(downloads_path, config, dry_run=dry_run)

    seen_files = {path.resolve() for path in downloads_path.iterdir() if path.is_file()}

    print("\nAuto organizer is running...\n")

    try:
        while True:
            current_files = {path.resolve() for path in downloads_path.iterdir() if path.is_file()}
            new_files = current_files - seen_files

            for file_resolved in new_files:
                file_path = Path(file_resolved)
                organize_file(file_path, downloads_path, config, dry_run=dry_run)

            seen_files = {path.resolve() for path in downloads_path.iterdir() if path.is_file()}
            time.sleep(interval)

    except KeyboardInterrupt:
        print("\nAuto organizer stopped.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Organize your Downloads folder automatically."
    )

    parser.add_argument(
        "--path",
        type=Path,
        default=DEFAULT_DOWNLOADS_PATH,
        help="Target Downloads folder path. Default: current user's Downloads folder.",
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
        help="Watch the folder and organize new files automatically.",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview moves without actually moving files.",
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

    downloads_path: Path = args.path.expanduser().resolve()
    config_path: Path = args.config.expanduser().resolve()

    if not downloads_path.exists():
        raise FileNotFoundError(f"Target folder not found: {downloads_path}")

    config = load_config(config_path)

    if args.watch:
        watch_downloads(downloads_path, config, dry_run=args.dry_run, interval=args.interval)
    else:
        organize_existing(downloads_path, config, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
