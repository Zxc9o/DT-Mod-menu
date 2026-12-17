import shutil

import pytest

from dtml import mpswitch
from dtml.mpswitch import SwitchError, loader_state, loader_version, set_loader
from dtml.paths import Places

NOT_RUNNING = lambda: False


@pytest.fixture
def p(tmp_path):
    pl = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    pl.game.mkdir(parents=True)
    (pl.game / "dirttown.exe").write_text("")
    (pl.game / "version.dll").write_text("dll")
    (pl.game / "compat_ship.toml").write_text("toml")
    return pl


def test_on_by_default(p):
    assert loader_state(p) == "on"


def test_off_moves_both_files(p):
    set_loader(False, p, NOT_RUNNING)
    assert loader_state(p) == "off"
    assert not (p.game / "version.dll").exists() and not (p.game / "compat_ship.toml").exists()
    assert (p.app / "loader_off" / "version.dll").read_text() == "dll"


def test_on_moves_back(p):
    set_loader(False, p, NOT_RUNNING)
    set_loader(True, p, NOT_RUNNING)
    assert loader_state(p) == "on" and (p.game / "compat_ship.toml").read_text() == "toml"


def test_absent_when_no_dll(p):
    (p.game / "version.dll").unlink()
    assert loader_state(p) == "absent"
    p.game = None
    assert loader_state(p) == "absent"


def test_refuses_while_running(p):
    with pytest.raises(SwitchError) as e:
        set_loader(False, p, lambda: True)
    assert "Close Dirt Town first." in str(e.value)
    assert (p.game / "version.dll").exists()


def test_rollback_on_second_failure(p, monkeypatch):
    real = shutil.move
    calls = {"n": 0}

    def flaky(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:
            raise PermissionError("denied")
        return real(src, dst)

    monkeypatch.setattr(mpswitch.shutil, "move", flaky)
    with pytest.raises(SwitchError) as e:
        set_loader(False, p, NOT_RUNNING)
    assert "administrator" in str(e.value)
    assert (p.game / "version.dll").exists() and (p.game / "compat_ship.toml").exists()


def test_only_dll_present(p):
    (p.game / "compat_ship.toml").unlink()
    set_loader(False, p, NOT_RUNNING)
    assert loader_state(p) == "off"
    set_loader(True, p, NOT_RUNNING)
    assert loader_state(p) == "on"


def test_loader_version_none_when_absent(p):
    (p.game / "version.dll").unlink()
    assert loader_version(p) is None
