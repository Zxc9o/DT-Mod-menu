import shutil

import pytest

from dtml import mpswitch
from dtml.library import list_backups, restore
from dtml.mpswitch import SwitchError, install_loader_files, loader_state, set_loader
from dtml.paths import Places

NOT_RUNNING = lambda: False


@pytest.fixture
def p(tmp_path):
    pl = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    pl.game.mkdir(parents=True)
    (pl.game / "dirttown.exe").write_text("")
    return pl


@pytest.fixture
def bundle(tmp_path):
    b = tmp_path / "bundle"
    b.mkdir()
    (b / "version.dll").write_text("new dll")
    (b / "compat_ship.toml").write_text("new toml")
    (b / "README.txt").write_text("readme")
    return b


def _old_loader_in(d):
    d.mkdir(parents=True, exist_ok=True)
    (d / "version.dll").write_text("old dll")
    (d / "compat_ship.toml").write_text("old toml")


def test_installs_into_empty_game_folder(p, bundle):
    install_loader_files(bundle, p, NOT_RUNNING)
    assert (p.game / "version.dll").read_text() == "new dll"
    assert (p.game / "compat_ship.toml").read_text() == "new toml"
    assert not (p.game / "README.txt").exists()
    assert loader_state(p) == "on"


def test_old_loader_is_backed_up_and_restorable(p, bundle):
    _old_loader_in(p.game)
    install_loader_files(bundle, p, NOT_RUNNING)
    assert (p.game / "version.dll").read_text() == "new dll"
    backed = {b.name: b for b in list_backups(p)}
    assert backed["version.dll"].read_text() == "old dll"
    assert backed["compat_ship.toml"].read_text() == "old toml"
    for name in ("version.dll", "compat_ship.toml"):
        (p.game / name).unlink()
        restore(backed[name], p)
    assert (p.game / "version.dll").read_text() == "old dll"


def test_switched_off_loader_is_backed_up_too(p, bundle):
    _old_loader_in(p.game)
    set_loader(False, p, NOT_RUNNING)
    assert loader_state(p) == "off"
    install_loader_files(bundle, p, NOT_RUNNING)
    assert loader_state(p) == "on"
    assert not (p.app / "loader_off" / "version.dll").exists()
    assert "old dll" in [b.read_text() for b in list_backups(p) if b.name == "version.dll"]


def test_only_files_in_the_download_are_replaced(p, bundle):
    # keemm4's 4.0.1 zip ships version.dll only; its README says to replace just that file.
    _old_loader_in(p.game)
    (bundle / "compat_ship.toml").unlink()
    install_loader_files(bundle, p, NOT_RUNNING)
    assert (p.game / "version.dll").read_text() == "new dll"
    assert (p.game / "compat_ship.toml").read_text() == "old toml"
    assert [b.name for b in list_backups(p)] == ["version.dll"]


def test_refused_while_game_runs(p, bundle):
    _old_loader_in(p.game)
    with pytest.raises(SwitchError, match="Close Dirt Town first"):
        install_loader_files(bundle, p, lambda: True)
    assert (p.game / "version.dll").read_text() == "old dll"
    assert list_backups(p) == []


def test_refused_without_game_folder(tmp_path, bundle):
    pl = Places(data=tmp_path / "d", game=None, app=tmp_path / "a")
    with pytest.raises(SwitchError, match="install folder"):
        install_loader_files(bundle, pl, NOT_RUNNING)


def test_failed_copy_puts_old_loader_back(p, bundle, monkeypatch):
    _old_loader_in(p.game)
    real = shutil.copy2
    calls = []

    def flaky(src, dst, *a, **k):
        calls.append(src)
        if len(calls) == 2:
            raise OSError("disk full")
        return real(src, dst, *a, **k)

    monkeypatch.setattr(mpswitch.shutil, "copy2", flaky)
    with pytest.raises(SwitchError, match="disk full"):
        install_loader_files(bundle, p, NOT_RUNNING)
    assert (p.game / "version.dll").read_text() == "old dll"
    assert (p.game / "compat_ship.toml").read_text() == "old toml"
    assert list_backups(p) == []
