"""The inbox folder: a zip is picked up only once it has finished downloading."""
from __future__ import annotations

import zipfile
from pathlib import Path

STABLE_SECONDS = 2.0


def inbox_ready(path: Path, seen: dict[Path, tuple[int, float]], now: float) -> bool:
    try:
        size = Path(path).stat().st_size
    except OSError:
        seen.pop(path, None)
        return False
    prev = seen.get(path)
    if prev is None or prev[0] != size:
        seen[path] = (size, now)
        return False
    if now - prev[1] < STABLE_SECONDS:
        return False
    try:
        return zipfile.is_zipfile(path)
    except OSError:
        return False
