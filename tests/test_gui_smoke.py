import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication  # noqa: E402

from dtml.gui.main_window import MainWindow  # noqa: E402
from dtml.paths import Places  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def places(tmp_path):
    p = Places(data=tmp_path / "data", game=tmp_path / "game", app=tmp_path / "app")
    for d in (p.data / "mods", p.game / "mods", p.app):
        d.mkdir(parents=True)
    (p.game / "dirttown.exe").write_text("")
    return p


def window(places):
    return MainWindow(places, game_running=lambda: False, ask=lambda *a: True, tell=lambda *a: None)


def test_gui_smoke(qapp, tmp_path, h, places):
    h.make_official(tmp_path / "t" / "m")
    z = h.zip_dir(tmp_path / "t", tmp_path / "m.zip")
    w = window(places)
    w.handle_drop([z])
    assert len(w.cards) == 1
    assert w.cards[0].install_button.isEnabled()


def test_card_installs_and_lists(qapp, tmp_path, h, places):
    h.make_official(tmp_path / "t" / "m")
    w = window(places)
    w.handle_drop([h.zip_dir(tmp_path / "t", tmp_path / "m.zip")])
    w.cards[0].install()
    assert (places.data / "mods" / "test_mod" / "mod.toml").exists()
    assert w.cards == []
    assert w.official_table.rowCount() == 1


def test_loader_card_blocked_without_loader(qapp, tmp_path, h, places):
    h.make_loader(tmp_path / "t" / "map")
    w = window(places)
    w.handle_drop([tmp_path / "t"])
    c = w.cards[0]
    assert not c.install_button.isEnabled()
    assert "isn't installed" in c.issue_text()


def test_loader_card_banner_with_loader(qapp, tmp_path, h, places):
    (places.game / "version.dll").write_text("dll")
    h.make_loader(tmp_path / "t" / "map")
    w = window(places)
    w.handle_drop([tmp_path / "t"])
    assert "Loader mod: changes game code." in w.cards[0].banner_text()
    assert w.switch_button.isVisible() or not w.isVisible()
    assert w.switch_button.text().startswith("Loader mods: ON")


def test_empty_zip_card(qapp, tmp_path, h, places):
    (tmp_path / "t").mkdir()
    (tmp_path / "t" / "readme.txt").write_text("x")
    w = window(places)
    w.handle_drop([tmp_path / "t"])
    assert len(w.cards) == 1 and "No mod found" in w.cards[0].issue_text()


def test_refresh_leaves_no_stale_row_buttons(qapp, tmp_path, h, places):
    from PySide6.QtWidgets import QPushButton
    from dtml.install import install_official
    from dtml.scan import find_mods
    h.make_official(tmp_path / "t" / "m")
    install_official(find_mods(tmp_path / "t")[0], places)
    w = window(places)
    w.refresh()
    w.refresh()
    qapp.processEvents()
    alive = [b for b in w.official_table.findChildren(QPushButton) if b.isVisibleTo(w.official_table)]
    assert len(alive) == 3


def test_corrupt_zip_gives_card_not_crash(qapp, tmp_path, h, places):
    import zipfile
    z = tmp_path / "c.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.writestr("mod.toml", "x" * 2000)
    data = bytearray(z.read_bytes()); data[45] ^= 0xFF; z.write_bytes(bytes(data))
    h.make_official(tmp_path / "t" / "m")
    w = window(places)
    w.handle_drop([z, tmp_path / "t"])
    assert len(w.cards) == 2 and "damaged" in w.cards[0].issue_text()


def test_loader_install_refused_while_game_runs(qapp, tmp_path, h, places):
    (places.game / "version.dll").write_text("dll")
    h.make_loader(tmp_path / "t" / "map", game=[])
    told = []
    w = MainWindow(places, game_running=lambda: True, ask=lambda *a: True, tell=lambda *a: told.append(a))
    w.handle_drop([tmp_path / "t"])
    w.cards[0].install()
    assert not (places.game / "mods" / "map").exists()
    assert any("Close Dirt Town first" in t[1] for t in told)


def test_author_is_zxc9o(qapp, places):
    w = window(places)
    assert w.windowTitle().endswith("— Zxc9o")
    assert "Labs" not in w.windowTitle()


def test_window_has_app_icon(qapp, places):
    w = window(places)
    icon = w.windowIcon()
    assert not icon.isNull()
    assert max(s.width() for s in icon.availableSizes()) >= 256


def test_clicking_drop_area_opens_chooser_and_reviews_picked_zip(qapp, tmp_path, h, places):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    h.make_official(tmp_path / "t" / "m")
    z = h.zip_dir(tmp_path / "t", tmp_path / "m.zip")
    asked = []
    w = MainWindow(places, game_running=lambda: False, ask=lambda *a: True, tell=lambda *a: None,
                   choose_files=lambda: asked.append(1) or [z])
    QTest.mouseClick(w.drop_label, Qt.MouseButton.LeftButton)
    assert asked == [1]
    assert len(w.cards) == 1
    assert "click" in w.drop_label.text().lower()


def test_cancelled_chooser_adds_nothing(qapp, places):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    w = MainWindow(places, game_running=lambda: False, ask=lambda *a: True, tell=lambda *a: None,
                   choose_files=lambda: [])
    QTest.mouseClick(w.drop_label, Qt.MouseButton.LeftButton)
    assert w.cards == []


def _bundle(tmp_path):
    b = tmp_path / "t" / "Dirt Town Mod Loader 4.0.1"
    b.mkdir(parents=True)
    (b / "version.dll").write_text("new dll")
    (b / "compat_ship.toml").write_text("new toml")
    return tmp_path / "t"


def test_loader_bundle_card_can_install(qapp, tmp_path, places):
    w = window(places)
    w.handle_drop([_bundle(tmp_path)])
    c = w.cards[0]
    assert c.install_button.isEnabled() and c.install_button.text() == "Install loader"
    assert "never installs" not in c.issue_text()
    c.install()
    assert (places.game / "version.dll").read_text() == "new dll"
    assert w.cards == []


def test_loader_bundle_install_asks_first(qapp, tmp_path, places):
    asked = []
    w = MainWindow(places, game_running=lambda: False, ask=lambda t, m: asked.append(m) or False, tell=lambda *a: None)
    w.handle_drop([_bundle(tmp_path)])
    w.cards[0].install()
    assert asked and str(places.game) in asked[0]
    assert not (places.game / "version.dll").exists()
    assert len(w.cards) == 1


def test_loader_bundle_mentions_backup_of_current_loader(qapp, tmp_path, places):
    (places.game / "version.dll").write_text("old dll")
    asked = []
    w = MainWindow(places, game_running=lambda: False, ask=lambda t, m: asked.append(m) or True, tell=lambda *a: None)
    w.handle_drop([_bundle(tmp_path)])
    w.cards[0].install()
    assert "backed up" in asked[0]


def test_install_all_skips_the_loader(qapp, tmp_path, places):
    w = window(places)
    w.handle_drop([_bundle(tmp_path)])
    w.install_all()
    assert not (places.game / "version.dll").exists()


def test_loader_bundle_blocked_while_game_runs(qapp, tmp_path, places):
    told = []
    w = MainWindow(places, game_running=lambda: True, ask=lambda *a: True, tell=lambda t, m: told.append(m))
    w.handle_drop([_bundle(tmp_path)])
    w.cards[0].install()
    assert not (places.game / "version.dll").exists()
    assert any("Close Dirt Town" in m for m in told)


def test_loader_mod_install_says_restart_not_reload(qapp, tmp_path, h, places):
    # keemm4's README: "Restart for loader ZIPs". RELOAD on the MODS page only reloads official mods.
    (places.game / "version.dll").write_text("dll")
    h.make_loader(tmp_path / "t" / "map", game=[])
    w = window(places)
    w.handle_drop([tmp_path / "t"])
    w.cards[0].install()
    msg = w.statusBar().currentMessage()
    assert "Restart Dirt Town" in msg and "RELOAD" not in msg


def test_official_mod_install_still_says_reload(qapp, tmp_path, h, places):
    h.make_official(tmp_path / "t" / "m")
    w = window(places)
    w.handle_drop([tmp_path / "t"])
    w.cards[0].install()
    assert "RELOAD" in w.statusBar().currentMessage()


def _gutted_loader_zip(tmp_path):
    # A friend's re-zipped loader download: README and licenses, but version.dll gone (antivirus).
    import zipfile
    z = tmp_path / "Dirt Town Mod Loader 4.0.1 (2).zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("DTML/Dirt Town Mod Loader - README.txt", "Dirt Town Mod Loader 4.0.1 | Windows x64")
        f.writestr("DTML/licenses/Dear ImGui.txt", "MIT")
    return z


def test_loader_download_without_dll_says_so(qapp, tmp_path, places):
    w = window(places)
    w.handle_drop([_gutted_loader_zip(tmp_path)])
    text = w.cards[0].issue_text()
    assert "version.dll is missing" in text and "antivirus" in text.lower()
    assert "__root__" not in text


def test_no_mod_listing_hides_internal_folder(qapp, tmp_path, places):
    import zipfile
    z = tmp_path / "junk.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("notes.txt", "hi")
    w = window(places)
    w.handle_drop([z])
    text = w.cards[0].issue_text()
    assert "notes.txt" in text and "__root__" not in text
