from pathlib import Path

from dtml.logread import Status, read_status

DATA = (Path(__file__).parent / "data" / "refusals.txt").read_text()


def test_loaded_line():
    s = read_status(DATA, ["CAT_140M"])
    assert s["CAT_140M"] == Status("loaded", "version 410")


def test_refused_line():
    s = read_status(DATA, ["yellow_loader"])
    assert s["yellow_loader"].state == "refused"
    assert s["yellow_loader"].detail.startswith("yellow_loader.toml: [[container]]")


def test_unseen():
    assert read_status(DATA, ["volvo_a60h"])["volvo_a60h"] == Status("unseen", "")


def test_last_wins():
    text = DATA + "\nmod: loaded 'yellow_loader' 110 from C:\\x/mods\\yellow_loader\n"
    assert read_status(text, ["yellow_loader"])["yellow_loader"].state == "loaded"


def test_folder_match_ignores_case():
    assert read_status(DATA, ["cat_140m"])["cat_140m"].state == "loaded"
