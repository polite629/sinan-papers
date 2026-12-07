"""Storage selection tests. Run: python3 -m unittest discover -s tests"""
import io
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import launcher


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.legacy = self.root / "old"
        self.pref = self.root / "profile/data-dir"
        self.drive = self.root / "mounted/Sinan"
        for key, value in (("PREFERENCE", self.pref), ("LEGACY", self.legacy), ("D_LIBRARY", self.drive)):
            self.stack.enter_context(patch.object(launcher, key, value))
        self.stack.enter_context(patch("launcher.sys.stdin.isatty", return_value=True))
        self.output = self.stack.enter_context(redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch("launcher.on_wsl", return_value=True))

    def test_drive_then_saved_then_override(self):
        with patch.object(Path, "is_mount", return_value=True):
            self.assertEqual(launcher.default_directory(None)[0], str(self.drive))
        launcher.remember(self.legacy)
        self.assertEqual(launcher.default_directory(None)[0], str(self.legacy))
        self.assertEqual(launcher.default_directory("/override")[0], "/override")

    def test_unmounted_drive(self):
        with patch.object(Path, "is_mount", return_value=False):
            self.assertEqual(launcher.default_directory(None)[0], str(self.legacy))
            with self.assertRaisesRegex(ValueError, "not mounted"):
                launcher.normalize(r"D:\Research Notes\Sinan")

    def test_typed_windows_path(self):
        with patch.object(Path, "is_mount", return_value=True):
            self.assertEqual(launcher.normalize(r"E:\Research Notes\Sinan"), Path("/mnt/e/Research Notes/Sinan"))

    def test_confirm_alternative_preserves_old_library(self):
        self.legacy.mkdir()
        old_db = self.legacy / "papers.sqlite3"
        old_db.write_bytes(b"old library")
        target = self.root / "Research Papers"
        with patch("builtins.input", side_effect=[str(target), ""]):
            self.assertEqual(launcher.choose(str(self.drive), False), target)
        self.assertIn("Previous library", self.output.getvalue())
        self.assertEqual(old_db.read_bytes(), b"old library")
        self.assertFalse(self.drive.exists())
        self.assertEqual(self.pref.read_text().strip(), str(target))
        with patch("builtins.input", return_value=""):
            self.assertEqual(launcher.choose(None, False), target)

    def test_quit_has_no_side_effect(self):
        with patch("builtins.input", side_effect=[str(self.root/"alternative"), "q"]):
            with self.assertRaises(SystemExit):
                launcher.choose(str(self.drive), False)
        self.assertFalse(self.pref.exists())
        self.assertFalse(self.drive.exists())
        self.assertFalse((self.root/"alternative").exists())

    def test_invalid_unattended_choice(self):
        regular_file = self.root / "paper.pdf"
        regular_file.write_bytes(b"pdf")
        with self.assertRaisesRegex(ValueError, "is a file"):
            launcher.choose(str(regular_file), True)
        self.assertFalse(self.pref.exists())
