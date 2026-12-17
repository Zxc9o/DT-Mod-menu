import pytest

from dtml.install import InstallError, compare_version, install_loader, install_official
from dtml.paths import Places
from dtml.scan import find_mods


@pytest.fixture
def places(tmp_path):
    p = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    for d in (p.data / "mods", p.data / "sites", p.game / "mods", p.app):
        d.mkdir(parents=True)
    (p.data / "sites" / "keep.txt").write_text("x")
    return p


def test_install_official_flat(tmp_path, h, places):
    h.make_official(tmp_path / "t" / "Outer" / "m", extra_files=("sounds/a.wav",))
    f = find_mods(tmp_path / "t")[0]
    target = install_official(f, places)
    assert target == places.data / "mods" / "test_mod"
    assert (target / "a.wav").exists() and (target / "mod.toml").exists()
    assert not any(p.is_dir() for p in target.iterdir())


def test_reinstall_backs_up_and_keeps_workshop_toml(tmp_path, h, places):
    old = h.make_official(places.data / "mods" / "test_mod")
    (old / "workshop.toml").write_text("item = 1")
    (old / "old_only.txt").write_text("x")
    h.make_official(tmp_path / "t" / "m", version=2)
    target = install_official(find_mods(tmp_path / "t")[0], places)
    assert (target / "workshop.toml").read_text() == "item = 1"
    assert not (target / "old_only.txt").exists()
    backups = list((places.app / "backups").rglob("old_only.txt"))
    assert len(backups) == 1


def test_install_loader_keeps_tree(tmp_path, h, places):
    h.make_loader(tmp_path / "t" / "mods" / "cedar_creek", with_site="cedar_creek")
    target = install_loader(find_mods(tmp_path / "t")[0], places)
    assert target == places.game / "mods" / "cedar_creek"
    assert (target / "sites" / "cedar_creek" / "cedar_creek.toml").exists()


def test_loader_zip_and_folder_duplicate(tmp_path, h, places):
    (places.game / "mods" / "cedar_creek.zip").write_bytes(b"zip")
    h.make_loader(tmp_path / "t" / "cedar_creek")
    install_loader(find_mods(tmp_path / "t")[0], places)
    assert not (places.game / "mods" / "cedar_creek.zip").exists()
    assert list((places.app / "backups").rglob("cedar_creek.zip"))


def test_loader_without_game_dir(tmp_path, h, places):
    places.game = None
    h.make_loader(tmp_path / "t" / "x")
    with pytest.raises(InstallError):
        install_loader(find_mods(tmp_path / "t")[0], places)


def test_never_writes_sites(tmp_path, h, places):
    h.make_official(tmp_path / "t" / "a")
    h.make_loader(tmp_path / "u" / "b", with_site="b")
    install_official(find_mods(tmp_path / "t")[0], places)
    install_loader(find_mods(tmp_path / "u")[0], places)
    assert [p.name for p in (places.data / "sites").iterdir()] == ["keep.txt"]


def test_two_backups_same_second(tmp_path, h, places):
    from dtml.backup import move_to_backup
    a = places.app / "x"; a.mkdir(); b = places.app / "y"; b.mkdir()
    pa = move_to_backup(a, places.app, "same")
    (places.app / "x").mkdir()
    pb = move_to_backup(places.app / "x", places.app, "same")
    assert pa != pb and pa.exists() and pb.exists()


def test_compare_version():
    assert compare_version(5, 3) == "update"
    assert compare_version(3, 3) == "same"
    assert compare_version("1.2.1", "1.10.0") == "older"
    assert compare_version("2.1.1", "2.1") == "update"
