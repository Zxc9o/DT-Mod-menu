"""The Multiplayer-safe switch: moves the third-party loader's files aside and back. Never deletes."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Literal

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
