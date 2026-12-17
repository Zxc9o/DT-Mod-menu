"""Working out the data folder and game folder on first start, and remembering them."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from ..paths import Places, find_data_dirs, find_game_dir


def _load(app: Path) -> dict:
    try:
        return json.loads((app / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(app: Path, data: dict) -> None:
    app.mkdir(parents=True, exist_ok=True)
    (app / "settings.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def resolve_places(appdata: Path, app: Path, steam_root: Path | None,
                   pick: Callable[[list[Path]], Path | None]) -> Places | None:
    """pick() gets every candidate data folder (maybe none) and returns the chosen one or None."""
    s = _load(app)
    data = Path(s["data"]) if s.get("data") and Path(s["data"]).is_dir() else None
    if data is None:
        found = find_data_dirs(appdata)
        data = found[0] if len(found) == 1 else pick(found)
    if data is None:
        return None
    game = Path(s["game"]) if s.get("game") and (Path(s["game"]) / "dirttown.exe").is_file() else None
    if game is None and steam_root is not None:
        game = find_game_dir(steam_root)
    save(app, {**s, "data": str(data), "game": str(game) if game else ""})
    return Places(data=data, game=game, app=app)
