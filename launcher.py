"""Select a library and start Sinan. Only the standard library is needed here."""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
# A packaged build (PyInstaller) runs the server in-process instead of from a venv.
FROZEN = getattr(sys, "frozen", False)


def config_home():
    if WINDOWS:
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def default_library():
    """Where the server keeps its data when started without the launcher."""
    if WINDOWS:
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "sinan"
    return Path.home() / ".local/share/sinan"


LEGACY = default_library()
PREFERENCE = config_home() / "sinan/data-dir"
D_LIBRARY = Path("/mnt/d/SinanData")
WINDOWS_D_LIBRARY = Path("D:/SinanData")
WINDOWS_HOME_LIBRARY = Path.home() / "SinanData"


def safe_output():
    """Keep printing when a stream cannot encode the Chinese name, as with cp1252 on
    Windows: redirected output switches to UTF-8, and a console replaces what it cannot show."""
    for stream in (sys.stdout, sys.stderr):
        if stream is None or not hasattr(stream, "reconfigure"):
            continue
        try:
            if stream.isatty():
                stream.reconfigure(errors="replace")
            else:
                stream.reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def on_wsl():
    return "microsoft" in platform.release().lower() or "WSL_DISTRO_NAME" in os.environ


def default_directory(override):
    if override:
        return override, "specified for this launch"
    if PREFERENCE.is_file():
        saved = PREFERENCE.read_text(encoding="utf-8").strip()
        if saved:
            return saved, "last confirmed directory"
    if WINDOWS:
        if WINDOWS_D_LIBRARY.parent.is_dir():
            return str(WINDOWS_D_LIBRARY), r"Windows default: D:\SinanData"
        return str(WINDOWS_HOME_LIBRARY), r"Windows default: %USERPROFILE%\SinanData, no D: drive"
    if on_wsl() and D_LIBRARY.parent.is_mount():
        return str(D_LIBRARY), r"WSL default: D:\SinanData"
    reason = "D: is not mounted; Linux directory suggested" if on_wsl() else "default"
    return str(LEGACY), reason


def normalize(value):
    if not value or any(ord(c) < 32 for c in value):
        raise ValueError("Enter an absolute directory path.")
    drive = re.fullmatch(r"([a-zA-Z]):[\\/](.*)", value)
    if WINDOWS:
        path = Path(value).expanduser()
        if not path.is_absolute():
            raise ValueError(r"Use an absolute path, such as D:\SinanData or C:\Users\you\SinanData.")
        return path.resolve()
    if drive:
        if not on_wsl():
            raise ValueError("On Linux, enter an absolute Linux path.")
        path = Path("/mnt") / drive[1].lower() / drive[2].replace("\\", "/").lstrip("/")
    else:
        path = Path(value).expanduser()
    if not path.is_absolute():
        raise ValueError("Use an absolute path, such as /mnt/d/SinanData or ~/papers.")
    # Check the drive before resolving, as well as after following symlinks.
    for candidate in (path, path.resolve()):
        root = re.match(r"^(/mnt/[a-zA-Z])(?:/|$)", str(candidate))
        if on_wsl() and root and not Path(root[1]).is_mount():
            raise ValueError(f"{root[1]} is not mounted. Mount the drive or enter another path.")
    return path.resolve()


def remember(path):
    PREFERENCE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=PREFERENCE.parent, delete=False) as f:
        f.write(str(path) + "\n")
    os.replace(f.name, PREFERENCE)


def choose(override, unattended):
    value, reason = default_directory(override)
    # Terminal output stays ASCII so that any Windows console code page can show it.
    print(f"Sinan | Data directory ({reason})", flush=True)
    if (LEGACY / "papers.sqlite3").is_file() and str(LEGACY) != value:
        print(f"Previous library found at {LEGACY}. Enter that path to keep using it.")
    if not unattended and not sys.stdin.isatty():
        raise ValueError("Interactive confirmation needs a terminal. Supply --data-dir PATH --yes to start unattended.")
    while True:
        path = None
        try:
            path = normalize(value)
            if path.exists() and not path.is_dir():
                raise ValueError("That path is a file. Choose a directory.")
            database = path / "papers.sqlite3"
            if database.exists() and not database.is_file():
                raise ValueError("papers.sqlite3 exists but is not a file.")
            state = "existing library" if database.is_file() else "new library"
            volume = next(p for p in (path, *path.parents) if p.is_dir())
            free_gib = shutil.disk_usage(volume).free / 1024**3
            print(f"  {path} ({state}, {free_gib:.1f} GiB available)", flush=True)
        except (ValueError, OSError, RuntimeError) as exc:
            if unattended:
                raise
            print(f"  {value}: {exc}", flush=True)
            path = None
        if not unattended:
            prompt = ("Press Enter to use this directory, or type another path (q to quit): "
                      if path else "Type another directory (q to quit): ")
            entry = input(prompt).strip()
            if entry.lower() == "q":
                raise SystemExit(0)
            if entry:
                value = entry
                continue
            if path is None:
                continue
        try:
            path.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.TemporaryFile(dir=path):
                pass
            if database.exists() and not os.access(database, os.R_OK | os.W_OK):
                raise PermissionError(f"Cannot read and write {database}.")
        except OSError as exc:
            if unattended:
                raise
            print(f"Directory unavailable: {exc}", flush=True)
            continue
        remember(path)
        return path


def venv_python():
    return PROJECT / (".venv/Scripts/python.exe" if WINDOWS else ".venv/bin/python")


def main():
    parser = argparse.ArgumentParser(description="Confirm the Sinan data directory and launch the local website.")
    parser.add_argument("--data-dir", metavar="PATH", help="suggest this directory instead of the saved choice")
    parser.add_argument("--yes", action="store_true", help="accept the displayed directory without prompting")
    parser.add_argument("--no-browser", action="store_true", help="print the local URL without opening a browser")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.exit(1, "Sinan requires Python 3.10 or newer.\n")
    override = args.data_dir or os.environ.get("SINAN_DATA")
    unattended = args.yes or (not sys.stdin.isatty() and bool(override))
    path = choose(override, unattended)
    print(f"Library: {path / 'papers.sqlite3'}", flush=True)
    if FROZEN:
        os.environ["SINAN_DATA"] = str(path)
        import server
        server.run(open_browser=not args.no_browser)
        return
    python = venv_python()
    if not python.is_file():
        subprocess.run([sys.executable, "-m", "venv", str(PROJECT / ".venv")], check=True)
    requirements = PROJECT / "requirements.txt"
    stamp = PROJECT / ".venv/sinan-requirements.txt"
    if not stamp.is_file() or stamp.read_bytes() != requirements.read_bytes():
        subprocess.run([str(python), "-m", "pip", "install", "-r", str(requirements)], check=True)
        shutil.copyfile(requirements, stamp)
    cmd = [str(python), str(PROJECT / "server.py")]
    if not args.no_browser:
        cmd.append("--open-browser")
    env = {**os.environ, "SINAN_DATA": str(path)}
    if WINDOWS:
        # Windows has no exec: run the server as a child and pass on its exit code.
        try:
            sys.exit(subprocess.run(cmd, env=env).returncode)
        except KeyboardInterrupt:
            sys.exit(0)
    os.execve(python, cmd, env)


if __name__ == "__main__":
    os.umask(0o077)
    safe_output()
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nLaunch cancelled.")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Sinan: {error}")
