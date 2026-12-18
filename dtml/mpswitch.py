"""The Multiplayer-safe switch: moves the third-party loader's files aside and back. Never deletes."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Literal

from .backup import backup_origin, move_to_backup
from .install import ADMIN_TEXT
from .paths import Places

LOADER_FILES = ("version.dll", "compat_ship.toml")


class SwitchError(Exception):
    """Shown to the player as is."""


def _off_dir(p: Places) -> Path:
    return p.app / "loader_off"


def loader_state(p: Places) -> Literal["on", "off", "absent"]:
    if p.game is not None and (p.game / "version.dll").is_file():
        return "on"
    if (_off_dir(p) / "version.dll").is_file():
        return "off"
    return "absent"


def is_game_running() -> bool:
    if sys.platform != "win32":
        return False
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq dirttown.exe", "/NH"], capture_output=True,
                             text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return "dirttown.exe" in out.lower()


def set_loader(on: bool, p: Places, game_running: Callable[[], bool]) -> None:
    if p.game is None:
        raise SwitchError("Dirt Town's install folder wasn't found.")
    if game_running():
        raise SwitchError("Close Dirt Town first.")
    src_dir, dst_dir = (_off_dir(p), p.game) if on else (p.game, _off_dir(p))
    todo = [n for n in LOADER_FILES if (src_dir / n).is_file()]
    for n in todo:
        if (dst_dir / n).exists():
            raise SwitchError(f"{dst_dir / n} already exists; nothing was moved.")
    done: list[str] = []
    try:
        dst_dir.mkdir(parents=True, exist_ok=True)
        for n in todo:
            shutil.move(str(src_dir / n), str(dst_dir / n))
            done.append(n)
    except OSError as e:
        for n in reversed(done):
            try:
                shutil.move(str(dst_dir / n), str(src_dir / n))
            except OSError:
                pass
        if isinstance(e, PermissionError):
            raise SwitchError(ADMIN_TEXT.format(path=p.game)) from None
        raise SwitchError(f"The loader files couldn't be moved: {e}") from None


def install_loader_files(bundle: Path, p: Places, game_running: Callable[[], bool]) -> list[Path]:
    """Copy the loader's own files from a downloaded bundle next to dirttown.exe.

    Each file the bundle ships replaces the one already there (switched on or off), which is moved
    to Backups first. If a copy fails,
    the new files are removed and the old loader is moved back."""
    if p.game is None:
        raise SwitchError("Dirt Town's install folder wasn't found.")
    if game_running():
        raise SwitchError("Close Dirt Town first.")
    bundle = Path(bundle)
    new = [n for n in LOADER_FILES if (bundle / n).is_file()]
    if "version.dll" not in new:
        raise SwitchError(f"{bundle.name} has no version.dll.")
    # Replace only what the download ships (keemm4's README: replace version.dll); other files stay.
    old = [d / n for d in (p.game, _off_dir(p)) for n in new if (d / n).is_file()]
    backed: list[Path] = []
    copied: list[Path] = []
    try:
        for f in old:
            backed.append(move_to_backup(f, p.app, "loader"))
        for n in new:
            shutil.copy2(str(bundle / n), str(p.game / n))
            copied.append(p.game / n)
    except OSError as e:
        for f in copied:
            try:
                f.unlink()
            except OSError:
                pass
        for b in reversed(backed):
            try:
                origin = backup_origin(b)
                if origin is not None and not origin.exists():
                    shutil.move(str(b), str(origin))
                    shutil.rmtree(b.parent, ignore_errors=True)
            except OSError:
                pass
        if isinstance(e, PermissionError):
            raise SwitchError(ADMIN_TEXT.format(path=p.game)) from None
        raise SwitchError(f"The loader couldn't be installed: {e}") from None
    return copied


_DLL_KEYS = ("FileVersion", "ProductVersion", "ProductName", "FileDescription", "CompanyName")


def dll_strings(path: Path) -> dict[str, str]:
    """Version-resource text (ProductName, FileVersion, ...) read straight from a DLL's bytes.

    Works on any OS. Each key is stored as zero-terminated UTF-16 text, followed by its value."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return {}
    out: dict[str, str] = {}
    for key in _DLL_KEYS:
        k = (key + "\0").encode("utf-16-le")
        i = data.find(k)
        if i < 0:
            continue
        j = i + len(k)
        while data[j:j + 2] == b"\0\0":
            j += 2
        end = j
        while end + 1 < len(data) and data[end:end + 2] != b"\0\0":
            end += 2
        try:
            val = data[j:end].decode("utf-16-le").strip()
        except UnicodeDecodeError:
            continue
        if val and val.isprintable():
            out[key] = val
    return out


def loader_product(p: Places) -> str | None:
    """The ProductName of the loader's version.dll (switched on or off): "" if it has none, None if no loader."""
    for d in (p.game, _off_dir(p)):
        if d is not None and (d / "version.dll").is_file():
            return dll_strings(d / "version.dll").get("ProductName", "")
    return None


def bundle_version(bundle: Path) -> str | None:
    """The FileVersion of the version.dll in a downloaded bundle, or None if it can't be read."""
    return _file_version(Path(bundle) / "version.dll")


def loader_version(p: Places) -> str | None:
    """The FileVersion of the installed version.dll (on or off), or None if it can't be read."""
    for d in (p.game, _off_dir(p)):
        if d is not None and (d / "version.dll").is_file():
            return _file_version(d / "version.dll")
    return None


def _file_version(path: Path) -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        ver = ctypes.WinDLL("version")
        size = ver.GetFileVersionInfoSizeW(str(path), None)
        if not size:
            return None
        buf = ctypes.create_string_buffer(size)
        if not ver.GetFileVersionInfoW(str(path), 0, size, buf):
            return None
        ptr, n = ctypes.c_void_p(), wintypes.UINT()
        if not ver.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(n)):
            return None
        ms = ctypes.cast(ptr, ctypes.POINTER(wintypes.DWORD * 13)).contents
        hi, lo = ms[2], ms[3]  # dwFileVersionMS, dwFileVersionLS
        return f"{hi >> 16}.{hi & 0xFFFF}.{lo >> 16}"
    except Exception:
        return None
