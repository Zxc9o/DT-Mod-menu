"""Entry point: python -m dtml, or DT Mod Loader.exe."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

from .main_window import ICON_PATH, MainWindow
from .settings import resolve_places
from .style import DARK


def _steam_root() -> Path | None:
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                return Path(winreg.QueryValueEx(k, "SteamPath")[0])
        except OSError:
            pass
    default = Path(r"C:\Program Files (x86)\Steam")
    return default if default.is_dir() else None


def _pick(options: list[Path]) -> Path | None:
    if options:
        labels = [f"{p.parent.name} — {p.name}" for p in options]
        choice, ok = QInputDialog.getItem(None, "DT Mod Loader", "Which Dirt Town profile should mods go to?",
                                          labels, 0, False)
        return options[labels.index(choice)] if ok else None
    QMessageBox.information(None, "DT Mod Loader",
                            "Dirt Town's data folder wasn't found. Start Dirt Town once so it creates its folders, "
                            "or pick the folder yourself (the one the game's MODS page shows, without \\mods).")
    d = QFileDialog.getExistingDirectory(None, "Pick Dirt Town's data folder")
    return Path(d) if d else None


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DT Mod Loader")
    app.setStyleSheet(DARK)
    if ICON_PATH.is_file():
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    if sys.platform == "win32":  # own taskbar group and icon instead of python's
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Zxc9o.DTModLoader")
        except Exception:
            pass
    appdata = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    places = resolve_places(appdata, appdata / "DT Mod Loader", _steam_root(), _pick)
    if places is None:
        return 0
    w = MainWindow(places)
    w.show()
    if places.game is None:
        w.statusBar().showMessage("Dirt Town's install folder wasn't found: loader mods and the switch are hidden.", 0)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
