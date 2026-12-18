"""The main window: drop area, review cards, installed lists, the Multiplayer-safe switch."""
from __future__ import annotations

import shutil
import tomllib
import uuid
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QStandardPaths, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QListWidget,
                               QMainWindow, QMessageBox, QPushButton, QScrollArea, QTableWidget,
                               QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from .. import __version__
from ..backup import move_to_backup
from ..checks import Issue, check_loader, check_official
from ..inbox import inbox_ready
from ..install import InstallError, compare_version, install_loader, install_official, loader_folder
from ..library import Installed, list_backups, list_installed, restore, set_enabled, uninstall
from ..logread import read_status
from ..manifest import LoaderManifest, OfficialManifest
from ..mpswitch import (SwitchError, bundle_version, install_loader_files, is_game_running, loader_product,
                       loader_state, loader_version, set_loader)
from ..paths import Places, game_build
from ..scan import ROOT_DIR, Found, UnsafeArchive, find_mods, unpack
from .review_card import ReviewCard
from .style import DARK

ICON_PATH = Path(__file__).resolve().parent.parent / "assets" / "dt_mod_loader.ico"
RELOAD_HINT = "Press RELOAD on the game's MODS page (at the main menu) to load it."
LOADER_DLL_MISSING = ("This is keemm4's Dirt Town Mod Loader download, but version.dll is missing, so there is "
                      "nothing to install. Antivirus often removes it when the zip is unzipped. Download the loader "
                      "again and drop the zip in without unzipping it. If version.dll is still missing, check "
                      "Windows Security's Protection history.")
# keemm4's loader reads loader mods and maps only at startup ("Restart for loader ZIPs").
RESTART_HINT = "Restart Dirt Town to load it. Loader mods and maps only load when the game starts."
LOADER_NOTE = ("Goes next to dirttown.exe and runs code inside the game. Any mods inside the zip are shown as "
               "their own cards.")


def _default_ask(title: str, text: str) -> bool:
    return QMessageBox.question(None, title, text) == QMessageBox.StandardButton.Yes


def _default_tell(title: str, text: str) -> None:
    QMessageBox.information(None, title, text)


class DropArea(QLabel):
    """The dashed drop area; a click on it asks to browse for mod zips."""
    clicked = Signal()

    def mouseReleaseEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)


class MainWindow(QMainWindow):
    def __init__(self, places: Places, game_running: Callable[[], bool] = is_game_running,
                 ask: Callable[[str, str], bool] = _default_ask, tell: Callable[[str, str], None] = _default_tell,
                 choose_files: Callable[[], list[Path]] | None = None):
        super().__init__()
        self.places = places
        self.game_running = game_running
        self.ask, self.tell = ask, tell
        self.choose_files = choose_files or self._browse_for_zips
        self._browse_dir = ""
        self.cards: list[ReviewCard] = []
        self._sources: dict[Path, dict] = {}
        self._inbox_seen: dict[Path, tuple[int, float]] = {}
        self._inbox_done: set[tuple[Path, int]] = set()
        self._log_mtime = 0.0
        self._clock = 0.0

        self.inbox_dir = places.app / "inbox"
        self.tmp_dir = places.app / "tmp"
        self.inbox_dir.mkdir(parents=True, exist_ok=True)
        self._clean_old_tmp()
        self.tmp_dir = self.tmp_dir / uuid.uuid4().hex  # this window's own scratch folder
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

        self.setWindowTitle(f"DT Mod Loader {__version__} — Zxc9o")
        self.setStyleSheet(DARK)
        if ICON_PATH.is_file():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setAcceptDrops(True)
        self.resize(1100, 760)
        self._build()
        self.refresh()

        self._inbox_timer = QTimer(self, interval=1000, timeout=self._poll_inbox)
        self._inbox_timer.start()
        self._log_timer = QTimer(self, interval=2000, timeout=self._poll_log)
        self._log_timer.start()

    def _clean_old_tmp(self) -> None:
        import time
        if not self.tmp_dir.is_dir():
            return
        for d in self.tmp_dir.iterdir():  # only our own scratch folders, and only ones a day old
            try:
                if time.time() - d.stat().st_mtime > 86400:
                    shutil.rmtree(d, ignore_errors=True)
            except OSError:
                pass

    # ---------- layout ----------
    def _build(self) -> None:
        root = QWidget()
        lay = QVBoxLayout(root)
        top = QHBoxLayout()
        title = QLabel("DT Mod Loader")
        title.setObjectName("title")
        top.addWidget(title)
        sub = QLabel("by Zxc9o · installer for Dirt Town mods")
        sub.setObjectName("sub")
        top.addWidget(sub)
        top.addStretch(1)
        self.switch_button = QPushButton()
        self.switch_button.clicked.connect(self._toggle_loader)
        top.addWidget(self.switch_button)
        for text, fn in (("Open inbox", self._open_inbox), ("Open log", self._open_log), ("Backups", self._show_backups)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            top.addWidget(b)
        lay.addLayout(top)

        self.drop_label = DropArea("Drop mod zips or folders here — or click to choose zips")
        self.drop_label.setObjectName("drop")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.drop_label.setToolTip("Click to pick mod zips from a folder. You can also drop zips or folders here, "
                                   "or put zips in the inbox folder.")
        self.drop_label.clicked.connect(self._choose_and_review)
        lay.addWidget(self.drop_label)

        review_head = QHBoxLayout()
        self.review_title = QLabel("")
        review_head.addWidget(self.review_title)
        review_head.addStretch(1)
        self.install_all_button = QPushButton("Install all")
        self.install_all_button.setObjectName("primary")
        self.install_all_button.clicked.connect(self.install_all)
        review_head.addWidget(self.install_all_button)
        lay.addLayout(review_head)
        self.card_box = QVBoxLayout()
        self.card_box.addStretch(1)
        holder = QWidget()
        holder.setLayout(self.card_box)
        self.card_scroll = QScrollArea()
        self.card_scroll.setWidgetResizable(True)
        self.card_scroll.setWidget(holder)
        lay.addWidget(self.card_scroll, 2)

        self.tabs = QTabWidget()
        self.official_table = self._make_table()
        self.loader_table = self._make_table()
        self.tabs.addTab(self.official_table, "Official mods")
        loader_page = QWidget()
        lp = QVBoxLayout(loader_page)
        note = QLabel("⚠  Loader mods change game code. While the loader is on, you can't join players who don't "
                      "have the same mods. Use the Multiplayer-safe switch before joining.")
        note.setObjectName("banner")
        note.setWordWrap(True)
        lp.addWidget(note)
        lp.addWidget(self.loader_table)
        self.tabs.addTab(loader_page, "Loader mods")
        lay.addWidget(self.tabs, 3)
        self.setCentralWidget(root)

    def _make_table(self) -> QTableWidget:
        t = QTableWidget(0, 6)
        t.setHorizontalHeaderLabels(["Name", "Id / folder", "Version", "Author", "Status", ""])
        t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        t.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        t.verticalHeader().setVisible(False)
        t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        t.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        return t

    # ---------- refresh ----------
    def _log_path(self) -> Path:
        return self.places.data.parent / "dirttown.log"

    def refresh(self) -> None:
        mods = list_installed(self.places)
        try:
            log_text = self._log_path().read_text(encoding="utf-8", errors="replace")
        except OSError:
            log_text = ""
        status = read_status(log_text, [m.folder.name for m in mods if m.kind == "official"])
        for table, kind in ((self.official_table, "official"), (self.loader_table, "loader")):
            rows = [m for m in mods if m.kind == kind]
            for r in range(table.rowCount()):
                old = table.cellWidget(r, 5)
                if old is not None and r >= len(rows):
                    old.hide()
                    old.deleteLater()
            table.setRowCount(len(rows))
            for r, m in enumerate(rows):
                name = QTableWidgetItem(m.name)
                if m.picture:
                    name.setIcon(QIcon(QPixmap(str(m.picture)).scaledToHeight(28)))
                table.setItem(r, 0, name)
                table.setItem(r, 1, QTableWidgetItem(m.key))
                table.setItem(r, 2, QTableWidgetItem(m.version))
                table.setItem(r, 3, QTableWidgetItem(m.author or ""))
                if not m.enabled:
                    st = "Off (moved out by DT Mod Loader)"
                elif kind == "official":
                    s = status.get(m.folder.name)
                    st = {"loaded": f"✅ Loaded ({s.detail})", "refused": f"❌ Refused: {s.detail}",
                          "unseen": "Not seen yet — press RELOAD in the game"}[s.state]
                else:
                    st = "Loader mod"
                table.setItem(r, 4, QTableWidgetItem(st))
                old = table.cellWidget(r, 5)
                if old is not None:
                    table.removeCellWidget(r, 5)
                    old.hide()
                    old.deleteLater()
                table.setCellWidget(r, 5, self._row_buttons(m))
        state = loader_state(self.places)
        self.switch_button.setVisible(state != "absent")
        if state == "on":
            self.switch_button.setText("Loader mods: ON — click to turn off (multiplayer safe)")
            self.switch_button.setObjectName("switchOn")
        else:
            self.switch_button.setText("Loader mods: OFF (multiplayer safe) — click to turn on")
            self.switch_button.setObjectName("switchOff")
        self.switch_button.setStyleSheet("")  # re-apply the object-name style
        self.review_title.setText(f"To review ({len(self.cards)})" if self.cards else "")
        self.install_all_button.setVisible(any(c.clean for c in self.cards))

    def _row_buttons(self, m: Installed) -> QWidget:
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(2, 2, 2, 2)
        toggle = QPushButton("Turn off" if m.enabled else "Turn on")
        toggle.clicked.connect(lambda: None if (m.kind == "loader" and self._loader_busy())
                               else self._guarded(lambda: set_enabled(m, not m.enabled, self.places)))
        h.addWidget(toggle)
        un = QPushButton("Uninstall")
        un.clicked.connect(lambda: self._uninstall(m))
        h.addWidget(un)
        op = QPushButton("Open folder")
        op.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(m.folder.parent if m.folder.is_file() else m.folder))))
        h.addWidget(op)
        return w

    def _guarded(self, fn) -> None:
        try:
            fn()
        except (InstallError, SwitchError, UnsafeArchive, OSError) as e:
            self.tell("DT Mod Loader", str(e))
        self.refresh()

    def _uninstall(self, m: Installed) -> None:
        if m.kind == "loader" and self._loader_busy():
            return
        if self.ask("Uninstall", f"Uninstall {m.name}? It is moved to Backups, so you can restore it."):
            self._guarded(lambda: uninstall(m, self.places))

    # ---------- dropping and reviewing ----------
    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        self.handle_drop([Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()])

    def handle_drop(self, paths: list[Path], from_inbox: bool = False) -> None:
        for src in paths:
            src = Path(src)
            dest = self.tmp_dir / uuid.uuid4().hex
            new_cards: list[ReviewCard] = []
            try:
                root = unpack(src, dest)
                found = find_mods(root)
            except (UnsafeArchive, OSError) as e:
                new_cards.append(self._card(src.name, "Not unpacked", [Issue("error", str(e))], False, None))
                found = []
                root = None
            except Exception as e:  # never let one bad drop stop the others
                new_cards.append(self._card(src.name, "Not unpacked",
                                            [Issue("error", f"{src.name} couldn't be read: {e}")], False, None))
                found = []
                root = None
            else:
                if not found and root is not None:
                    files = [p for p in root.rglob("*") if p.name != ROOT_DIR]
                    if any(p.name.lower() == "dirt town mod loader - readme.txt" for p in files):
                        new_cards.append(self._card(src.name, "Loader download, but version.dll is missing",
                                                    [Issue("error", LOADER_DLL_MISSING)], False, None))
                    else:
                        names = sorted(p.name for p in files)[:12]
                        listing = ", ".join(names) if names else "nothing"
                        new_cards.append(self._card(src.name, "Nothing to install",
                                                    [Issue("error", f"No mod found (no mod.toml). The zip holds: {listing}")],
                                                    False, None))
            for f in found:
                try:
                    c = self._card_for(f, src)
                except Exception as e:
                    c = self._card(f.root.name, "Can't be checked", [Issue("error", f"Couldn't check this mod: {e}")],
                                   False, None)
                c.found = f
                new_cards.append(c)
            self._sources[src] = {"left": sum(1 for c in new_cards if c.installable), "inbox": from_inbox}
            for c in new_cards:
                c.source = src
                self.cards.append(c)
                self.card_box.insertWidget(self.card_box.count() - 1, c)
        self.refresh()

    def _browse_for_zips(self) -> list[Path]:
        start = self._browse_dir or QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation)
        names, _ = QFileDialog.getOpenFileNames(self, "Choose mod zips", start, "Mod zips (*.zip)")
        if names:
            self._browse_dir = str(Path(names[0]).parent)
        return [Path(n) for n in names]

    def _choose_and_review(self) -> None:
        picked = self.choose_files()
        if picked:
            self.handle_drop(picked)

    def _card(self, title, subtitle, issues, banner, on_install, notes=(), install_label="Install") -> ReviewCard:
        return ReviewCard(title, subtitle, issues, banner, on_install, self._dismiss, list(notes), install_label)

    def _installed_index(self):
        ids, items, names, versions = {}, {}, set(), {}
        for m in list_installed(self.places):
            if m.kind == "official":
                if m.enabled:
                    ids[m.key] = m.folder.name
                versions[m.key] = m.version
                try:
                    data = tomllib.loads((m.folder / "mod.toml").read_bytes().decode("utf-8-sig"))
                    for it in data.get("item", []):
                        items[str(it.get("id"))] = m.key
                except Exception:
                    pass
            else:
                names.add(m.name)
                versions[m.key] = m.version
        return ids, items, names, versions

    def _loader_busy(self) -> bool:
        if self.game_running():
            self.tell("DT Mod Loader", "Close Dirt Town first. Loader mods can't be changed while the game runs.")
            return True
        return False

    def _card_for(self, f: Found, src: Path) -> ReviewCard:
        if f.kind == "bundle":
            return self._loader_bundle_card(f)
        if f.kind == "broken":
            return self._card(f"{f.root.name}", "Can't be read", [Issue("error", f.error or "mod.toml can't be read")], False, None)
        ids, items, names, versions = self._installed_index()
        if isinstance(f.manifest, OfficialManifest):
            m = f.manifest
            issues = check_official(f, ids, items, len(ids))
            notes = []
            if m.id in versions:
                cmp = compare_version(m.version, int(versions[m.id]) if versions[m.id].isdigit() else 0)
                notes.append({"update": f"Update {versions[m.id]} → {m.version}", "same": "Same version, reinstall?",
                              "older": f"Older version! Installed: {versions[m.id]}, this: {m.version}"}[cmp])
            kinds = ", ".join(i for i, _ in m.items) or "no items"
            sub = f"Official mod · by {m.author or 'unknown'} · version {m.version} · items: {kinds}\n→ {self.places.data / 'mods' / m.id}"
            return self._card(m.name, sub, issues, False, self._install_card, notes)
        m = f.manifest
        assert isinstance(m, LoaderManifest)
        state = loader_state(self.places)
        build = game_build(self._log_path())
        issues = check_loader(f, build, state != "absent", loader_version(self.places), names,
                              loader_product(self.places))
        notes = []
        key = loader_folder(f)
        if key in versions:
            notes.append({"update": f"Update {versions[key]} → {m.version}", "same": "Same version, reinstall?",
                          "older": f"Older version! Installed: {versions[key]}, this: {m.version}"}[
                compare_version(m.version, versions[key])])
        target = (self.places.game / "mods" / loader_folder(f)) if self.places.game else "(game folder not found)"
        sub = f"Loader mod · version {m.version or '?'} · needs loader {m.loader or '?'}\n→ {target}"
        return self._card(m.name, sub, issues, state != "absent", self._install_card, notes)

    def _loader_bundle_card(self, f: Found) -> ReviewCard:
        ver = bundle_version(f.root)
        title = f"Dirt Town Mod Loader {ver}" if ver else f"Loader: {f.root.name}"
        if self.places.game is None:
            return self._card(title, "Third-party loader (version.dll)",
                              [Issue("error", "Dirt Town's install folder wasn't found.")], False, None)
        sub = f"Third-party loader (version.dll) · version {ver or '?'}\n→ {self.places.game}"
        notes = [LOADER_NOTE]
        if loader_state(self.places) != "absent":
            cur = loader_version(self.places)
            notes.append(f"Replaces your current loader{f' (v{cur})' if cur else ''}. It's backed up first, "
                         "so you can restore it from Backups.")
        return self._card(title, sub, [], False, self._install_loader_card, notes, "Install loader")

    def _install_loader_card(self, card: ReviewCard) -> None:
        f = self._found_of(card)
        if self._loader_busy():
            return
        q = f"Install the loader from {f.root.name} into {self.places.game}?"
        if loader_state(self.places) != "absent":
            cur = loader_version(self.places)
            q += f"\n\nYour current loader{f' (v{cur})' if cur else ''} is backed up first."
        if not self.ask("Install loader", q):
            return
        try:
            install_loader_files(f.root, self.places, self.game_running)
        except SwitchError as e:
            self.tell("Install failed", str(e))
            return
        self._remove_card(card)
        self.statusBar().showMessage("Loader installed. Restart Dirt Town to load it.", 15000)
        self.refresh()

    def _install_card(self, card: ReviewCard) -> None:
        f = self._found_of(card)
        if isinstance(f.manifest, LoaderManifest) and self._loader_busy():
            return
        try:
            if isinstance(f.manifest, OfficialManifest):
                install_official(f, self.places)
            else:
                install_loader(f, self.places)
        except (InstallError, OSError) as e:
            self.tell("Install failed", str(e))
            return
        self._remove_card(card)
        src = card.source
        info = self._sources.get(src)
        if info is not None:
            info["left"] -= 1
            if info["left"] <= 0 and info["inbox"] and src.exists():
                try:
                    move_to_backup(src, self.places.app, "inbox")
                except OSError:
                    pass
        hint = RELOAD_HINT if isinstance(f.manifest, OfficialManifest) else RESTART_HINT
        self.statusBar().showMessage(f"Installed {f.manifest.name}. {hint}", 15000)
        self.refresh()

    def _found_of(self, card: ReviewCard) -> Found:
        return card.found

    def _dismiss(self, card: ReviewCard) -> None:
        self._remove_card(card)
        self.refresh()

    def _remove_card(self, card: ReviewCard) -> None:
        if card in self.cards:
            self.cards.remove(card)
        card.setParent(None)
        card.deleteLater()

    def install_all(self) -> None:
        for c in [c for c in self.cards if c.clean and getattr(c, "found", None) is not None
                  and c.found.kind != "bundle"]:
            c.install()

    # ---------- inbox, log, switch, backups ----------
    def _poll_inbox(self, now: float | None = None) -> None:
        import time
        now = time.monotonic() if now is None else now
        ready = []
        for z in sorted(self.inbox_dir.glob("*.zip")):
            try:
                key = (z, z.stat().st_size)
            except OSError:
                continue
            if key in self._inbox_done:
                continue
            if inbox_ready(z, self._inbox_seen, now):
                self._inbox_done.add(key)
                ready.append(z)
        if ready:
            self.handle_drop(ready, from_inbox=True)

    def _poll_log(self) -> None:
        try:
            mt = self._log_path().stat().st_mtime
        except OSError:
            return
        if mt != self._log_mtime:
            self._log_mtime = mt
            self.refresh()

    def _toggle_loader(self) -> None:
        state = loader_state(self.places)
        if state == "absent":
            return
        turning_on = state == "off"
        try:
            set_loader(turning_on, self.places, self.game_running)
        except SwitchError as e:
            self.tell("Multiplayer-safe switch", str(e))
        else:
            self.tell("Multiplayer-safe switch",
                      ("Loader mods are ON. Joining players who don't have the same mods won't work."
                       if turning_on else
                       "Loader mods are OFF: the loader's files were moved aside (nothing deleted). "
                       "You can now join other players.") + "\nStart Dirt Town fresh (fully closed first).")
        self.refresh()

    def _open_inbox(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.inbox_dir)))

    def _open_log(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._log_path())))

    def _show_backups(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Backups")
        v = QVBoxLayout(dlg)
        v.addWidget(QLabel("Everything DT Mod Loader replaced or uninstalled. Restore puts it back where it was."))
        lst = QListWidget()
        items = list_backups(self.places)
        for b in items:
            lst.addItem(f"{b.parent.name}  ·  {b.name}")
        v.addWidget(lst)
        row = QHBoxLayout()
        row.addStretch(1)
        open_b = QPushButton("Open backups folder")
        open_b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.places.app / "backups"))))
        row.addWidget(open_b)
        rb = QPushButton("Restore")
        rb.setObjectName("primary")

        def do_restore():
            i = lst.currentRow()
            if 0 <= i < len(items):
                self._guarded(lambda: restore(items[i], self.places))
                dlg.accept()
        rb.clicked.connect(do_restore)
        row.addWidget(rb)
        v.addLayout(row)
        dlg.resize(620, 400)
        dlg.exec()
