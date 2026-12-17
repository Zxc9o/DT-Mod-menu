"""Putting a found mod in the right folder."""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Literal

from .backup import move_to_backup
from .checks import version_tuple
from .manifest import LoaderManifest, ManifestError, OfficialManifest, parse_mod_toml
from .paths import Places
from .scan import ROOT_DIR, Found, read_zip_manifest

ADMIN_TEXT = ("Windows refused to write to {path}. Close Dirt Town (a file may be in use) and try again; "
              "if it still fails, run DT Mod Loader as administrator.")
GONE_TEXT = "The unpacked files of this mod are gone. Drop the mod in again."
NEVER_SHIP = {"workshop.toml"}  # the game's own publish record: never taken from a download


class InstallError(Exception):
    """Shown to the player as is."""


def compare_version(new, old) -> Literal["update", "same", "older"]:
    a, b = version_tuple(new), version_tuple(old)
    n = max(len(a), len(b))
    a, b = a + (0,) * (n - len(a)), b + (0,) * (n - len(b))
    return "update" if a > b else "same" if a == b else "older"


def folder_name(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return s[:48] or "loader_mod"


def loader_folder(f: Found) -> str:
    """The folder name a loader mod is installed under."""
    if f.root.name == ROOT_DIR:
        return folder_name(f.manifest.name if f.manifest else "")
    return f.root.name


def _run(staged: Path, work, path: Path):
    try:
        return work()
    except BaseException as e:
        if staged.exists():
            shutil.rmtree(staged, ignore_errors=True)  # our own partial copy, never a player file
        if isinstance(e, PermissionError):
            raise InstallError(ADMIN_TEXT.format(path=path)) from None
        if isinstance(e, OSError):
            raise InstallError(f"The mod couldn't be copied: {e}") from None
        raise


def _swap_in(staged: Path, target: Path, app: Path, label: str) -> Path:
    if target.exists():
        move_to_backup(target, app, label)
    staged.rename(target)
    return target


def _same_id_folders(mods: Path, mod_id: str, skip: set[Path]) -> list[Path]:
    out = []
    for d in mods.iterdir() if mods.is_dir() else []:
        if d in skip or d.name.startswith(".dtml_") or not (d / "mod.toml").is_file():
            continue
        try:
            m = parse_mod_toml(d / "mod.toml")
        except ManifestError:
            continue
        if isinstance(m, OfficialManifest) and m.id == mod_id:
            out.append(d)
    return out


def install_official(f: Found, p: Places) -> Path:
    m = f.manifest
    assert isinstance(m, OfficialManifest)
    if not (f.root / "mod.toml").is_file():
        raise InstallError(GONE_TEXT)
    mods = p.data / "mods"
    target = mods / m.id
    staged = mods / f".dtml_new_{m.id}"

    def work():
        if staged.exists():
            shutil.rmtree(staged)
        staged.mkdir(parents=True)
        seen: set[str] = set()
        for src in sorted(f.root.rglob("*")):
            if not src.is_file() or src.name.lower() in NEVER_SHIP:
                continue
            if src.name.lower() in seen:
                raise InstallError(f"Two files named {src.name} in different folders; the mod can't be made flat.")
            seen.add(src.name.lower())
            shutil.copy2(src, staged / src.name)
        old_ws = target / "workshop.toml"
        if old_ws.is_file():
            shutil.copy2(old_ws, staged / "workshop.toml")
        for other in _same_id_folders(mods, m.id, {target, staged}):
            move_to_backup(other, p.app, f"{m.id}_old_folder")
        return _swap_in(staged, target, p.app, m.id)

    return _run(staged, work, mods)


def install_loader(f: Found, p: Places) -> Path:
    m = f.manifest
    assert isinstance(m, LoaderManifest)
    if p.game is None:
        raise InstallError("Dirt Town's install folder wasn't found, so loader mods can't be installed.")
    if not (f.root / "mod.toml").is_file():
        raise InstallError(GONE_TEXT)
    mods = p.game / "mods"
    name = loader_folder(f)
    target = mods / name
    staged = mods / f".dtml_new_{name}"

    def work():
        mods.mkdir(parents=True, exist_ok=True)
        if staged.exists():
            shutil.rmtree(staged)
        shutil.copytree(f.root, staged)
        for z in sorted(mods.glob("*.zip")):
            zm = read_zip_manifest(z)
            if z.stem.lower() == name.lower() or (isinstance(zm, LoaderManifest) and zm.name == m.name):
                move_to_backup(z, p.app, f"{name}_zip")
        return _swap_in(staged, target, p.app, name)

    return _run(staged, work, mods)
