"""
Tidy Downloads - File Classifier

Decides which folder a file belongs to. Order of checks:
1. Keyword rules (whole words, optionally limited to file types)
2. Extension rules (longest match first, so ".tar.gz" wins over ".gz")
3. File signature, only for files without a usable extension
4. Fallback folder
"""

from __future__ import annotations

import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict


class KeywordRule(TypedDict, total=False):
    folder: str
    keywords: list[str]
    patterns: list[str]
    exclude: list[str]
    types: list[str]


@dataclass
class OrganizerConfig:
    folders: list[str]
    extension_rules: dict[str, str]
    keyword_rules: list[KeywordRule]
    fallback_folder: str
    log_file: str
    watch_paths: list[str]
    type_groups: dict[str, list[str]] = field(default_factory=dict)
    inbox_folders: list[str] = field(default_factory=list)


CAMEL_BOUNDARY = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
WORD = re.compile(r"[^\W\d_]+|\d+")
USABLE_SUFFIX = re.compile(r"\.(?=[a-z0-9]*[a-z])[a-z0-9]{1,12}")
COPY_SUFFIX = re.compile(r"(?:\s*\(\d+\)|\s+-\s+(?:copy|salinan))+$", re.IGNORECASE)

SIGNATURES: list[tuple[bytes, str]] = [
    (b"%PDF-", ".pdf"),
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF8", ".gif"),
    (b"Rar!\x1a\x07", ".rar"),
    (b"7z\xbc\xaf\x27\x1c", ".7z"),
    (b"\x1f\x8b", ".gz"),
    (b"ID3", ".mp3"),
    (b"SQLite format 3\x00", ".sqlite"),
]
OFFICE_FOLDERS = {"word/": ".docx", "xl/": ".xlsx", "ppt/": ".pptx"}


def to_words(text: str) -> str:
    """Return text as lowercase words padded with spaces, e.g. "CV_Arya2026" -> " cv arya 2026 "."""
    return f" {' '.join(WORD.findall(text)).lower()} "


def has_keyword(name: str, keyword: str) -> bool:
    """Match a keyword or phrase on word boundaries, accepting a plural "s"."""
    phrase = to_words(keyword).strip()
    if not phrase:
        return False

    # The second form splits camelCase: "LaporanAkhir" -> "laporan akhir".
    for words in (to_words(name), to_words(CAMEL_BOUNDARY.sub(" ", name))):
        if f" {phrase} " in words or (len(phrase) >= 4 and f" {phrase}s " in words):
            return True
    return False


def known_extensions(config: OrganizerConfig) -> set[str]:
    known = set(config.extension_rules)
    for extensions in config.type_groups.values():
        known.update(extensions)
    return known


def detect_by_signature(file_path: Path) -> str:
    """Return an extension based on the first bytes, or "" if unknown."""
    try:
        with file_path.open("rb") as file:
            header = file.read(16)
        if header.startswith(b"PK\x03\x04"):
            with zipfile.ZipFile(file_path) as archive:
                names = archive.namelist()
            for folder, extension in OFFICE_FOLDERS.items():
                if any(name.startswith(folder) for name in names):
                    return extension
            return ".zip"
    except (OSError, zipfile.BadZipFile):
        return ""

    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return ".webp"
    if header[4:8] == b"ftyp":
        return ".mp4"
    for signature, extension in SIGNATURES:
        if header.startswith(signature):
            return extension
    return ""


def get_extension(file_path: Path, config: OrganizerConfig) -> str:
    """Return the longest known extension, including dotfiles such as ".gitignore"."""
    name = file_path.name.lower()
    known = known_extensions(config)

    for index, character in enumerate(name):
        if character == "." and name[index:] in known:
            return name[index:]

    suffix = file_path.suffix.lower()
    if USABLE_SUFFIX.fullmatch(suffix):
        return suffix
    return detect_by_signature(file_path)


def rule_matches(name: str, extension: str, rule: KeywordRule, config: OrganizerConfig) -> bool:
    types = rule.get("types", [])
    if types and not any(extension in config.type_groups.get(group, []) for group in types):
        return False

    if any(has_keyword(name, keyword) for keyword in rule.get("exclude", [])):
        return False

    if any(has_keyword(name, keyword) for keyword in rule.get("keywords", [])):
        return True
    return any(re.search(pattern, name, re.IGNORECASE) for pattern in rule.get("patterns", []))


def match_keyword_rule(file_path: Path, config: OrganizerConfig) -> str | None:
    """Match file using keyword rules. The first matching rule wins."""
    extension = get_extension(file_path, config)
    name = unicodedata.normalize("NFKC", file_path.name)
    if extension and name.lower().endswith(extension):
        name = name[: -len(extension)]
    name = COPY_SUFFIX.sub("", name)

    for rule in config.keyword_rules:
        folder = rule.get("folder")
        if folder and rule_matches(name, extension, rule, config):
            return folder
    return None


def match_extension_rule(file_path: Path, config: OrganizerConfig) -> str | None:
    """Match file using extension rules."""
    return config.extension_rules.get(get_extension(file_path, config))


def get_target_folder(file_path: Path, config: OrganizerConfig) -> str:
    """Return target folder based on keyword, extension, or fallback rules."""
    return (
        match_keyword_rule(file_path, config)
        or match_extension_rule(file_path, config)
        or config.fallback_folder
    )


def validate_rules(config: OrganizerConfig) -> None:
    """Fail early on typos that would silently disable a rule."""
    for rule in config.keyword_rules:
        folder = rule.get("folder", "?")
        for group in rule.get("types", []):
            if group not in config.type_groups:
                raise ValueError(f"Rule '{folder}' uses unknown type group '{group}'")
        for pattern in rule.get("patterns", []):
            try:
                re.compile(pattern)
            except re.error as exc:
                raise ValueError(f"Rule '{folder}' has invalid pattern '{pattern}': {exc}") from exc
