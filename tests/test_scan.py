import zipfile
from pathlib import Path

import pytest

from dtml.scan import Found, UnsafeArchive, find_mods, unpack


def raw_zip(out: Path, entries: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(out, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return out


def test_zip_slip_refused(tmp_path):
    z = raw_zip(tmp_path / "bad.zip", {"../evil.txt": b"x"})
    dest = tmp_path / "out"
    with pytest.raises(UnsafeArchive):
        unpack(z, dest)
    assert not (tmp_path / "evil.txt").exists()


def test_absolute_path_refused(tmp_path):
    z = raw_zip(tmp_path / "bad.zip", {"C:/Windows/evil.txt": b"x"})
    with pytest.raises(UnsafeArchive):
        unpack(z, tmp_path / "out")


def test_backslash_slip_refused(tmp_path):
    z = raw_zip(tmp_path / "bad.zip", {"..\\evil.txt": b"x"})
    with pytest.raises(UnsafeArchive):
        unpack(z, tmp_path / "out")
    assert not (tmp_path / "evil.txt").exists()


def test_size_cap(tmp_path):
    z = raw_zip(tmp_path / "big.zip", {"a.txt": b"x" * 100})
    with pytest.raises(UnsafeArchive):
        unpack(z, tmp_path / "out", max_bytes=10)


def test_not_a_zip_refused(tmp_path):
    f = tmp_path / "x.zip"
    f.write_bytes(b"not a zip")
    with pytest.raises(UnsafeArchive):
        unpack(f, tmp_path / "out")


def test_folder_copied(tmp_path, h):
    src = h.make_official(tmp_path / "src" / "m")
    root = unpack(tmp_path / "src", tmp_path / "out")
    assert (root / "src" / "m" / "mod.toml").exists()


def test_nested_official_found(tmp_path, h):
    h.make_official(tmp_path / "t" / "outer" / "inner")
    root = unpack(h.zip_dir(tmp_path / "t", tmp_path / "a.zip"), tmp_path / "out")
    found = find_mods(root)
    assert [f.kind for f in found] == ["official"]
    assert found[0].root.name == "inner"


def test_cedar_shape(tmp_path, h):
    d = h.make_loader(tmp_path / "t" / "mods" / "cedar_creek", needs=["props.toml"], with_site="cedar_creek")
    h.write(d / "override" / "props.toml", "")
    root = unpack(h.zip_dir(tmp_path / "t", tmp_path / "c.zip"), tmp_path / "out")
    found = find_mods(root)
    assert [f.kind for f in found] == ["loader"]
    assert found[0].root.name == "cedar_creek" and found[0].root.parent.name == "mods"


def test_cat_pack_shape(tmp_path, h):
    t = tmp_path / "t"
    h.write(t / "version.dll", "MZ")
    h.make_loader(t / "mods" / "x")
    found = find_mods(unpack(h.zip_dir(t, tmp_path / "p.zip"), tmp_path / "out"))
    assert {f.kind for f in found} == {"bundle", "loader"}


def test_dll_without_loader_key_is_loader(tmp_path, h):
    d = tmp_path / "t" / "quartz"
    h.write(d / "mod.toml", 'name = "Q"\nversion = "1.2.1"\nneeds = ["q.dll"]\n')
    h.write(d / "q.dll", "MZ")
    found = find_mods(tmp_path / "t")
    assert [f.kind for f in found] == ["loader"]
    assert found[0].manifest.name == "Q"


def test_mixed_zip_split(tmp_path, h):
    t = tmp_path / "t"
    h.make_official(t / "a")
    h.make_loader(t / "b")
    found = find_mods(t)
    assert sorted(f.kind for f in found) == ["loader", "official"]


def test_broken_manifest(tmp_path, h):
    h.write(tmp_path / "t" / "m" / "mod.toml", "id = = 1")
    found = find_mods(tmp_path / "t")
    assert found[0].kind == "broken" and "can't be read" in found[0].error


def test_empty_zip(tmp_path):
    z = raw_zip(tmp_path / "e.zip", {})
    assert find_mods(unpack(z, tmp_path / "out")) == []
