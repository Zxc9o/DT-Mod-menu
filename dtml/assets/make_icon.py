import math, sys, random
import cairocffi as cairo
from PIL import Image

AMBER = (0xF5/255, 0xBC/255, 0x0A/255)
AMBER_HI = (0xFF/255, 0xD4/255, 0x45/255)
AMBER_D = (0xC9/255, 0x92/255, 0x00/255)
AMBER_DD = (0x8F/255, 0x67/255, 0x00/255)
STEEL = (0xE2/255, 0xE4/255, 0xE8/255)
STEEL_D = (0x8E/255, 0x92/255, 0x99/255)
PIN = (0x24/255, 0x27/255, 0x2D/255)
BG = (0x1F/255, 0x22/255, 0x28/255)
BG2 = (0x2C/255, 0x30/255, 0x37/255)
DIRT1 = (0xA8/255, 0x70/255, 0x36/255)
DIRT2 = (0x7A/255, 0x4E/255, 0x24/255)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi)
    c.close_path()


def poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()


def bar(c, a, b, w, col):
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(w); c.set_source_rgb(*col)
    c.move_to(*a); c.line_to(*b); c.stroke()


def pin(c, p, r):
    c.arc(p[0], p[1], r, 0, 2*math.pi); c.set_source_rgb(*PIN); c.fill()
    c.arc(p[0], p[1], r*0.45, 0, 2*math.pi); c.set_source_rgb(*STEEL_D); c.fill()


LIP = (44, 138)          # cutting edge
P1 = (170, 122)          # stick-to-bucket pin
P2 = (196, 148)          # link-to-bucket pin
P3 = (226, 112)          # link joint, where the cylinder rod pushes
P4 = (200, 80)           # guide link on the stick


def draw(n, simple=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
    c = cairo.Context(s); c.scale(n/256, n/256)
    rrect(c, 8, 8, 240, 240, 52)
    g = cairo.LinearGradient(0, 8, 0, 248); g.add_color_stop_rgb(0, *BG2); g.add_color_stop_rgb(1, *BG)
    c.set_source(g); c.fill()
    c.save(); rrect(c, 8, 8, 240, 240, 52); c.clip()
    c.translate(4, -8)

    # falling dirt: three streams, the left one off the lip
    rnd = random.Random(11)
    streams = ((58, 160, 7), (118, 214, 4), (190, 206, 5)) if not simple else ((62, 170, 3), (150, 222, 2))
    for cx, y, k in streams:
        for i in range(k):
            r = rnd.uniform(3.0, 6.5) if not simple else rnd.uniform(7, 9)
            c.arc(cx + rnd.uniform(-8, 8), y, r, 0, 2*math.pi)
            c.set_source_rgb(*(DIRT1 if i % 2 else DIRT2)); c.fill()
            if not simple and i % 2:
                c.arc(cx + rnd.uniform(-14, 14), y + rnd.uniform(-5, 5), 2.0, 0, 2*math.pi); c.fill()
            y += rnd.uniform(11, 16) if not simple else 24

    # stick (arm) coming down from the top right to the bucket pin
    poly(c, [(206, -8), (262, -8), (262, 30), (190, 132), (160, 124), (158, 108)])
    c.set_source_rgb(*AMBER_D); c.fill()
    if not simple:
        poly(c, [(206, -8), (222, -8), (170, 108), (158, 108)]); c.set_source_rgb(*AMBER); c.fill()
        # bucket cylinder rod + linkage
        bar(c, (268, 44), P3, 9, STEEL_D)
        bar(c, P4, P3, 12, AMBER_DD)
        bar(c, P3, P2, 12, AMBER_DD)

    # dirt heaped in the bucket
    c.move_to(58, 140)
    c.curve_to(58, 124, 66, 114, 78, 114)
    c.curve_to(80, 104, 92, 100, 100, 104)
    c.curve_to(104, 90, 122, 86, 130, 96)
    c.curve_to(140, 90, 152, 96, 154, 106)
    c.curve_to(164, 106, 172, 116, 170, 128)
    c.close_path(); c.set_source_rgb(*DIRT1); c.fill()
    if not simple:
        for (x, y, r) in ((90, 100, 5), (116, 88, 6), (144, 96, 5), (70, 116, 4)):
            c.arc(x, y, r, 0, 2*math.pi); c.set_source_rgb(*DIRT1); c.fill()
    if not simple:
        c.move_to(60, 140); c.curve_to(84, 118, 120, 116, 168, 126); c.line_to(170, 130); c.close_path()
        c.set_source_rgb(*DIRT2); c.fill()

    # bucket: open top, round belly, lip with a tooth on the left
    c.move_to(*LIP)
    c.line_to(176, 116)                                   # mouth line up to the ears
    c.curve_to(196, 112, 212, 130, 208, 154)              # top back / ears
    c.curve_to(206, 186, 188, 206, 160, 206)              # round back
    c.curve_to(112, 210, 62, 180, *LIP)                   # round floor up to the lip
    c.close_path()
    gg = cairo.LinearGradient(60, 120, 190, 220); gg.add_color_stop_rgb(0, *AMBER_HI); gg.add_color_stop_rgb(0.5, *AMBER); gg.add_color_stop_rgb(1, *AMBER_D)
    c.set_source(gg); c.fill()
    if not simple:   # rim plate along the mouth and a rib on the side
        c.set_line_cap(cairo.LINE_CAP_BUTT)
        c.set_line_width(9); c.set_source_rgb(*AMBER_D)
        c.move_to(50, 142); c.line_to(176, 121); c.stroke()

    # teeth on the lip
    if simple:
        c.set_source_rgb(*STEEL); poly(c, [(60, 128), (64, 148), (30, 128)]); c.fill()
    else:
        c.set_source_rgb(*STEEL); poly(c, [(56, 132), (60, 146), (32, 130)]); c.fill()
        c.set_source_rgb(*STEEL_D); poly(c, [(58, 140), (60, 146), (32, 130)]); c.fill()

    if not simple:
        pin(c, P1, 8); pin(c, P2, 7); pin(c, P3, 7); pin(c, P4, 6.5)
    c.restore()
    rrect(c, 8, 8, 240, 240, 52)
    c.set_source_rgba(*AMBER, 0.9); c.set_line_width(6 if not simple else 10); c.stroke()
    return s


tag = sys.argv[1] if len(sys.argv) > 1 else "arm1"
draw(512).write_to_png(f"{tag}_512.png")
imgs = []
for n in (16, 24, 32, 48, 64, 128, 256):
    p = f"{tag}_{n}.png"; draw(n, simple=n <= 32).write_to_png(p); imgs.append(Image.open(p).convert("RGBA"))
imgs[-1].save(f"{tag}.ico", sizes=[(i.width, i.height) for i in imgs], append_images=imgs[:-1])
sheet = Image.new("RGBA", (760, 360), (32, 32, 36, 255))
sheet.alpha_composite(Image.open(f"{tag}_512.png").resize((256, 256), Image.LANCZOS), (22, 22))
x = 300
for n in (128, 64, 48, 32, 24, 16):
    sheet.alpha_composite(Image.open(f"{tag}_{n}.png"), (x, 150 - n // 2)); x += n + 22
light = Image.new("RGBA", (760, 60), (235, 235, 235, 255)); x = 300
for n in (32, 24, 16):
    light.alpha_composite(Image.open(f"{tag}_{n}.png"), (x, 30 - n // 2)); x += n + 30
sheet.alpha_composite(light, (0, 300))
sheet.convert("RGB").save(f"{tag}_preview.png")
print("ok")
