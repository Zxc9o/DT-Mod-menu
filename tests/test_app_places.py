import json

from dtml.gui.settings import resolve_places


def test_single_data_dir_used_and_saved(tmp_path):
    (tmp_path / "Dirt Town/42/mods").mkdir(parents=True)
    app = tmp_path / "DT Mod Loader"
    p = resolve_places(tmp_path, app, steam_root=tmp_path / "nosteam", pick=lambda opts: None)
    assert p.data == tmp_path / "Dirt Town/42" and p.game is None
    assert json.loads((app / "settings.json").read_text())["data"] == str(p.data)


def test_many_data_dirs_asks(tmp_path):
    for d in ("Dirt Town/1/mods", "Dirt Town/2/mods"):
        (tmp_path / d).mkdir(parents=True)
    p = resolve_places(tmp_path, tmp_path / "app", steam_root=tmp_path, pick=lambda opts: opts[1])
    assert p.data.name == "2"


def test_none_found_returns_none_when_not_picked(tmp_path):
    assert resolve_places(tmp_path, tmp_path / "app", steam_root=tmp_path, pick=lambda opts: None) is None


def test_saved_settings_win(tmp_path):
    (tmp_path / "Dirt Town/1/mods").mkdir(parents=True)
    (tmp_path / "Dirt Town/2/mods").mkdir(parents=True)
    app = tmp_path / "app"
    app.mkdir()
    (app / "settings.json").write_text(json.dumps({"data": str(tmp_path / "Dirt Town/2")}))
    assert resolve_places(tmp_path, app, steam_root=tmp_path, pick=lambda o: 1 / 0).data.name == "2"
