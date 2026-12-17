"""Unpacking a dropped zip or folder safely and finding the mods inside it."""
from __future__ import annotations

import os
import shutil
import tomllib
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from .manifest import LoaderManifest, ManifestError, OfficialManifest, parse_mod_toml


ROOT_DIR = "__root__"  # a zip is unpacked into <dest>/__root__, so files at its top level have a known parent


class UnsafeArchive(Exception):
    """The archive can't be unpacked safely; the message is shown to the player."""


@dataclass
class Found:
    kind: Literal["official", "loader", "bundle", "broken"]
    root: Path
    manifest: OfficialManifest | LoaderManifest | None = None
    error: str | None = None


def _safe_member(name: str) -> PurePosixPath:
    norm = name.replace("\\", "/")
    p = PurePosixPath(norm)
    if norm.startswith("/") or (len(norm) > 1 and norm[1] == ":") or ".." in p.parts:
        raise UnsafeArchive(f"The zip has an unsafe file path ({name}) and was not unpacked.")
    return p


def unpack(src: Path, dest: Path, max_bytes: int = 2_000_000_000) -> Path:
    src, dest = Path(src), Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        target = dest / src.name
        shutil.copytree(src, target, dirs_exist_ok=True)
        return dest
    if not zipfile.is_zipfile(src):
        raise UnsafeArchive(f"{src.name} is not a zip file (only .zip is supported).")
    try:
        _extract(src, dest / ROOT_DIR, max_bytes)
    except UnsafeArchive:
        raise
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, zlib.error, EOFError, ValueError) as e:
        raise UnsafeArchive(f"{src.name} is damaged or password-protected and can't be unpacked ({e}). "
                            "Download it again.") from None
    return dest


def _extract(src: Path, dest: Path, max_bytes: int) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as z:
        infos = z.infolist()
        if sum(i.file_size for i in infos) > max_bytes:
            raise UnsafeArchive(f"{src.name} unpacks to more than {max_bytes // 1_000_000} MB and was not unpacked.")
        safe = [(i, _safe_member(i.filename)) for i in infos]
        root = dest.resolve()
        for info, rel in safe:
            out = (root / Path(*rel.parts)).resolve() if rel.parts else root
            if out != root and root not in out.parents:
                raise UnsafeArchive(f"The zip has an unsafe file path ({info.filename}) and was not unpacked.")
            if info.is_dir() or info.filename.endswith(("/", "\\")):
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as fi, open(out, "wb") as fo:
                shutil.copyfileobj(fi, fo)


def read_zip_manifest(path: Path) -> LoaderManifest | OfficialManifest | None:
    """The first mod.toml inside a zip (used for loader mods kept as zips in the game's mods folder)."""
    try:
        with zipfile.ZipFile(path) as z:
            names = sorted((n for n in z.namelist() if n.replace("\\", "/").split("/")[-1].lower() == "mod.toml"),
                           key=lambda n: n.count("/"))
            if not names:
                return None
            data = tomllib.loads(z.read(names[0]).decode("utf-8-sig"))
    except Exception:
        return None
    if "format" in data and "id" in data:
        return OfficialManifest(id=str(data["id"]), name=str(data.get("name", "")), author=str(data.get("author", "")),
                                version=data.get("version", 0) if isinstance(data.get("version"), int) else 0)
    return LoaderManifest(name=str(data.get("name", Path(path).stem)), version=str(data.get("version", "")),
                          loader=str(data["loader"]) if data.get("loader") is not None else None,
                          author=str(data["author"]) if "author" in data else None)


def _lenient_loader(path: Path) -> LoaderManifest:
    try:
        data = tomllib.loads(path.read_bytes().decode("utf-8-sig"))
    except Exception:
        data = {}
    needs = data.get("needs", [])
    return LoaderManifest(name=str(data.get("name", path.parent.name)), version=str(data.get("version", "")),
                          loader=None, game=[str(g) for g in data.get("game", [])] if isinstance(data.get("game"), list) else [],
                          needs=[str(n) for n in needs] if isinstance(needs, list) else [],
                          author=str(data["author"]) if "author" in data else None)


def find_mods(root: Path) -> list[Found]:
    root = Path(root)
    found: list[Found] = []
    for dirpath, dirnames, filenames in os.walk(root):
        d = Path(dirpath)
        lower = {f.lower(): f for f in filenames}
        if "version.dll" in lower:
            found.append(Found("bundle", d, None, "This is a bundle that contains the third-party loader (version.dll)."))
        if "mod.toml" not in lower:
            continue
        mt = d / lower["mod.toml"]
        has_dll = any(f.lower().endswith(".dll") and f.lower() != "version.dll" for f in filenames)
        try:
            m = parse_mod_toml(mt)
            # An official mod with a .dll stays "official"; the checks refuse the dll.
            found.append(Found("official" if isinstance(m, OfficialManifest) else "loader", d, m))
        except ManifestError as e:
            if has_dll:
                found.append(Found("loader", d, _lenient_loader(mt)))
            else:
                found.append(Found("broken", d, None, str(e)))
        dirnames[:] = []  # a mod's own subfolders are part of it
    return found
