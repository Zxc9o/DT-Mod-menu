# bootloader/runw.exe

PyInstaller's Windows launcher (the part of `DT Mod Loader.exe` that starts Python), compiled from
the PyInstaller 6.22.3 source with MinGW-w64 instead of using the prebuilt one that ships with PyInstaller.

Why: many antivirus engines flag PyInstaller's stock launcher, because malware is built with it too.
A launcher compiled from the same source has its own fingerprint and gets far fewer false positives.

`build.bat` copies this file over the stock launcher in the build's virtual environment before running
PyInstaller. To rebuild it yourself: `tools/build_bootloader.sh` (Linux, MinGW-w64).
The PyInstaller version here must match `requirements-dev.txt`.
