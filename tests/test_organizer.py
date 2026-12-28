import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from organizer import (  # noqa: E402
    OrganizerConfig,
    get_target_folder,
    get_unique_destination,
    is_file_ready,
    load_config,
    organize_existing,
    organize_new_files,
    watch_paths,
)


def make_test_config() -> OrganizerConfig:
    return OrganizerConfig(
        extension_rules={
            ".pdf": "Dokumen/PDF",
            ".txt": "Dokumen/Teks dan CSV",
        },
        keyword_rules=[
            {
                "folder": "Kerja/CV",
                "keywords": ["cv", "resume"],
            }
        ],
        fallback_folder="Lainnya",
        log_file="Lainnya/organizer-log.txt",
        watch_paths=[],
    )


class TestOrganizer(unittest.TestCase):
    def test_keyword_rule_has_priority(self):
        config = make_test_config()
        file_path = Path("Arya_CV.pdf")

        self.assertEqual(
            get_target_folder(file_path, config),
            "Kerja/CV",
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
            "Lainnya",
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


class TestBundledRules(unittest.TestCase):
    """File names modelled on downloads that used to be misfiled."""

    @classmethod
    def setUpClass(cls):
        cls.config = load_config(PROJECT_ROOT / "config" / "rules.json")

    def assert_folder(self, expected: str, *names: str):
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(get_target_folder(Path(name), self.config), expected)

    def test_keywords_match_whole_words_only(self):
        self.assert_folder("Kode/Web", "Internal System - Home.mhtml")
        self.assert_folder("Dokumen/PDF", "Internal System - Home.pdf")
        self.assert_folder("Dokumen/Excel", "Daftar Kebutuhan Material (BOM) (mrp.bom).xlsx")
        self.assert_folder("Dokumen/Excel", "Laporan Final Module.xlsx")

    def test_keywords_respect_file_type(self):
        self.assert_folder("Audio/Musik", "Beneath_the_Paper_Runes.mp3")
        self.assert_folder("Installer/Windows", "L120_x64_260UsHomeExportAsiaML.exe")
        self.assert_folder("Dokumen/Excel", "users_import_template (1).xlsx", "laporan_peserta.xlsx.xlsx")

    def test_exclude_keeps_company_cv_out_of_resume(self):
        self.assert_folder("Dokumen/PDF", "Laporan_Dana_CV Contoh Sejahtera_2026-01-01.pdf")

    def test_real_keyword_matches_still_work(self):
        self.assert_folder("Kerja/CV", "CV_Nama_Lengkap (1).pdf", "CV2026.pdf", "MyResume.docx")
        self.assert_folder("Kuliah/Laporan", "LaporanAkhir.docx", "Laporan Magang.pdf")
        self.assert_folder("Kerja/Magang", "PEDOMAN PKL, KKL, MAGANG.pdf")
        self.assert_folder("Kuliah/Presentasi", "slide6_profiling.pptx", "slides.pdf")
        self.assert_folder("Gambar/Screenshot", "Screenshot_20260924-144710.jpg")
        self.assert_folder("Data/Ekspor", "export_users_1785383489859.xlsx")
        self.assert_folder("Data/Database", "backup.sql")

    def test_screen_recordings(self):
        self.assert_folder("Video/Rekaman Layar", "Screencast_20260101.mp4", "2026-01-01 08-00-00.mkv")
        self.assert_folder("Video", "01-02-2026 Demo.mp4")

    def test_repository_archives(self):
        self.assert_folder("Kode/Repo GitHub", "portfolio-main.zip", "harbor-main (2).zip")

    def test_dotfiles_and_compound_extensions(self):
        self.assert_folder("Kode", ".gitignore")
        self.assert_folder("Kode/Web", "home.blade.php")
        self.assert_folder("Arsip", "kit.tar.gz", "workspace.tgz")

    def test_qa_documents(self):
        self.assert_folder("Kerja/QA", "01 Test Case (3).xlsx", "Testing Report Settings Module.xlsx", "UAT Report.pdf")

    def test_inbox_folders_are_rule_targets(self):
        used = {rule["folder"] for rule in self.config.keyword_rules} | set(self.config.extension_rules.values())
        parents = {folder.split("/")[0] for folder in used}
        self.assertEqual(set(self.config.inbox_folders) - parents, set())

    def test_unknown_type_group_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "rules.json"
            config_path.write_text('{"keyword_rules": [{"folder": "A", "types": ["typo"]}]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(config_path)


@patch("organizer.time.sleep", lambda _seconds: None)
class TestFileHandling(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.base = Path(temp_dir.name)
        self.config = load_config(PROJECT_ROOT / "config" / "rules.json")

    def add(self, name: str, content: bytes = b"x") -> Path:
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_signature_used_when_extension_is_missing(self):
        self.assertEqual(get_target_folder(self.add("get_image", b"\x89PNG\r\n\x1a\n"), self.config), "Gambar/PNG")
        self.assertEqual(get_target_folder(self.add("scan 07.54.15", b"%PDF-1.7"), self.config), "Dokumen/PDF")

    def test_unfinished_downloads_stay_in_place(self):
        kept = [
            self.add("movie.mp4.mdmpart"),
            self.add("movie.mp4.mdm.json"),
            self.add("setup.exe"),
            self.add("setup.exe.part"),
            self.add("desktop.ini"),
        ]
        self.assertEqual(organize_existing(self.base, self.config), 0)
        self.assertTrue(all(path.exists() for path in kept))

    def test_inbox_files_move_to_their_subfolder(self):
        self.add("Installer/setup.exe")
        unknown = self.add("Dokumen/unknown.xyz")
        self.assertEqual(organize_existing(self.base, self.config), 1)
        self.assertFalse((self.base / "Kuliah").exists(), "folders are created only when needed")
        self.assertTrue((self.base / "Installer/Windows/setup.exe").exists())
        self.assertTrue(unknown.exists())

    def test_dry_run_changes_nothing(self):
        self.add("book.pdf")
        self.assertEqual(organize_existing(self.base, self.config, dry_run=True), 1)
        self.assertEqual([item.name for item in self.base.iterdir()], ["book.pdf"])

    def test_growing_file_is_not_ready(self):
        path = self.add("video.mp4")

        def grow(_seconds: float) -> None:
            with path.open("ab") as file:
                file.write(b"x")

        with patch("organizer.time.sleep", grow):
            self.assertFalse(is_file_ready(path))

    def test_watch_retries_file_that_was_not_ready(self):
        self.add("book.pdf")
        seen: set[Path] = set()
        with patch("organizer.is_file_ready", side_effect=[False, True]):
            self.assertEqual(organize_new_files(self.base, self.config, seen), [])
        self.assertEqual(len(organize_new_files(self.base, self.config, seen)), 1)

    @unittest.skipUnless(os.name == "nt", "file locking is Windows behaviour")
    def test_open_file_is_left_alone_until_it_is_closed(self):
        path = self.add("book.pdf")
        seen: set[Path] = set()
        with path.open("rb"):
            self.assertEqual(organize_new_files(self.base, self.config, seen), [])
            self.assertFalse((self.base / "Dokumen/PDF/book.pdf").exists(), "no duplicate copy")
        self.assertEqual(organize_new_files(self.base, self.config, seen), [path])

    def test_files_already_in_place_are_not_waited_for(self):
        path = self.add("Arsip/old.zip")
        seen: set[Path] = set()
        with patch("organizer.is_file_ready") as ready:
            self.assertEqual(organize_new_files(self.base, self.config, seen), [])
        ready.assert_not_called()
        self.assertEqual(seen, {path})

    def test_watch_survives_a_folder_error(self):
        polls = [PermissionError("denied"), []]
        with patch("organizer.organize_new_files", side_effect=polls) as poll:
            with patch("organizer.time.sleep", side_effect=[None, KeyboardInterrupt]):
                watch_paths([self.base], self.config)
        self.assertEqual(poll.call_count, 2)


if __name__ == "__main__":
    unittest.main()
