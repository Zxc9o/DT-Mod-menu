# PyInstaller spec for DT Mod Loader. One-folder build and noarchive=True: no zip inside the zip (Nexus quarantines those).
# Build with build.bat on Windows.
block_cipher = None

EXCLUDES = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.Qt3DCore",
    "PySide6.Qt3DRender", "PySide6.QtQuick", "PySide6.QtQml", "PySide6.QtQuick3D", "PySide6.QtMultimedia",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtPdf", "PySide6.QtBluetooth",
    "PySide6.QtSql", "PySide6.QtTest", "tkinter", "unittest", "pytest",
]

a = Analysis(["run_dt_mod_loader.py"], pathex=["."], binaries=[],
             datas=[("dtml/assets/dt_mod_loader.ico", "dtml/assets")], hiddenimports=[],
             hookspath=[], runtime_hooks=[], excludes=EXCLUDES, cipher=block_cipher, noarchive=True)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="DT Mod Loader", debug=False, strip=False,
          upx=False, console=False, version="version_info.txt",
          icon="dtml/assets/dt_mod_loader.ico")
coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, strip=False, upx=False, name="DT Mod Loader")
