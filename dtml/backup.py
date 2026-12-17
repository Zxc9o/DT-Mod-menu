"""Every replace, uninstall and restore goes through here: nothing is ever hard-deleted."""
from __future__ import annotations

import shutil
import time
from pathlib import Path

ORIGIN = "origin.txt"


def move_to_backup(src: Path, app: Path, label: str) -> Path:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    base = Path(app) / "backups"
    n = 0
    while True:
        folder = base / (f"{stamp}_{label}" + (f"_{n}" if n else ""))
        if not folder.exists():
            break
        n += 1
    folder.mkdir(parents=True)
    dest = folder / Path(src).name
    (folder / ORIGIN).write_text(str(Path(src)), encoding="utf-8")  # first, so a half-done move can be restored
    try:
        shutil.move(str(src), str(dest))
    except BaseException:
        if not dest.exists():  # nothing arrived: tidy our own empty backup folder
            shutil.rmtree(folder, ignore_errors=True)
        raise
    return dest


def backup_origin(item: Path) -> Path | None:
    f = Path(item).parent / ORIGIN
    return Path(f.read_text(encoding="utf-8")) if f.is_file() else None
