"""Where things are on the player's PC."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_BUILD = re.compile(r"^Dirt Town \S+ \(([0-9a-f]{6,40})\)")


@dataclass
class Places:
    data: Path          # %APPDATA%\Dirt Town\<steam id>
    game: Path | None   # ...\steamapps\common\Dirt Town (holds dirttown.exe)
    app: Path           # %APPDATA%\DT Mod Loader


def find_data_dirs(appdata: Path) -> list[Path]:
    out = []
    for top in ("Dirt Town", "Dirt Town Demo"):
        base = Path(appdata) / top
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if d.is_dir() and d.name.isdigit() and ((d / "mods").is_dir() or (d / "saves").is_dir()):
                out.append(d)
    return out


def find_game_dir(steam_root: Path) -> Path | None:
    steam_root = Path(steam_root)
    libs = [steam_root]
    vdf = steam_root / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        text = vdf.read_text(encoding="utf-8", errors="replace")
        libs += [Path(m.replace("\\\\", "\\")) for m in re.findall(r'"path"\s+"([^"]+)"', text)]
    for lib in libs:
        g = lib / "steamapps" / "common" / "Dirt Town"
        if (g / "dirttown.exe").is_file():
            return g
    return None


def game_build(log: Path) -> str | None:
    try:
        with open(log, encoding="utf-8", errors="replace") as fh:
            for _, line in zip(range(20), fh):
                m = _BUILD.match(line.strip())
                if m:
                    return m.group(1)
    except OSError:
        return None
    return None
