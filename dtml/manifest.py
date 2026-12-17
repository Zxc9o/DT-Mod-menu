"""Reading a mod's mod.toml: official format-2 mods and third-party loader mods."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_ENDS_DIGITS = re.compile(r"_\d+$")


class ManifestError(Exception):
    """A mod.toml that can't be used; the message is shown to the player as is."""


@dataclass
class OfficialManifest:
    id: str
    name: str
    author: str
    version: int
    items: list[tuple[str, str]] = field(default_factory=list)
    requires: list[str] = field(default_factory=list)


@dataclass
class LoaderManifest:
    name: str
    version: str
    loader: str | None
    game: list[str] = field(default_factory=list)
    needs: list[str] = field(default_factory=list)
    author: str | None = None


def valid_id(s: str) -> bool:
    return bool(_ID.match(s)) and not _ENDS_DIGITS.search(s)


def _str_list(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, list):
        return [str(x) for x in v]
    raise ManifestError("mod.toml can't be read: a list was expected")


def parse_mod_toml(path: Path) -> OfficialManifest | LoaderManifest:
    try:
        text = Path(path).read_bytes().decode("utf-8-sig")
        data = tomllib.loads(text)
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        raise ManifestError(f"mod.toml can't be read: {e}") from None
    except OSError as e:
        raise ManifestError(f"mod.toml can't be read: {e.strerror}") from None

    if "format" in data:
        fmt = data["format"]
        if fmt != 2:
            raise ManifestError(
                f"This mod is written for mod format {fmt}; Dirt Town only reads format 2."
                if isinstance(fmt, int) else "mod.toml can't be read: format must be the number 2")
        try:
            items = [(str(i["id"]), str(i["file"])) for i in data.get("item", [])]
            requires = [str(r["id"]) for r in data.get("requires", [])]
            m = OfficialManifest(id=data["id"], name=data["name"], author=data.get("author", ""),
                                 version=data["version"], items=items, requires=requires)
        except KeyError as e:
            raise ManifestError(f"mod.toml can't be read: the required key {e} is missing") from None
        except (TypeError, AttributeError):
            raise ManifestError("mod.toml can't be read: [[item]] or [[requires]] rows are malformed") from None
        if not isinstance(m.version, int) or isinstance(m.version, bool):
            raise ManifestError("mod.toml can't be read: version must be a whole number")
        if not isinstance(m.id, str) or not isinstance(m.name, str):
            raise ManifestError("mod.toml can't be read: id and name must be text")
        return m

    if "loader" in data:
        return LoaderManifest(name=str(data.get("name", Path(path).parent.name)),
                              version=str(data.get("version", "")),
                              loader=str(data["loader"]) if data.get("loader") is not None else None,
                              game=_str_list(data.get("game")), needs=_str_list(data.get("needs")),
                              author=str(data["author"]) if "author" in data else None)

    raise ManifestError("This mod.toml is not a Dirt Town mod (it has neither 'format = 2' nor 'loader').")
