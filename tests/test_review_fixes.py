"""Tests for the final-review findings (I1–I7, M2)."""
import os
import zipfile

import pytest

from dtml import backup as backup_mod
from dtml.checks import check_official
from dtml.install import InstallError, install_loader, install_official
from dtml.library import list_installed
from dtml.paths import Places
from dtml.scan import UnsafeArchive, find_mods, unpack


@pytest.fixture
def places(tmp_path):
    p = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    for d in (p.data / "mods", p.game / "mods", p.app):
        d.mkdir(parents=True)
    return p


# I1
def test_corrupt_zip_is_unsafe_archive(tmp_path):
    z = tmp_path / "c.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("mod.toml", "x" * 2000)
    data = bytearray(z.read_bytes())
    data[45] ^= 0xFF
    z.write_bytes(bytes(data))
    with pytest.raises(UnsafeArchive) as e:
        unpack(z, tmp_path / "out")
    assert "damaged" in str(e.value)


# I2
def test_root_level_loader_zip_gets_named_folder(tmp_path, h, places):
    h.make_loader(tmp_path / "t", name="Quartz Ridge - Map Pack")
    z = h.zip_dir(tmp_path / "t", tmp_path / "q.zip")
    f = find_mods(unpack(z, tmp_path / "out"))[0]
    target = install_loader(f, places)
    assert target == places.game / "mods" / "quartz_ridge_map_pack"


# I3
def test_same_id_in_other_folder_warns_and_is_replaced(tmp_path, h, places):
    h.make_official(places.data / "mods" / "My CAT", id="cat_x", items=(("cat_x", "cat_x.toml"),))
    h.make_official(tmp_path / "t" / "m", id="cat_x", items=(("cat_x", "cat_x.toml"),), version=2)
    f = find_mods(tmp_path / "t")[0]
    issues = check_official(f, {"cat_x": "My CAT"}, {}, 1)
    assert [i.level for i in issues] == ["warn"] and "My CAT" in issues[0].text
    install_official(f, places)
    assert sorted(p.name for p in (places.data / "mods").iterdir()) == ["cat_x"]
    assert list((places.app / "backups").rglob("My CAT"))


# I4
def test_failed_install_leaves_no_staged_folder(tmp_path, h, places):
    h.make_official(tmp_path / "t" / "m", extra_files=("a/x.wav", "b/x.wav"))
    with pytest.raises(InstallError):
        install_official(find_mods(tmp_path / "t")[0], places)
    assert [p.name for p in (places.data / "mods").iterdir()] == []


# I5
def test_origin_written_before_move(tmp_path, monkeypatch, places):
    src = places.app / "thing"
    src.mkdir()
    seen = {}
    real = backup_mod.shutil.move

    def check(a, b):
        seen["origin"] = (os.path.dirname(b) and (backup_mod.Path(b).parent / backup_mod.ORIGIN).is_file())
        return real(a, b)

    monkeypatch.setattr(backup_mod.shutil, "move", check)
    backup_mod.move_to_backup(src, places.app, "x")
    assert seen["origin"]


# I6
def test_shipped_workshop_toml_not_installed(tmp_path, h, places):
    h.make_official(tmp_path / "t" / "m", extra_files=("workshop.toml",))
    target = install_official(find_mods(tmp_path / "t")[0], places)
    assert not (target / "workshop.toml").exists()


# I7
def test_named_zip_of_same_mod_is_backed_up(tmp_path, h, places):
    h.make_loader(tmp_path / "z" / "mods" / "csm", name="Construction Site Map", version="1.8.2")
    zp = h.zip_dir(tmp_path / "z", places.game / "mods" / "Construction_Site_Map_1.8.2_403.zip")
    listed = {m.key: m for m in list_installed(places)}
    assert listed[zp.name].name == "Construction Site Map" and listed[zp.name].version == "1.8.2"
    h.make_loader(tmp_path / "t" / "csm", name="Construction Site Map", version="1.8.3")
    install_loader(find_mods(tmp_path / "t")[0], places)
    assert not zp.exists()
    assert list((places.app / "backups").rglob(zp.name))


# M2 (re-graded to Important)
def test_install_refuses_when_source_vanished(tmp_path, h, places):
    h.make_official(places.data / "mods" / "test_mod")
    h.make_official(tmp_path / "t" / "m")
    f = find_mods(tmp_path / "t")[0]
    import shutil
    shutil.rmtree(f.root)
    with pytest.raises(InstallError):
        install_official(f, places)
    assert (places.data / "mods" / "test_mod" / "mod.toml").exists()


def test_bad_deflate_data_is_unsafe_archive(tmp_path):
    z = tmp_path / "c.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("mod.toml", "x" * 2000)
    data = bytearray(z.read_bytes())
    data[40] ^= 0xFF
    z.write_bytes(bytes(data))
    with pytest.raises(UnsafeArchive):
        unpack(z, tmp_path / "out")
