import zipfile

from tools.check_dist import nested_archives


def test_finds_zip_inside_the_app_folder(tmp_path):
    (tmp_path / "_internal").mkdir()
    with zipfile.ZipFile(tmp_path / "_internal" / "base_library.zip", "w") as z:
        z.writestr("os.pyc", b"x")
    (tmp_path / "app.exe").write_bytes(b"MZ")
    assert [p.name for p in nested_archives(tmp_path)] == ["base_library.zip"]


def test_clean_folder(tmp_path):
    (tmp_path / "_internal").mkdir()
    (tmp_path / "_internal" / "os.pyc").write_bytes(b"x")
    assert nested_archives(tmp_path) == []
