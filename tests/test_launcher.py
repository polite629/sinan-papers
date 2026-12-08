"""Storage selection tests. Run: python3 -m unittest discover -s tests"""
import io
import os
import tempfile
import unittest
from contextlib import ExitStack, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import launcher


@unittest.skipIf(os.name == "nt", "WSL and Linux paths cannot be represented on native Windows")
class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        # Resolve: on macOS the temporary directory is reached through a symlink.
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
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


class OutputTests(unittest.TestCase):
    def test_redirected_output_survives_a_narrow_encoding(self):
        # A data directory may have a Chinese name even though Sinan's own messages are ASCII.
        raw = io.BytesIO()
        narrow = io.TextIOWrapper(raw, encoding="cp1252", newline="\n")  # like a redirected stream on Windows
        with patch.object(launcher.sys, "stdout", narrow), patch.object(launcher.sys, "stderr", None):
            launcher.safe_output()
            print(r"D:\研究資料\Sinan", file=launcher.sys.stdout)
            launcher.sys.stdout.flush()
        self.assertEqual(raw.getvalue().decode("utf-8"), "D:\\研究資料\\Sinan\n")


class WindowsLauncherTests(unittest.TestCase):
    """Native Windows behaviour, simulated on any OS by patching the platform checks."""

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        # Resolve: on macOS the temporary directory is reached through a symlink.
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.d_drive = self.root / "D"
        for key, value in (("WINDOWS", True), ("PREFERENCE", self.root / "AppData/sinan/data-dir"),
                           ("LEGACY", self.root / "Local/sinan"), ("WINDOWS_D_LIBRARY", self.d_drive / "SinanData"),
                           ("WINDOWS_HOME_LIBRARY", self.root / "home/SinanData"), ("on_wsl", lambda: False)):
            self.stack.enter_context(patch.object(launcher, key, value))
        self.output = self.stack.enter_context(redirect_stdout(io.StringIO()))

    def test_messages_are_ascii(self):
        launcher.choose(str(self.root / "lib"), True)
        self.assertTrue(self.output.getvalue().isascii(), self.output.getvalue())

    def test_default_prefers_d_drive_then_profile(self):
        self.assertEqual(launcher.default_directory(None)[0], str(self.root / "home/SinanData"))
        self.d_drive.mkdir()
        path, reason = launcher.default_directory(None)
        self.assertEqual(path, str(self.d_drive / "SinanData"))
        self.assertIn(r"D:\SinanData", reason)

    def test_config_and_venv_locations(self):
        with patch.dict("os.environ", {"APPDATA": str(self.root / "Roaming")}):
            self.assertEqual(launcher.config_home(), self.root / "Roaming")
        self.assertEqual(launcher.venv_python(), launcher.PROJECT / ".venv/Scripts/python.exe")

    def test_relative_path_rejected(self):
        with self.assertRaisesRegex(ValueError, "absolute path"):
            launcher.normalize(r"papers\sinan")
        self.assertEqual(launcher.normalize(str(self.root / "lib")), (self.root / "lib").resolve())

    def run_main(self, *argv):
        with patch.object(launcher.sys, "argv", ["launcher.py", *argv]):
            launcher.main()

    def test_runs_server_as_child_process(self):
        library = self.root / "lib"
        python = self.root / "project/.venv/Scripts/python.exe"
        python.parent.mkdir(parents=True)
        python.write_text("")
        (self.root / "project/requirements.txt").write_text("x\n")
        (self.root / "project/.venv/sinan-requirements.txt").write_text("x\n")
        run = self.stack.enter_context(patch.object(launcher.subprocess, "run",
                                                    return_value=launcher.subprocess.CompletedProcess([], 3)))
        self.stack.enter_context(patch.object(launcher, "PROJECT", self.root / "project"))
        self.stack.enter_context(patch.object(launcher, "choose", return_value=library))
        with self.assertRaises(SystemExit) as stop:
            self.run_main("--yes")
        self.assertEqual(stop.exception.code, 3)
        cmd, env = run.call_args.args[0], run.call_args.kwargs["env"]
        self.assertEqual(cmd, [str(python), str(self.root / "project/server.py"), "--open-browser"])
        self.assertEqual(env["SINAN_DATA"], str(library))

    def test_packaged_build_runs_server_in_process(self):
        calls = []
        fake_server = type("FakeServer", (), {"run": staticmethod(lambda open_browser: calls.append(open_browser))})
        self.stack.enter_context(patch.object(launcher, "FROZEN", True))
        self.stack.enter_context(patch.object(launcher, "choose", return_value=self.root / "lib"))
        self.stack.enter_context(patch.dict("sys.modules", {"server": fake_server}))
        self.stack.enter_context(patch.dict("os.environ", {}))
        self.run_main("--yes", "--no-browser")
        self.assertEqual(calls, [False])
        self.assertEqual(launcher.os.environ["SINAN_DATA"], str(self.root / "lib"))
