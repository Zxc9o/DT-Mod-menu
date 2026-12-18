import os

from dtml.checks import GAME_WORDS, Issue, check_loader, check_official
from dtml.scan import find_mods

MISSING_LOADER = "This mod needs the third-party Dirt Town Mod Loader, which isn't installed."


def official(tmp_path, h, **kw):
    h.make_official(tmp_path / "t" / "m", **kw)
    return find_mods(tmp_path / "t")[0]


def levels(issues):
    return [i.level for i in issues]


def run(f, ids=None, items=None, count=0):
    return check_official(f, ids or {}, items or {}, count)


def test_clean_official_no_issues(tmp_path, h):
    assert run(official(tmp_path, h)) == []


def test_missing_item_file_error(tmp_path, h):
    f = official(tmp_path, h)
    (f.root / "test_mod.toml").unlink()
    issues = run(f)
    assert "error" in levels(issues) and any("test_mod.toml" in i.text for i in issues)


def test_missing_referenced_mesh_error(tmp_path, h):
    f = official(tmp_path, h)
    (f.root / "test_mod.mesh").unlink()
    assert any(i.level == "error" and "test_mod.mesh" in i.text for i in run(f))


def test_bad_id_error(tmp_path, h):
    f = official(tmp_path, h, id="kind_2", items=(("kind_x", "k.toml"),))
    assert any(i.level == "error" and "kind_2" in i.text for i in run(f))


def test_dll_in_official_error(tmp_path, h):
    f = official(tmp_path, h, extra_files=("evil.dll",))
    assert any(i.level == "error" and ".dll" in i.text for i in run(f))


def test_flatten_clash_error(tmp_path, h):
    f = official(tmp_path, h, extra_files=("a/x.wav", "b/x.wav"))
    assert any(i.level == "error" and "x.wav" in i.text for i in run(f))


def test_item_id_clash_warn(tmp_path, h):
    issues = run(official(tmp_path, h), items={"test_mod": "other_mod"})
    assert levels(issues) == ["warn"] and "other_mod" in issues[0].text


def test_mod_id_clash_warn(tmp_path, h):
    issues = run(official(tmp_path, h), ids={"test_mod": "test_mod_folder"})
    assert levels(issues) == ["warn"]


def test_game_word_warn(tmp_path, h):
    assert "rock_bucket" in GAME_WORDS
    f = official(tmp_path, h, items=(("rock_bucket", "rb.toml"),))
    assert levels(run(f)) == ["warn"]


def test_requires_missing_warn(tmp_path, h):
    f = official(tmp_path, h, requires=("base_pack",))
    issues = run(f)
    assert levels(issues) == ["warn"] and "base_pack" in issues[0].text
    assert run(f, ids={"base_pack": "base_pack"}) == []


def test_over_256mb_warn(tmp_path, h):
    f = official(tmp_path, h)
    with open(f.root / "test_mod.mesh", "wb") as fh:
        fh.truncate(257 * 1024 * 1024)
    assert any(i.level == "warn" and "256 MB" in i.text for i in run(f))


def test_256_mods_warn(tmp_path, h):
    assert any("256" in i.text for i in run(official(tmp_path, h), count=256))


def loader(tmp_path, h, **kw):
    h.make_loader(tmp_path / "t" / "map", **kw)
    return find_mods(tmp_path / "t")[0]


def lrun(f, build="25c710534b58", present=True, version=None, names=()):
    return check_loader(f, build, present, version, set(names))


def test_loader_clean(tmp_path, h):
    assert lrun(loader(tmp_path, h, game=["25c710534b58"])) == []


def test_loader_absent_error(tmp_path, h):
    issues = lrun(loader(tmp_path, h), present=False)
    assert issues == [Issue("error", MISSING_LOADER)]


def test_build_mismatch_warn(tmp_path, h):
    issues = lrun(loader(tmp_path, h, game=["9b728dc85f75"]))
    assert levels(issues) == ["warn"] and "another game version" in issues[0].text


def test_needs_missing_warn(tmp_path, h):
    f = loader(tmp_path, h, needs=["props.toml"])
    assert lrun(f) == []
    (f.root / "props.toml").unlink()
    assert levels(lrun(f)) == ["warn"]


def test_needs_found_in_subfolder(tmp_path, h):
    f = loader(tmp_path, h, needs=["props.toml"])
    os.makedirs(f.root / "override")
    (f.root / "props.toml").rename(f.root / "override" / "props.toml")
    assert lrun(f) == []


def test_same_name_warn(tmp_path, h):
    assert levels(lrun(loader(tmp_path, h), names=["Test Map"])) == ["warn"]


def test_loader_too_old_warn(tmp_path, h):
    f = loader(tmp_path, h, loader="4.0.1")
    assert levels(lrun(f, version="2.4.0")) == ["warn"]
    assert lrun(f, version=None) == []
    assert lrun(f, version="4.0.5") == []


def test_official_example_ids_not_game_words():
    for i in ["articulated_hauler", "crawler_dozer", "crawler_excavator", "crawler_excavator_bucket",
              "flatbed_truck", "tipping_trailer", "wheel_loader", "wheel_loader_bucket"]:
        assert i not in GAME_WORDS


def test_other_loader_warns_by_name(tmp_path, h):
    # A friend had the CAT compat loader's version.dll; keemm4-style maps were installed but never loaded.
    f = loader(tmp_path, h, loader="4.0.1")
    issues = check_loader(f, "25c710534b58", True, "0.2.6", set(), loader_product="CAT Compat Loader")
    assert levels(issues) == ["warn"]
    assert "CAT Compat Loader" in issues[0].text and "Dirt Town Mod Loader" in issues[0].text


def test_keemm4_loader_by_name_is_clean(tmp_path, h):
    f = loader(tmp_path, h, loader="4.0.1")
    assert check_loader(f, "25c710534b58", True, "4.0.1", set(), loader_product="Dirt Town Mod Loader") == []


def test_unnamed_loader_warns(tmp_path, h):
    f = loader(tmp_path, h, loader="4.0.1")
    issues = check_loader(f, "25c710534b58", True, None, set(), loader_product="")
    assert levels(issues) == ["warn"] and "unknown loader" in issues[0].text
