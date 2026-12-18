"""Checks run on a found mod before it is installed. Texts are shown to the player as is."""
from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .manifest import LoaderManifest, OfficialManifest, valid_id
from .scan import Found

MISSING_LOADER = "This mod needs the third-party Dirt Town Mod Loader, which isn't installed."
MAX_MODS = 256
MAX_BYTES = 256 * 1024 * 1024
READ_EXTS = (".luau", ".mesh", ".coarse", ".toml", ".wav")

# The game's own machine and attachment words (README, "Ids and names" and the bracket/coupler
# sections; machine file names from the game log). An item id may not be one of these.
GAME_WORDS = frozenset({
    "dozer", "bucket", "none", "large_bucket", "loader_planing_bucket", "loader_rock_bucket", "plow",
    "flipper", "forks", "jib", "excavator_bucket", "planing_bucket", "rock_bucket", "trailer", "hitched",
    "bale_trailer", "forward_station", "wheeled_crusher", "screener", "truck",
    "excavator", "hauler", "large_loader", "breaker", "rock_claw", "planing", "rock",
})


@dataclass
class Issue:
    level: Literal["error", "warn"]
    text: str


def version_tuple(v) -> tuple[int, ...]:
    if isinstance(v, int):
        return (v,)
    return tuple(int(x) for x in re.findall(r"\d+", str(v))) or (0,)


def _strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


def read_files(root: Path, m: OfficialManifest) -> tuple[set[str], set[str]]:
    """(present, missing) file names the game reads, as lower-case names beside mod.toml."""
    names = {p.name.lower(): p for p in root.rglob("*") if p.is_file()}
    present, missing, todo = {"mod.toml"}, set(), [f for _, f in m.items]
    seen: set[str] = set()
    while todo:
        name = todo.pop()
        key = Path(name).name.lower()
        if key in seen:
            continue
        seen.add(key)
        if key not in names:
            missing.add(Path(name).name)
            continue
        present.add(key)
        if key.endswith(".toml") and not key.endswith(".walk.toml"):
            try:
                data = tomllib.loads(names[key].read_bytes().decode("utf-8-sig"))
            except Exception:
                continue
            todo += [s for s in _strings(data) if s.lower().endswith(READ_EXTS) and "/" not in s and "\\" not in s]
    return present, missing


def check_official(f: Found, installed_ids: dict[str, str], installed_item_ids: dict[str, str],
                   mod_count: int) -> list[Issue]:
    """installed_ids: mod id -> the folder it is installed in; installed_item_ids: item id -> its mod's id."""
    m = f.manifest
    assert isinstance(m, OfficialManifest)
    out: list[Issue] = []
    err = lambda t: out.append(Issue("error", t))
    warn = lambda t: out.append(Issue("warn", t))

    if not valid_id(m.id):
        err(f"The mod id '{m.id}' isn't allowed (1–32 of a–z, 0–9 and _, starting with a letter, not ending in _ and digits).")
    for item_id, _ in m.items:
        if not valid_id(item_id):
            err(f"The item id '{item_id}' isn't allowed.")
    files = [p for p in f.root.rglob("*") if p.is_file()]
    bad = [p.name for p in files if p.suffix.lower() in (".dll", ".exe")]
    if bad:
        err(f"Contains program files ({', '.join(sorted(bad))}). A .dll or .exe never goes in the game's mods folder.")
    by_name: dict[str, int] = {}
    for p in files:
        by_name[p.name.lower()] = by_name.get(p.name.lower(), 0) + 1
    for name, n in sorted(by_name.items()):
        if n > 1:
            err(f"Two files named {name} in different folders; the mod can't be made flat.")
    present, missing = read_files(f.root, m)
    for name in sorted(missing):
        err(f"A file the mod needs is missing: {name}")

    if m.id in installed_ids and installed_ids[m.id] != m.id:
        warn(f"The mod id '{m.id}' is already installed in the folder '{installed_ids[m.id]}'. "
             "Installing replaces that folder (a backup is kept).")
    for item_id, _ in m.items:
        if item_id in GAME_WORDS:
            warn(f"The item id '{item_id}' is one of the game's own words; the game will likely refuse it.")
        owner = installed_item_ids.get(item_id)
        if owner and owner != m.id:
            warn(f"The item id '{item_id}' is already used by the installed mod {owner}; the game will refuse one of them.")
    for r in m.requires:
        if r not in installed_ids:
            warn(f"This mod requires the mod '{r}', which isn't installed.")
    lower = {p.name.lower(): p for p in files}
    total = sum(lower[n].stat().st_size for n in present if n in lower)
    if total > MAX_BYTES:
        warn(f"The files the game reads are {total // (1024 * 1024)} MB; the game refuses mods over 256 MB.")
    if mod_count >= MAX_MODS and m.id not in installed_ids:
        warn("256 mods are already installed; the game loads at most 256.")
    return out


KEEMM4_LOADER = "Dirt Town Mod Loader"


def check_loader(f: Found, game_build: str | None, loader_present: bool, loader_version: str | None,
                 installed_names: set[str], loader_product: str | None = None) -> list[Issue]:
    m = f.manifest
    assert isinstance(m, LoaderManifest)
    if not loader_present:
        return [Issue("error", MISSING_LOADER)]
    out: list[Issue] = []
    if m.game and game_build and game_build not in m.game:
        out.append(Issue("warn", f"This mod was made for another game version (yours is {game_build}). It may crash or not load."))
    other = loader_product is not None and loader_product.strip().lower() != KEEMM4_LOADER.lower()
    if other:
        need = f" {m.loader}" if m.loader else ""
        who = loader_product.strip() or "an unknown loader"
        out.append(Issue("warn", f"Your loader is {who}, not keemm4's {KEEMM4_LOADER}. This mod needs "
                                 f"{KEEMM4_LOADER}{need}; with another loader it installs but won't load in game."))
    elif m.loader and loader_version and version_tuple(m.loader) > version_tuple(loader_version):
        out.append(Issue("warn", f"This mod needs loader {m.loader} or newer; yours is {loader_version}."))
    names = {p.name.lower() for p in f.root.rglob("*") if p.is_file()}
    for n in m.needs:
        if Path(n).name.lower() not in names:
            out.append(Issue("warn", f"A file the mod needs is missing: {n}"))
    if m.name in installed_names:
        out.append(Issue("warn", f"A loader mod named '{m.name}' is already installed; it will be replaced."))
    return out
