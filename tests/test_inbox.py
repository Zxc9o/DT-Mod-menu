import zipfile

from dtml.inbox import inbox_ready


def test_inbox_waits_for_stable_size(tmp_path):
    z = tmp_path / "a.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("mod.toml", "x")
    seen = {}
    assert not inbox_ready(z, seen, now=100.0)
    assert not inbox_ready(z, seen, now=101.0)
    assert inbox_ready(z, seen, now=102.5)


def test_inbox_size_change_restarts_wait(tmp_path):
    z = tmp_path / "a.zip"
    z.write_bytes(b"PK")
    seen = {}
    inbox_ready(z, seen, now=0.0)
    z.write_bytes(b"PK more")
    assert not inbox_ready(z, seen, now=3.0)
    assert not inbox_ready(z, seen, now=4.0)


def test_inbox_rejects_partial_zip(tmp_path):
    z = tmp_path / "a.zip"
    z.write_bytes(b"PK\x03\x04 truncated")
    seen = {}
    inbox_ready(z, seen, now=0.0)
    assert not inbox_ready(z, seen, now=5.0)


def test_inbox_missing_file(tmp_path):
    assert not inbox_ready(tmp_path / "gone.zip", {}, now=0.0)
