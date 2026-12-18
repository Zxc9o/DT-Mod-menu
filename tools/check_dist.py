"""Fail the build if the app folder holds an archive inside it.

Nexus Mods quarantines uploads with nested archives (a zip inside the zip). PyInstaller adds
base_library.zip unless the spec sets noarchive=True.
Usage: python tools/check_dist.py "dist/DT Mod Loader"
"""
import sys
import zipfile
from pathlib import Path

ARCHIVE_SUFFIXES = {".zip", ".pyz", ".7z", ".rar", ".tar", ".gz", ".cab", ".jar"}


def nested_archives(folder: Path) -> list[Path]:
    out = []
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and (p.suffix.lower() in ARCHIVE_SUFFIXES or (p.suffix.lower() not in {".exe", ".dll", ".pyd"}
                                                                     and zipfile.is_zipfile(p))):
            out.append(p)
    return out


if __name__ == "__main__":
    found = nested_archives(Path(sys.argv[1]))
    for p in found:
        print(f"Nested archive (Nexus will quarantine this): {p}")
    sys.exit(1 if found else 0)
