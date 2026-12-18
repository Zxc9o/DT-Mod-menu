# DT Mod Loader

A mod installer for **Dirt Town**, by Zxc9o (Zxc9o Labs).

Drop mod zips or folders into the window. DT Mod Loader checks each mod and copies its files to the folder the game reads them from:

- **Official mods** (`mod.toml` with `format = 2`): vehicles and items, copied to `%APPDATA%\Dirt Town\<steam id>\mods\<mod id>\`
- **Loader mods** (mods and maps made for the third-party *Dirt Town Mod Loader* by keemm4): copied to `<game folder>\mods\<name>\`

It also reads `dirttown.log` to show which mods the game loaded or refused. It can turn mods off, uninstall them and restore backups, and it has a one-click switch that turns the third-party loader off before you join multiplayer. If you drop in keemm4's loader zip, it can install that loader's `version.dll` next to `dirttown.exe`, after backing up the one already there.

DT Mod Loader is an installer only. It does not inject code into the game or patch the game. It only moves mod files, and the loader's own `version.dll` when you ask it to, between folders.

Nexus Mods page: https://www.nexusmods.com/dirttown/mods/486

## Build it yourself (Windows)

You need **Python 3.12** (64-bit) from https://www.python.org/downloads/. Tick "Add python.exe to PATH" when you install it.

1. Download this repo (Code → Download ZIP) and unzip it.
2. Double-click `build.bat`.

`build.bat` does the following:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements-dev.txt
python -m pytest -q
pyinstaller --noconfirm --clean dtml.spec
```

The app is created in `dist\DT Mod Loader\DT Mod Loader.exe`, and that folder is zipped to `DT_Mod_Loader_v0.1.1.zip`. That zip is the file uploaded to Nexus.

To run from source without building: `python run_dt_mod_loader.py`.

## About antivirus warnings

The .exe is made with [PyInstaller](https://pyinstaller.org/), which packs Python and the app's code into one program. Some antivirus engines flag PyInstaller programs, because malware is built with the same tool. To avoid that:

- The launcher part of the .exe (`bootloader/runw.exe`) is compiled from PyInstaller's own source instead of using its stock launcher. See `bootloader/README.md` and `tools/build_bootloader.sh`.
- The build has no zip inside the zip (`noarchive=True` in `dtml.spec`). `tools/check_dist.py` stops the build if one appears.
- No UPX packing, and the .exe carries version information.

If you'd rather not trust the prebuilt .exe, build it yourself from this source using the steps above.

## Project layout

| Path | What it is |
|------|------------|
| `dtml/scan.py` | Safe unzipping (blocks path tricks and oversized files) and finding mods inside a drop |
| `dtml/manifest.py` | Reads `mod.toml` for both mod kinds |
| `dtml/checks.py` | Checks before install: ids, clashes, missing files, game version |
| `dtml/install.py` | Installs mods, with backups of anything replaced |
| `dtml/library.py` | Installed list, on/off, uninstall, restore |
| `dtml/mpswitch.py` | Turns the third-party loader's files on or off |
| `dtml/logread.py` | Reads `dirttown.log` for loaded and refused mods |
| `dtml/gui/` | The window (PySide6) |
| `tests/` | pytest tests |
| `dtml.spec`, `version_info.txt` | PyInstaller build settings |
