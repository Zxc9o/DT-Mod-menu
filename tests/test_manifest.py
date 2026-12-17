from pathlib import Path

import pytest

from dtml.manifest import LoaderManifest, ManifestError, OfficialManifest, parse_mod_toml, valid_id

FLATBED = '''format = 2
id = "flatbed_truck"
name = "Flatbed truck"
author = "Dirt Town"
version = 1

[[item]]
id = "flatbed_truck"
file = "flatbed_truck.toml"
'''
CEDAR = '''# Cedar Creek
name = "Cedar Creek"
version = "2.1.1"
loader = "4.0.1"
description = "map"
enabled = true
needs = ["props.toml"]
'''


def put(tmp_path, text, bom=False):
    p = tmp_path / "mod.toml"
    p.write_bytes(("\ufeff" if bom else "").encode() + text.encode())
    return p


def test_official_parsed(tmp_path):
    m = parse_mod_toml(put(tmp_path, FLATBED))
    assert isinstance(m, OfficialManifest)
    assert m.id == "flatbed_truck" and m.version == 1
    assert m.items == [("flatbed_truck", "flatbed_truck.toml")]


def test_loader_parsed(tmp_path):
    m = parse_mod_toml(put(tmp_path, CEDAR))
    assert isinstance(m, LoaderManifest)
    assert m.loader == "4.0.1" and m.needs == ["props.toml"] and m.name == "Cedar Creek"


def test_bom_tolerated(tmp_path):
    assert parse_mod_toml(put(tmp_path, FLATBED, bom=True)).id == "flatbed_truck"


def test_bad_toml_raises_plain_message(tmp_path):
    with pytest.raises(ManifestError) as e:
        parse_mod_toml(put(tmp_path, "id = = 3"))
    assert "can't be read" in str(e.value)


def test_format_1_raises(tmp_path):
    with pytest.raises(ManifestError) as e:
        parse_mod_toml(put(tmp_path, FLATBED.replace("format = 2", "format = 1")))
    assert "format 1" in str(e.value)


def test_text_version_in_official_raises(tmp_path):
    with pytest.raises(ManifestError):
        parse_mod_toml(put(tmp_path, FLATBED.replace("version = 1", 'version = "1"')))


def test_neither_raises(tmp_path):
    with pytest.raises(ManifestError) as e:
        parse_mod_toml(put(tmp_path, 'name = "x"\n'))
    assert "not a Dirt Town mod" in str(e.value)


def test_valid_id():
    assert valid_id("cat_d9l")
    assert not valid_id("kind_2")
    assert not valid_id("9abc")
    assert not valid_id("a" * 33)
    assert valid_id("a" * 32)
