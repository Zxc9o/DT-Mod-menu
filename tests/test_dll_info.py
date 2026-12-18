from dtml.mpswitch import dll_strings, loader_product
from dtml.paths import Places


def _fake_dll(fields):
    # Version resources store each key and value as UTF-16 text, zero-terminated and padded to 4 bytes.
    out = b"MZ" + b"\0" * 62
    for k, v in fields.items():
        for s in (k, v):
            b = (s + "\0").encode("utf-16-le")
            out += b + b"\0" * (-len(b) % 4)
    return out


def test_reads_product_name_and_version(tmp_path):
    d = tmp_path / "version.dll"
    d.write_bytes(_fake_dll({"FileVersion": "4.0.1", "ProductName": "Dirt Town Mod Loader"}))
    info = dll_strings(d)
    assert info["ProductName"] == "Dirt Town Mod Loader" and info["FileVersion"] == "4.0.1"


def test_missing_or_unreadable(tmp_path):
    assert dll_strings(tmp_path / "nope.dll") == {}
    (tmp_path / "x.dll").write_bytes(b"MZ junk")
    assert dll_strings(tmp_path / "x.dll") == {}


def test_loader_product_of_game_folder(tmp_path):
    p = Places(data=tmp_path / "d", game=tmp_path / "g", app=tmp_path / "a")
    p.game.mkdir()
    assert loader_product(p) is None
    (p.game / "version.dll").write_bytes(_fake_dll({"ProductName": "CAT Compat Loader"}))
    assert loader_product(p) == "CAT Compat Loader"


def test_loader_without_product_name_is_empty_not_none(tmp_path):
    p = Places(data=tmp_path / "d", game=tmp_path / "g", app=tmp_path / "a")
    p.game.mkdir()
    (p.game / "version.dll").write_bytes(b"MZ" + b"\0" * 200)
    assert loader_product(p) == ""
