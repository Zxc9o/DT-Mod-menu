import os, shutil, sys
os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, "/home/claude/dt-mod-loader"); sys.path.insert(0, "/home/claude/dt-mod-loader/tests")
from pathlib import Path
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QLabel
from conftest import make_loader, write
app = QApplication([])
app.setFont(QFont("Inter", 10))
from dtml.gui import style
style.DARK = style.DARK.replace("'Segoe UI', sans-serif", "'Inter', sans-serif")
import dtml.gui.main_window as mw
mw.DARK = style.DARK
from dtml.gui.main_window import MainWindow
from dtml.paths import Places

base = Path("/tmp/nx"); shutil.rmtree(base, ignore_errors=True)
p = Places(data=base/"Dirt Town"/"1234567890", game=base/"game", app=base/"app")
for d in (p.data/"mods", p.game/"mods", p.app): d.mkdir(parents=True)
(p.game/"dirttown.exe").write_text(""); (p.game/"version.dll").write_text("x")
WIN_DATA = r"C:\Users\You\AppData\Roaming\Dirt Town\1234567890"
WIN_GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Dirt Town"


def official(root, mid, name, author, version, item_file=None):
    d = root / mid; f = item_file or f"{mid}.toml"
    write(d/"mod.toml", f'format = 2\nid = "{mid}"\nname = "{name}"\nauthor = "{author}"\nversion = {version}\n\n[[item]]\nid = "{mid}"\nfile = "{f}"\n')
    write(d/f, f'name = "{name}"\n[model]\nfile = "{mid}.mesh"\n'); write(d/f"{mid}.mesh", "mesh")
    return d

mods = [("volvo_a60h", "Volvo A60H", "Zxc9o", 1), ("volvo_fh_tipper", "Volvo FH 6x4 Tipper", "Zxc9o", 1),
        ("yellow_loader", "Volvo L350H", "Zxc9o", 110), ("crawler_dozer", "Crawler dozer", "Dirt Town", 1),
        ("flatbed_truck", "Flatbed truck", "Dirt Town", 1), ("example_grader", "Example Grader", "SomeModder", 3)]
for m in mods: official(p.data/"mods", *m)
log = ["data: packed", "Dirt Town 0.2.0 (25c710534b58), data"]
for mid, _, _, v in mods[:4]: log.append(f"mod: loaded '{mid}' {v} from C:/x/mods\\{mid}")
log.append("mod: refused C:/x/mods\\example_grader: example_grader.toml: unknown key 'colour' in [[body]] 'frame'")
(p.data.parent/"dirttown.log").write_text("\n".join(log) + "\n")
make_loader(p.game/"mods"/"quarry_valley", name="Quarry Valley (map)", loader="4.0.1", version="1.2.0", with_site="quarry_valley")
d = make_loader(p.game/"mods"/"site_tools", name="Site Tools", loader="4.0.1", version="0.9.1", with_dll=True)
(d/"mod.toml").write_text((d/"mod.toml").read_text() + 'author = "SomeModder"\n')

def fix_paths(w):
    for c in w.cards:
        for lab in c.findChildren(QLabel):
            t = lab.text()
            if "→" in t:
                t = t.replace(str(p.data), WIN_DATA).replace(str(p.game), WIN_GAME)
                head, _, tail = t.partition("→"); lab.setText(head + "→" + tail.replace("/", "\\"))

def shot(w, name, size=(1280, 800)):
    w.resize(*size); w.show(); app.processEvents(); w.refresh(); fix_paths(w); app.processEvents()
    w.grab().save(f"/home/claude/nexus/shots/{name}.png")

def win(): return MainWindow(p, game_running=lambda: False, ask=lambda *a: True, tell=lambda *a: None, choose_files=lambda: [])

# 1: installed list, official tab
w = win(); shot(w, "list", (1280, 620)); w.close()

# 2: review cards
drop = base/"drop"
official(drop/"Wheel_Loader_v1-123-1"/"wheel_loader_pack", "wheel_loader", "Wheel loader", "Dirt Town", 1)
official(drop/"a60h_update", "volvo_a60h", "Volvo A60H", "Zxc9o", 2)
make_loader(drop/"ridge"/"mods"/"pine_ridge", name="Pine Ridge (map)", loader="4.0.1", version="2.0.0", game=["9b728dc85f75"], with_site="pine_ridge")
w = win(); w.handle_drop([drop/"Wheel_Loader_v1-123-1", drop/"ridge", drop/"a60h_update"]); shot(w, "review", (1280, 860)); w.close()

# 3: loader tab + switch
w = win(); w.tabs.setCurrentIndex(1); shot(w, "loader", (1280, 620)); w.close()
print("ok")
