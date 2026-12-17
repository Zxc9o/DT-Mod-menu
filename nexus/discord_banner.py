import math, random
import cairocffi as cairo
from PIL import Image, ImageFilter

W, H = 1840, 420
ORANGE = (0xF2/255, 0x6B/255, 0x1D/255)
AMBER = (0xF5/255, 0xBC/255, 0x0A/255)
CREAM = (0xEE/255, 0xE6/255, 0xD8/255)
GREY = (0.62, 0.64, 0.66)
BG = (0x16/255, 0x16/255, 0x17/255)


def font(c, size, family="Inter Display", bold=True):
    c.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def cond_text(c, s, x, y, size, col, sx=0.74, family="Inter Display ExtraBold", track=0.0):
    """Condensed look: draw with a horizontal squeeze. Returns advance width."""
    c.save(); c.translate(x, y); c.scale(sx, 1)
    font(c, size, family)
    c.set_source_rgb(*col)
    xx = 0
    for ch in s:
        c.move_to(xx, 0); c.show_text(ch)
        xx += c.text_extents(ch)[4] + track
    c.restore()
    return xx * sx


def width(c, s, size, sx=0.74, family="Inter Display ExtraBold", track=0.0):
    font(c, size, family); return sum(c.text_extents(ch)[4] + track for ch in s) * sx


s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
c.set_source_rgb(*BG); c.paint()

# right side: dark scene with the arm-and-bucket art and a warm glow
glow = cairo.RadialGradient(1520, 210, 0, 1520, 210, 520)
glow.add_color_stop_rgba(0, *AMBER, 0.22); glow.add_color_stop_rgba(1, *AMBER, 0)
c.set_source(glow); c.paint()
img = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1).copy()

art = Image.open("/home/claude/icon/arm3_512.png").convert("RGBA")
# cut the art out of its tile: keep only the inner square, fade it into the banner
inner = art.crop((24, 24, 488, 488)).resize((600, 600), Image.LANCZOS)
mask = Image.new("L", inner.size, 0)
from PIL import ImageDraw
ImageDraw.Draw(mask).rectangle((60, 40, 600, 560), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(45))
inner.putalpha(Image.eval(mask, lambda v: v))
img.alpha_composite(inner, (1300, -70))

# hard edge between the text panel and the art: dark gradient from the left
panel = Image.new("RGBA", (W, H), (0, 0, 0, 0))
pd = ImageDraw.Draw(panel)
for x in range(0, 1400):
    a = 255 if x < 1080 else max(0, int(255 * (1 - (x - 1080) / 320)))
    pd.line([(x, 0), (x, H)], fill=(0x16, 0x16, 0x17, a))
img.alpha_composite(panel)

s2 = cairo.ImageSurface.create_for_data(bytearray(img.tobytes("raw", "BGRA")), cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(s2)

# --- Zxc9o | LABS wordmark (crosshair O) ---
x0, y0 = 70, 92
wx = cond_text(c, "ZXC9", x0, y0, 66, CREAM, sx=0.9, track=6)
cx, cy, r = x0 + wx + 36, y0 - 24, 24
c.new_path(); c.set_source_rgb(*ORANGE); c.set_line_width(7); c.arc(cx, cy, r, 0, 2*math.pi); c.stroke()
c.set_line_width(4)
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
    c.move_to(cx + dx*(r-14), cy + dy*(r-14)); c.line_to(cx + dx*(r+9), cy + dy*(r+9)); c.stroke()
c.new_path(); c.arc(cx, cy, 4, 0, 2*math.pi); c.fill()
lx = cx + r + 24
c.set_source_rgb(*ORANGE); c.set_line_width(3); c.move_to(lx, y0 - 52); c.line_to(lx, y0 + 4); c.stroke()
cond_text(c, "LABS", lx + 20, y0 - 10, 30, ORANGE, sx=1.0, family="Inter", track=8)

# --- headline ---
cond_text(c, "JOIN THE DISCORD", 64, 240, 140, CREAM, sx=0.74)

# --- sub line ---
font(c, 36, "Inter", True)
x = 70; y = 300
parts = [("DT Mod Loader", ORANGE, True), (" help", CREAM, False), ("  •  ", GREY, False), ("Bug reports", CREAM, False),
         ("  •  ", GREY, False), ("Update news", CREAM, False), ("  •  ", GREY, False), ("Dirt Town mods", CREAM, False)]
for t, col, b in parts:
    font(c, 36, "Inter", b); c.set_source_rgb(*col); c.move_to(x, y); c.show_text(t); x += c.text_extents(t)[4]

# --- invite button ---
label = "discord.gg/Y2XetJCvpV"
bw = width(c, label, 46, sx=0.86, family="Inter Display ExtraBold") + 64
bx, by, bh = 70, 330, 66
c.new_sub_path(); rr = 10
c.arc(bx+bw-rr, by+rr, rr, -math.pi/2, 0); c.arc(bx+bw-rr, by+bh-rr, rr, 0, math.pi/2)
c.arc(bx+rr, by+bh-rr, rr, math.pi/2, math.pi); c.arc(bx+rr, by+rr, rr, math.pi, 1.5*math.pi); c.close_path()
c.set_source_rgb(*ORANGE); c.fill()
cond_text(c, label, bx + 32, by + 49, 46, (0.1, 0.07, 0.05), sx=0.86)

# orange rule along the bottom
c.set_source_rgb(*ORANGE); c.rectangle(0, H - 6, W, 6); c.fill()

out = Image.frombuffer("RGBA", (W, H), bytes(s2.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
out.save("out/discord_banner_1840x420.png")
print("ok")
