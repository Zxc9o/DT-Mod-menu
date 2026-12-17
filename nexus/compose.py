import math
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
AMBER = (0xF2/255, 0xB7/255, 0x05/255)
WHITE = (0.94, 0.94, 0.95)
GREY = (0.62, 0.65, 0.69)
BG1, BG2 = (0x1B/255, 0x1D/255, 0x22/255), (0x12/255, 0x14/255, 0x18/255)
PANEL = (0x22/255, 0x25/255, 0x2B/255)
GREEN = (0x3F/255, 0xB9/255, 0x50/255)
ICON = Image.open("/home/claude/icon/arm3_512.png").convert("RGBA")


def ctx(w=W, h=H):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, w, h); g.add_color_stop_rgb(0, *BG1); g.add_color_stop_rgb(1, *BG2)
    c.set_source(g); c.paint()
    # soft amber glow, top right
    r = cairo.RadialGradient(w*0.86, h*0.1, 0, w*0.86, h*0.1, w*0.55)
    r.add_color_stop_rgba(0, *AMBER, 0.13); r.add_color_stop_rgba(1, *AMBER, 0)
    c.set_source(r); c.paint()
    return s, c


def stripes(c, w, h, band=22):
    """Hazard stripe along the bottom edge."""
    c.save(); c.rectangle(0, h-band, w, band); c.clip()
    c.set_source_rgb(*AMBER); c.paint()
    c.set_source_rgb(0.08, 0.09, 0.1)
    x = -band*2
    while x < w + band*2:
        c.move_to(x, h); c.line_to(x+band, h-band); c.line_to(x+band*2, h-band); c.line_to(x+band, h); c.close_path(); c.fill()
        x += band*2
    c.restore()


def text(c, s, x, y, size, col=WHITE, family="Inter", bold=False, alpha=1.0):
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); c.set_source_rgba(*col, alpha); c.move_to(x, y); c.show_text(s)
    return c.text_extents(s)[4]


def twidth(c, s, size, family="Inter", bold=False):
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); return c.text_extents(s)[4]


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()


def pill(c, s, x, y, size=30, col=AMBER, fill=False):
    w = twidth(c, s, size, bold=True) + size*1.5; h = size*1.9
    rrect(c, x, y, w, h, h/2)
    if fill:
        c.set_source_rgb(*col); c.fill(); text(c, s, x+size*0.75, y+h*0.67, size, (0.08, 0.09, 0.1), bold=True)
    else:
        c.set_source_rgba(*col, 0.14); c.fill_preserve(); c.set_source_rgba(*col, 0.9); c.set_line_width(2.5); c.stroke()
        text(c, s, x+size*0.75, y+h*0.67, size, col, bold=True)
    return w


def to_pil(s):
    return Image.frombuffer("RGBA", (s.get_width(), s.get_height()), bytes(s.get_data()), "raw", "BGRA", 0, 1).copy()


def window(shot, width, title="DT Mod Loader 0.1.0 — Zxc9o"):
    """Wrap a screenshot in a title bar with rounded corners; returns RGBA."""
    k = width / shot.width
    body = shot.resize((width, round(shot.height*k)), Image.LANCZOS).convert("RGBA")
    bar = 46
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, bar); c = cairo.Context(s)
    c.set_source_rgb(0x1E/255, 0x20/255, 0x25/255); c.paint()
    ic = ICON.resize((26, 26), Image.LANCZOS)
    text(c, title, 54, 30, 19, GREY)
    c.set_source_rgb(*GREY); c.set_line_width(1.6)
    x0 = width - 150
    c.move_to(x0, 24); c.line_to(x0+14, 24); c.stroke()                      # minimise
    c.rectangle(x0+50, 17, 13, 13); c.stroke()                               # maximise
    c.move_to(x0+100, 17); c.line_to(x0+113, 30); c.move_to(x0+113, 17); c.line_to(x0+100, 30); c.stroke()  # close
    top = to_pil(s); top.alpha_composite(ic, (16, 10))
    full = Image.new("RGBA", (width, bar + body.height)); full.paste(top, (0, 0)); full.paste(body, (0, bar))
    mask = Image.new("L", full.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, full.width-1, full.height-1), 16, fill=255)
    full.putalpha(mask)
    return full


def place(canvas, img, x, y):
    """Paste with a soft drop shadow."""
    pad = 80
    sh = Image.new("RGBA", (img.width + pad*2, img.height + pad*2), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 170), (pad, pad + 16), img.split()[3])
    small = sh.resize((sh.width//4, sh.height//4)).filter(ImageFilter.GaussianBlur(9)).resize(sh.size)
    canvas.alpha_composite(small, (x - pad, y - pad)) if x - pad >= 0 and y - pad >= 0 else canvas.paste(small, (x - pad, y - pad), small)
    canvas.paste(img, (x, y), img)
    # thin outline
    d = ImageDraw.Draw(canvas); d.rounded_rectangle((x, y, x+img.width-1, y+img.height-1), 16, outline=(70, 74, 84, 255), width=2)


def ring(shot, box, pad=8):
    im = shot.convert("RGBA"); d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0-pad, y0-pad, x1+pad, y1+pad), 12, outline=(255, 214, 69, 255), width=3)
    return im


def heading(c, kicker, title, sub, x=110, y=120):
    text(c, kicker, x, y, 30, AMBER, bold=True)
    text(c, title, x, y+92, 78, WHITE, family="Inter Display ExtraBold", bold=True)
    text(c, sub, x, y+150, 31, GREY)


review = Image.open("shots/review.png"); lst = Image.open("shots/list.png"); loader = Image.open("shots/loader.png")

# ---------- 01 cover ----------
s, c = ctx(); stripes(c, W, H)
text(c, "DT Mod Loader", 106, 500, 122, WHITE, family="Inter Display ExtraBold", bold=True)
text(c, "Mod installer for Dirt Town", 110, 566, 46, AMBER, bold=True)
text(c, "Drop your mod zips in. It checks them and puts", 110, 648, 34, GREY)
text(c, "every file where the game looks for it.", 110, 694, 34, GREY)
x = 110
for p in ("Machines & trailers", "Maps & loader mods"):
    x += pill(c, p, x, 760, 28) + 18
pill(c, "Multiplayer-safe switch", 110, 832, 28, GREEN)
text(c, "by Zxc9o   ·   v0.1.0   ·   Windows", 110, 990, 28, GREY)
im = to_pil(s)
im.alpha_composite(ICON.resize((230, 230), Image.LANCZOS), (104, 120))
win = window(review.crop((0, 0, 1280, 700)), 1120)
place(im, win, 1010, 190)
im.convert("RGB").save("out/01_cover_1920x1080.png")

# ---------- 02 drop & check ----------
s, c = ctx(); stripes(c, W, H)
heading(c, "DROP & CHECK", "Drop a zip. See what's in it before it installs.",
        "Every mod is unpacked, checked and shown with where it will go. Nothing is copied until you press Install.")
im = to_pil(s); place(im, window(review.crop((0, 0, 1280, 440)), 1640), 140, 360)
im.convert("RGB").save("out/02_drop_and_check_1920x1080.png")

# ---------- 03 installed list ----------
s, c = ctx(); stripes(c, W, H)
heading(c, "ONE LIST", "See what loaded, and why the rest was refused.",
        "Load results are read from the game's own log. Turn mods off, uninstall them, or restore them from Backups.")
top = lst.crop((0, 0, 1280, 120)); rows = lst.crop((0, 336, 1280, 620))
merged = Image.new("RGB", (1280, 404)); merged.paste(top, (0, 0)); merged.paste(rows, (0, 120))
im = to_pil(s); place(im, window(merged, 1640), 140, 360)
im.convert("RGB").save("out/03_installed_list_1920x1080.png")

# ---------- 04 multiplayer switch ----------
s, c = ctx(); stripes(c, W, H)
heading(c, "MULTIPLAYER-SAFE SWITCH", "One click before you join friends.",
        "Joins fail while the third-party loader is on. The switch moves it aside and back. Nothing is deleted.")
top = ring(loader.crop((0, 0, 1280, 120)), (632, 9, 995, 39)).convert("RGB"); rows = loader.crop((0, 336, 1280, 620))
merged = Image.new("RGB", (1280, 404)); merged.paste(top, (0, 0)); merged.paste(rows, (0, 120))
im = to_pil(s); place(im, window(merged, 1640), 140, 360)
im.convert("RGB").save("out/04_multiplayer_switch_1920x1080.png")

# ---------- 05 how it sorts ----------
s, c = ctx(); stripes(c, W, H)
heading(c, "HOW IT SORTS", "Two kinds of mods. Two folders. Sorted for you.",
        "The app reads each mod's mod.toml and sends it to the right place, with the folder shape the game expects.")


def box(x, y, w, h, title, lines, col=AMBER, tag=None):
    rrect(c, x, y, w, h, 22); c.set_source_rgb(*PANEL); c.fill_preserve()
    c.set_source_rgba(*col, 0.85); c.set_line_width(3); c.stroke()
    text(c, title, x+34, y+62, 40, WHITE, bold=True)
    for i, (ln, mono) in enumerate(lines):
        text(c, ln, x+34, y+112+i*42, 27, GREY, family="DejaVu Sans Mono" if mono else "Inter")
    if tag:
        pill(c, tag, x+34, y+h-80, 24, col)


def arrow(x0, y0, x1, y1, col=AMBER):
    c.set_source_rgba(*col, 0.95); c.set_line_width(7); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.curve_to((x0+x1)/2, y0, (x0+x1)/2, y1, x1-14, y1); c.stroke()
    c.move_to(x1, y1); c.line_to(x1-26, y1-15); c.line_to(x1-26, y1+15); c.close_path(); c.fill()


box(110, 520, 400, 230, "Your download", [("A .zip from Nexus,", False), ("or an unpacked folder", False)], GREY)
rrect(c, 640, 470, 400, 330, 22); c.set_source_rgb(*PANEL); c.fill_preserve(); c.set_source_rgba(*AMBER, 0.85); c.set_line_width(3); c.stroke()
text(c, "DT Mod Loader", 674+150, 560, 0.1)
tw = twidth(c, "DT Mod Loader", 38, bold=True); text(c, "DT Mod Loader", 840 - tw/2, 690, 38, WHITE, bold=True)
tw = twidth(c, "unpacks · checks · sorts", 26); text(c, "unpacks · checks · sorts", 840 - tw/2, 740, 26, GREY)
box(1180, 340, 630, 290, "Official mods", [("machines, trailers, attachments", False), (r"%APPDATA%\Dirt Town\<id>\mods", True)], GREEN, "Multiplayer safe")
box(1180, 680, 630, 290, "Loader mods", [("maps and DLL tools", False), (r"...\common\Dirt Town\mods", True)], AMBER, "Needs the third-party loader")
arrow(510, 635, 640, 635, GREY); arrow(1040, 600, 1180, 485, GREEN); arrow(1040, 670, 1180, 825, AMBER)
im = to_pil(s); im.alpha_composite(ICON.resize((150, 150), Image.LANCZOS), (765, 495))
im.convert("RGB").save("out/05_how_it_sorts_1920x1080.png")

# ---------- header banner ----------
bw, bh = 1920, 480
s, c = ctx(bw, bh); stripes(c, bw, bh, 18)
text(c, "DT Mod Loader", 430, 232, 124, WHITE, family="Inter Display ExtraBold", bold=True)
text(c, "Mod installer for Dirt Town", 436, 300, 46, AMBER, bold=True)
text(c, "Drop it in. It goes where it belongs.", 436, 362, 34, GREY)
text(c, "by Zxc9o", 1700, 420, 28, GREY)
im = to_pil(s); im.alpha_composite(ICON.resize((300, 300), Image.LANCZOS), (90, 78))
im.convert("RGB").save("out/banner_header_1920x480.png")
print("ok")
