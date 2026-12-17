from dtml.paths import find_data_dirs, find_game_dir, game_build


def test_find_data_dirs_skips_non_numeric(tmp_path):
    for d in ["Dirt Town/123456789/mods", "Dirt Town/abc/mods", "Dirt Town/42/other", "Dirt Town Demo/7/saves"]:
        (tmp_path / d).mkdir(parents=True)
    got = sorted(p.relative_to(tmp_path).as_posix() for p in find_data_dirs(tmp_path))
    assert got == ["Dirt Town Demo/7", "Dirt Town/123456789"]


def test_find_game_dir_from_vdf(tmp_path):
    steam = tmp_path / "Steam"
    lib2 = tmp_path / "Lib2"
    (lib2 / "steamapps/common/Dirt Town").mkdir(parents=True)
    (lib2 / "steamapps/common/Dirt Town/dirttown.exe").write_text("")
    (steam / "steamapps").mkdir(parents=True)
    p1 = str(steam).replace("\\", "\\\\")
    p2 = str(lib2).replace("\\", "\\\\")
    (steam / "steamapps/libraryfolders.vdf").write_text(
        f'"libraryfolders"\n{{\n\t"0"\n\t{{\n\t\t"path"\t\t"{p1}"\n\t}}\n\t"1"\n\t{{\n\t\t"path"\t\t"{p2}"\n\t}}\n}}\n')
    assert find_game_dir(steam) == lib2 / "steamapps/common/Dirt Town"


def test_find_game_dir_none(tmp_path):
    assert find_game_dir(tmp_path) is None


def test_game_build_parsed(tmp_path):
    log = tmp_path / "dirttown.log"
    log.write_text("data: packed x, 822 entries\nx\ny\nDirt Town 0.2.0 (25c710534b58), data C:/x\n")
    assert game_build(log) == "25c710534b58"
    assert game_build(tmp_path / "missing.log") is None
