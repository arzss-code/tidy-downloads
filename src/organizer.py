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
import stat
import sys
import time
from datetime import datetime
from pathlib import Path

from classifier import OrganizerConfig, get_target_folder, validate_rules


TEMP_DOWNLOAD_EXTENSIONS = {
    ".crdownload",
    ".tmp",
    ".download",
    ".part",
    ".partial",
    ".opdownload",
    ".aria2",
    ".fdmdownload",
    ".mdmpart",
}

# Files a download manager keeps next to an unfinished download.
DOWNLOAD_STATE_SUFFIXES = (".mdm.json", ".mdmpart", ".aria2", ".part")

SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}
HIDDEN_OR_SYSTEM = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_SYSTEM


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

    config = OrganizerConfig(
        extension_rules={key.lower(): value for key, value in data.get("extension_rules", {}).items()},
        keyword_rules=data.get("keyword_rules", []),
        fallback_folder=data.get("fallback_folder", "Lainnya"),
        log_file=data.get("log_file", "Lainnya/organizer-log.txt"),
        watch_paths=data.get("watch_paths", []),
        type_groups={
            name: [extension.lower() for extension in extensions]
            for name, extensions in data.get("type_groups", {}).items()
        },
        inbox_folders=data.get("inbox_folders", []),
    )
    validate_rules(config)
    return config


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
    """Return True if file is an incomplete download or belongs to one."""
    name = file_path.name.lower()
    if file_path.suffix.lower() in TEMP_DOWNLOAD_EXTENSIONS or name.endswith(DOWNLOAD_STATE_SUFFIXES):
        return True

    return any(file_path.with_name(file_path.name + suffix).exists() for suffix in DOWNLOAD_STATE_SUFFIXES)


def is_system_file(file_path: Path) -> bool:
    """Return True for hidden/system files, e.g. the desktop.ini that styles the Downloads folder."""
    if file_path.name.lower() in SYSTEM_FILES:
        return True
    try:
        attributes = getattr(file_path.stat(), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attributes & HIDDEN_OR_SYSTEM)


def is_file_locked(file_path: Path) -> bool:
    """
    Return True if another program holds the file open (Windows).

    Renaming a file to its own name changes nothing, but fails while it is locked. Moving a
    locked file would copy it and leave the original behind.
    """
    try:
        file_path.rename(file_path)
    except OSError:
        return True
    return False


def is_file_ready(file_path: Path, checks: int = 3, delay: float = 0.5) -> bool:
    """
    Return True if file size is stable and no program holds the file open.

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
            return not is_file_locked(file_path)

        previous_size = current_size
        time.sleep(delay)

    return False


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


def organize_file(
    file_path: Path,
    base_path: Path,
    config: OrganizerConfig,
    dry_run: bool = False,
    ready: bool = False,
) -> bool:
    """Organize a single file inside a base folder. Pass ready=True if is_file_ready was already checked."""
    if not file_path.exists() or not file_path.is_file():
        return False

    try:
        if file_path.resolve() == get_log_path(base_path, config).resolve():
            return False
    except FileNotFoundError:
        pass

    if is_system_file(file_path) or is_temporary_download(file_path):
        return False

    target_folder = get_target_folder(file_path, config)
    target_path = base_path / target_folder
    in_inbox = file_path.parent != base_path
    if file_path.parent == target_path or (in_inbox and target_folder == config.fallback_folder):
        return False

    if not ready and not is_file_ready(file_path):
        return False

    message = f"{file_path.name} -> {target_folder}"

    if dry_run:
        print(f"[DRY RUN] {base_path.name}: {message}")
        return True

    try:
        destination = get_unique_destination(target_path, file_path.name)
        shutil.move(str(file_path), str(destination))
        print(f"[OK] {base_path.name}: {message}")
        write_log(base_path, config, f"Moved: {message}")
        return True
    except Exception as exc:
        print(f"[FAILED] {file_path.name}: {exc}")
        write_log(base_path, config, f"Failed: {file_path.name} | {exc}")
        return False


def list_files(base_path: Path, config: OrganizerConfig) -> list[Path]:
    """List loose files in the base folder and in its inbox folders."""
    sources = [base_path, *(base_path / folder for folder in config.inbox_folders)]
    return [item for source in sources if source.is_dir() for item in source.iterdir() if item.is_file()]


def organize_new_files(base_path: Path, config: OrganizerConfig, seen: set[Path], dry_run: bool = False) -> list[Path]:
    """
    Organize files that are not in `seen` yet and return the ones that moved.

    Unfinished downloads stay out of `seen`, so the next poll tries them again.
    """
    moved: list[Path] = []

    for file_path in list_files(base_path, config):
        if file_path in seen or is_temporary_download(file_path):
            continue
        # A file already in its folder needs no readiness wait. With many of them the first
        # poll would otherwise take half a second each.
        if file_path.parent == base_path / get_target_folder(file_path, config):
            seen.add(file_path)
            continue
        # Check readiness once: a second check could pass after the first one failed,
        # which would mark the file as seen without ever moving it.
        if not is_file_ready(file_path):
            continue
        if organize_file(file_path, base_path, config, dry_run=dry_run, ready=True):
            moved.append(file_path)
        seen.add(file_path)

    seen.intersection_update(list_files(base_path, config))
    return moved


def organize_existing(base_path: Path, config: OrganizerConfig, dry_run: bool = False) -> int:
    """Organize all files directly inside a base folder."""
    if not base_path.exists():
        raise FileNotFoundError(f"Folder not found: {base_path}")

    moved_count = 0

    for file_path in list_files(base_path, config):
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
    print("Watching folders:")
    for path in paths:
        print(f"- {path}")

    print("\nAuto organizer is running. Press CTRL + C to stop.\n")

    seen_files: dict[Path, set[Path]] = {path: set() for path in paths}
    last_errors: dict[Path, str] = {}

    try:
        while True:
            for path in paths:
                try:
                    organize_new_files(path, config, seen_files[path], dry_run=dry_run)
                    last_errors.pop(path, None)
                except OSError as exc:
                    # Keep watching, and report a repeating error only once.
                    if last_errors.get(path) != str(exc):
                        last_errors[path] = str(exc)
                        print(f"[ERROR] {path}: {exc}")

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
