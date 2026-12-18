#!/bin/sh
# Rebuilds bootloader/runw.exe (PyInstaller's Windows launcher) from PyInstaller's own source.
# A self-built launcher has its own fingerprint, so antivirus engines that flag PyInstaller's stock
# launcher (also used by malware) don't match it. Run on Linux with MinGW-w64:
#   apt-get install gcc-mingw-w64-x86-64
set -e
VER=6.22.3   # must match requirements-dev.txt
cd "$(mktemp -d)"
pip download --no-binary :all: --no-deps "pyinstaller==$VER" -d .
tar xzf "pyinstaller-$VER.tar.gz"
cd "pyinstaller-$VER/bootloader"
CC=x86_64-w64-mingw32-gcc python3 ./waf distclean all --target-arch=64bit
cp ../PyInstaller/bootloader/Windows-64bit-intel/runw.exe "$OLDPWD/../../bootloader/runw.exe" 2>/dev/null || \
  echo "Built: $(pwd)/../PyInstaller/bootloader/Windows-64bit-intel/runw.exe - copy it to bootloader/runw.exe"
