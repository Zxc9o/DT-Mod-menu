"""What's installed, and turning it on/off, uninstalling and restoring."""
from __future__ import annotations

import shutil
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from .backup import ORIGIN, backup_origin, move_to_backup
from .install import ADMIN_TEXT, InstallError
from .manifest import LoaderManifest, ManifestError, OfficialManifest, parse_mod_toml
from .paths import Places
from .scan import read_zip_manifest

PICTURE_EXTS = (".jpg", ".jpeg", ".png")


@dataclass
class Installed:
    kind: Literal["official", "loader"]
    key: str
    name: str
    version: str
    author: str | None
    folder: Path
    enabled: bool
    picture: Path | None


def _live(p: Places, kind: str) -> Path | None:
    if kind == "official":
        return p.data / "mods"
    return p.game / "mods" if p.game else None


def _off(p: Places, kind: str) -> Path:
    return p.app / "disabled" / kind


def _read(folder: Path, kind: str, enabled: bool) -> Installed | None:
    if folder.name.startswith(".dtml_"):
        return None
    if folder.is_file():
        if kind == "loader" and folder.suffix.lower() == ".zip":
            zm = read_zip_manifest(folder)
            if isinstance(zm, LoaderManifest):
                return Installed("loader", folder.name, zm.name, zm.version, zm.author, folder, enabled, None)
            return Installed("loader", folder.name, folder.stem, "", None, folder, enabled, None)
        return None
    mt = folder / "mod.toml"
    if not mt.is_file():
        return None
    try:
        m = parse_mod_toml(mt)
    except ManifestError:
        m = None
    if kind == "official":
        if not isinstance(m, OfficialManifest):
            return None
        pic = next((folder / f"{i}.jpg" for i, _ in m.items if (folder / f"{i}.jpg").is_file()), None)
        return Installed("official", m.id, m.name, str(m.version), m.author, folder, enabled, pic)
    if isinstance(m, OfficialManifest):
        return None
    name = m.name if isinstance(m, LoaderManifest) else folder.name
    version = m.version if isinstance(m, LoaderManifest) else ""
    author = m.author if isinstance(m, LoaderManifest) else None
    pic = next((f for f in sorted(folder.iterdir()) if f.suffix.lower() in PICTURE_EXTS), None)
    return Installed("loader", folder.name, name, version, author, folder, enabled, pic)


def list_installed(p: Places) -> list[Installed]:
    out: list[Installed] = []
    for kind in ("official", "loader"):
        for base, enabled in ((_live(p, kind), True), (_off(p, kind), False)):
            if base is None or not base.is_dir():
                continue
            for entry in sorted(base.iterdir(), key=lambda e: e.name.lower()):
                m = _read(entry, kind, enabled)
                if m:
                    out.append(m)
    return out


def _move(src: Path, dest: Path) -> None:
    if dest.exists():
        raise InstallError(f"{dest} already exists, so {src.name} can't be moved there.")
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
    except PermissionError:
        raise InstallError(ADMIN_TEXT.format(path=dest.parent)) from None


def set_enabled(m: Installed, on: bool, p: Places) -> Installed:
    if m.enabled == on:
        return m
    base = _live(p, m.kind) if on else _off(p, m.kind)
    if base is None:
        raise InstallError("Dirt Town's install folder wasn't found.")
    dest = base / m.folder.name
    _move(m.folder, dest)
    pic = dest / m.picture.relative_to(m.folder) if m.picture else None
    return replace(m, folder=dest, enabled=on, picture=pic)


def uninstall(m: Installed, p: Places) -> Path:
    try:
        return move_to_backup(m.folder, p.app, f"uninstall_{m.key}")
    except PermissionError:
        raise InstallError(ADMIN_TEXT.format(path=m.folder.parent)) from None


def list_backups(p: Places) -> list[Path]:
    base = p.app / "backups"
    if not base.is_dir():
        return []
    return [e for d in sorted(base.iterdir(), reverse=True) if d.is_dir()
            for e in sorted(d.iterdir()) if e.name != ORIGIN]


def restore(backup: Path, p: Places) -> Path:
    origin = backup_origin(backup)
    if origin is None:
        raise InstallError(f"DT Mod Loader doesn't know where {backup.name} came from.")
    _move(backup, origin)
    folder = backup.parent
    (folder / ORIGIN).unlink(missing_ok=True)
    if not any(folder.iterdir()):
        folder.rmdir()
    return origin
