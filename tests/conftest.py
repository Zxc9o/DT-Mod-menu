import zipfile
from pathlib import Path

import pytest


def write(p: Path, text: str = "") -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def make_official(dir: Path, id: str = "test_mod", items=(("test_mod", "test_mod.toml"),),
                  extra_files=(), version: int = 1, requires=()) -> Path:
    dir.mkdir(parents=True, exist_ok=True)
    lines = ['format = 2', f'id = "{id}"', f'name = "{id} name"', 'author = "tester"', f'version = {version}']
    for r in requires:
        lines += ['[[requires]]', f'id = "{r}"']
    for item_id, file in items:
        lines += ['[[item]]', f'id = "{item_id}"', f'file = "{file}"']
        write(dir / file, f'name = "{item_id}"\n[model]\nfile = "{item_id}.mesh"\n')
        write(dir / f"{item_id}.mesh", "mesh")
    write(dir / "mod.toml", "\n".join(lines) + "\n")
    for f in extra_files:
        write(dir / f, "x")
    return dir


def make_loader(dir: Path, name: str = "Test Map", loader: str = "4.0.1", game=(), needs=(),
                with_dll: bool = False, with_site: str | None = None, version: str = "1.0.0") -> Path:
    dir.mkdir(parents=True, exist_ok=True)
    lines = [f'name = "{name}"', f'version = "{version}"', f'loader = "{loader}"']
    if game:
        lines.append("game = [" + ", ".join(f'"{g}"' for g in game) + "]")
    if needs:
        lines.append("needs = [" + ", ".join(f'"{n}"' for n in needs) + "]")
    write(dir / "mod.toml", "\n".join(lines) + "\n")
    for n in needs:
        write(dir / n, "x")
    if with_dll:
        write(dir / f"{dir.name}.dll", "MZ")
    if with_site:
        write(dir / "sites" / with_site / f"{with_site}.toml", f'name = "{with_site}"\nrecipe = []\n[site]\n')
    return dir


def zip_dir(src: Path, out: Path, prefix: str = "") -> Path:
    with zipfile.ZipFile(out, "w") as z:
        for f in src.rglob("*"):
            if f.is_file():
                z.write(f, prefix + f.relative_to(src).as_posix())
    return out


@pytest.fixture
def h():
    class H:
        pass
    H.write = staticmethod(write)
    H.make_official = staticmethod(make_official)
    H.make_loader = staticmethod(make_loader)
    H.zip_dir = staticmethod(zip_dir)
    return H
