import pytest

from dtml.install import InstallError, install_loader, install_official
from dtml.library import list_backups, list_installed, restore, set_enabled, uninstall
from dtml.paths import Places
from dtml.scan import find_mods


@pytest.fixture
def places(tmp_path):
    p = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    for d in (p.data / "mods", p.game / "mods", p.app):
        d.mkdir(parents=True)
    return p


@pytest.fixture
def both(tmp_path, h, places):
    h.make_official(tmp_path / "t" / "a")
    h.make_loader(tmp_path / "u" / "cedar_creek", with_site="cedar_creek")
    install_official(find_mods(tmp_path / "t")[0], places)
    install_loader(find_mods(tmp_path / "u")[0], places)
    (places.data / "mods" / "not_a_mod").mkdir()
    (places.game / "mods" / "other.zip").write_bytes(b"z")
    return places


def by_key(p):
    return {m.key: m for m in list_installed(p)}


def test_lists_both_kinds(both):
    ms = by_key(both)
    assert ms["test_mod"].kind == "official" and ms["test_mod"].version == "1"
    assert ms["cedar_creek"].kind == "loader" and ms["cedar_creek"].name == "Test Map"
    assert ms["other.zip"].kind == "loader"
    assert "not_a_mod" not in ms
    assert all(m.enabled for m in ms.values())


def test_disable_moves_out_of_game_folders(both):
    m = set_enabled(by_key(both)["test_mod"], False, both)
    assert not m.enabled and not (both.data / "mods" / "test_mod").exists()
    assert m.folder.parent == both.app / "disabled" / "official"
    assert by_key(both)["test_mod"].enabled is False


def test_enable_moves_back(both):
    m = set_enabled(by_key(both)["cedar_creek"], False, both)
    m = set_enabled(m, True, both)
    assert m.enabled and (both.game / "mods" / "cedar_creek" / "mod.toml").exists()


def test_uninstall_goes_to_backups(both):
    b = uninstall(by_key(both)["test_mod"], both)
    assert b.exists() and "test_mod" not in by_key(both)
    assert b in list_backups(both)


def test_restore_roundtrip(both):
    b = uninstall(by_key(both)["cedar_creek"], both)
    restore(b, both)
    assert (both.game / "mods" / "cedar_creek" / "mod.toml").exists()
    assert b not in list_backups(both)


def test_restore_refuses_over_existing(tmp_path, h, both):
    b = uninstall(by_key(both)["test_mod"], both)
    h.make_official(both.data / "mods" / "test_mod")
    with pytest.raises(InstallError):
        restore(b, both)


def test_picture_first_item_jpg(both):
    (both.data / "mods" / "test_mod" / "test_mod.jpg").write_bytes(b"jpg")
    assert by_key(both)["test_mod"].picture.name == "test_mod.jpg"


def test_staged_folders_hidden(both):
    (both.data / "mods" / ".dtml_new_x").mkdir()
    assert ".dtml_new_x" not in by_key(both)
