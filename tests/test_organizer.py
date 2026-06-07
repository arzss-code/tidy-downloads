import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from organizer import (  # noqa: E402
    OrganizerConfig,
    get_target_folder,
    get_unique_destination,
    organize_existing,
)


def make_test_config() -> OrganizerConfig:
    return OrganizerConfig(
        folders=[
            "Dokumen/PDF",
            "Magang Kerja/CV Resume",
            "Lainnya/Belum Terkategori",
        ],
        extension_rules={
            ".pdf": "Dokumen/PDF",
            ".txt": "Dokumen/Text CSV",
        },
        keyword_rules=[
            {
                "folder": "Magang Kerja/CV Resume",
                "keywords": ["cv", "resume"],
            }
        ],
        fallback_folder="Lainnya/Belum Terkategori",
        log_file="Lainnya/organizer-log.txt",
        watch_paths=[],
    )


class TestOrganizer(unittest.TestCase):
    def test_keyword_rule_has_priority(self):
        config = make_test_config()
        file_path = Path("Arya_CV.pdf")

        self.assertEqual(
            get_target_folder(file_path, config),
            "Magang Kerja/CV Resume",
        )

    def test_extension_rule(self):
        config = make_test_config()
        file_path = Path("book.pdf")

        self.assertEqual(
            get_target_folder(file_path, config),
            "Dokumen/PDF",
        )

    def test_fallback_rule(self):
        config = make_test_config()
        file_path = Path("unknown.xyz")

        self.assertEqual(
            get_target_folder(file_path, config),
            "Lainnya/Belum Terkategori",
        )

    def test_unique_destination(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            existing = folder / "file.pdf"
            existing.write_text("old", encoding="utf-8")

            destination = get_unique_destination(folder, "file.pdf")

            self.assertEqual(destination.name, "file (1).pdf")

    def test_organize_existing_moves_file(self):
        config = make_test_config()

        with tempfile.TemporaryDirectory() as temp_dir:
            base = Path(temp_dir)
            sample = base / "book.pdf"
            sample.write_text("content", encoding="utf-8")

            count = organize_existing(base, config)

            self.assertEqual(count, 1)
            self.assertTrue((base / "Dokumen/PDF/book.pdf").exists())


if __name__ == "__main__":
    unittest.main()
