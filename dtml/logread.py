"""Reading which mods the game loaded or refused, from dirttown.log."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Literal

# mod: loaded 'cat_140m' 410 from C:\...\mods\CAT_140M
_LOADED = re.compile(r"^mod: loaded '([^']+)' (\S+) from (.+)$")
# mod: refused C:\...\mods\yellow_loader: yellow_loader.toml: [bracket] bar is missing
_REFUSED = re.compile(r"^mod: refused (.+?[\\/]mods[\\/]([^\\/:]+)): (.+)$")


@dataclass
class Status:
    state: Literal["loaded", "refused", "unseen"]
    detail: str


def _folder(path: str) -> str:
    return re.split(r"[\\/]", path.strip())[-1]


def read_status(log_text: str, folders: Iterable[str]) -> dict[str, Status]:
    """Status per mod folder name (the game names refused mods by folder, not id). Last line wins."""
    seen: dict[str, Status] = {}
    for line in log_text.splitlines():
        line = line.strip()
        m = _LOADED.match(line)
        if m:
            seen[_folder(m.group(3)).lower()] = Status("loaded", f"version {m.group(2)}")
            continue
        m = _REFUSED.match(line)
        if m:
            seen[m.group(2).lower()] = Status("refused", m.group(3))
    return {f: seen.get(f.lower(), Status("unseen", "")) for f in folders}
