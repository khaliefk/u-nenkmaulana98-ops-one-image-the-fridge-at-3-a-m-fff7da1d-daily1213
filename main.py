#!/usr/bin/env python3
"""The Fridge at 3 A.M. -- the milk carton's secret gym session.

One 1024x1024 PNG, drawn with a small scanline rasterizer (2x supersampled)
and a hand-rolled PNG encoder. Standard library only.

The joke, readable at thumbnail size: in the dark fridge, under the one
warm bulb, a huge milk carton in a red headband is straining to hold a
barbell overhead while a cheese wedge and a pickle cheer it on. The wall
clock says exactly 3:00.
"""
import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2                      # supersample factor
W = SIZE * SS


def rgb(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# palette
INK = rgb("#0a1626")        # outlines / deepest shadow
WALL_TOP = rgb("#0d2440")
WALL_BOT = rgb("#173d5e")
WALL_SIDE = rgb("#102f4c")
CONE = rgb("#1e4f6e")       # bulb light cone, outer
CONE_IN = rgb("#2a6284")    # bulb light cone, inner
SHELF_TOP = rgb("#a8c2d2")
SHELF_FACE = rgb("#5d7f94")
STEEL = rgb("#33536e")
CREAM = rgb("#fff6e3")      # milk carton
CREAM_SHADE = rgb("#f0dfbc")
LABEL = rgb("#1f7fd1")
LABEL_DARK = rgb("#1663a8")
RED = rgb("#e23b3b")
RED_DARK = rgb("#b32727")
PLATE = rgb("#1c2733")
PLATE_RIM = rgb("#3d5266")
SKIN = rgb("#ffd9a8")       # arms / legs
CHEESE = rgb("#ffc93c")
CHEESE_DARK = rgb("#e8a91c")
PICKLE = rgb("#4caf50")
PICKLE_DARK = rgb("#2e7d32")
PINK = rgb("#ffb3a7")
SWEAT = rgb("#7fd4ff")
BULB = rgb("#ffe9a8")
CLOCK_FACE = rgb("#fdfdf5")


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= W:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        row = y * W * 3
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x * SS, (x + w) * SS - 1, color)

    def rrect(self, x, y, w, h, r, color):
        for yy in range(int(y * SS), int((y + h) * SS)):
            v = yy / SS
            if v < y + r:
                dy = (y + r) - v
            elif v > y + h - r:
                dy = v - (y + h - r)
            else:
                dy = 0
            inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
            self.span(yy, (x + inset) * SS, (x + w - inset) * SS - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            v = (yy / SS - cy) / ry
            if abs(v) > 1:
                continue
            dx = rx * math.sqrt(1 - v * v)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            v = yy / SS
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= v < y2) or (y2 <= v < y1):
                    xs.append(x1 + (v - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i] * SS, xs[i + 1] * SS, color)

    def line(self, p1, p2, width, color):
        (x1, y1), (x2, y2) = p1, p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, color)

    def outline_poly(self, pts, width, color):
        self.polyline(pts + [pts[0]], width, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) / 6))
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
                cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
               for i in range(steps + 1)]
        self.polyline(pts, width, color)


def limb(c, pts, width, color=SKIN):
    """A limb with a dark outline: fat ink line under a thinner skin line."""
    c.polyline(pts, width + 13, INK)
    c.polyline(pts, width, color)


def drop(c, cx, cy, s, color=SWEAT):
    """A teardrop: triangle tip over a round belly, ink outline behind."""
    for scale, col in ((1.22, INK), (1.0, color)):
        c.poly([(cx, cy - 30 * s * scale),
                (cx - 17 * s * scale, cy + 12 * s * scale),
                (cx + 17 * s * scale, cy + 12 * s * scale)], col)
        c.circle(cx, cy + 10 * s * scale, 18 * s * scale, col)


def draw():
    c = Canvas()

    # ---- fridge interior: back wall gradient, side walls, door frame
    for yy in range(W):
        t = yy / W
        col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        c.span(yy, 0, W - 1, col)
    c.poly([(0, 0), (120, 90), (120, 880), (0, 1024)], WALL_SIDE)
    c.poly([(1024, 0), (904, 90), (904, 880), (1024, 1024)], WALL_SIDE)
    # vent slits, upper left of the back wall
    for i in range(4):
        c.rrect(150, 120 + i * 26, 92, 11, 5, STEEL)

    # ---- the bulb and its cone of light
    c.poly([(512, 86), (150, 880), (874, 880)], CONE)
    c.poly([(512, 86), (265, 880), (759, 880)], CONE_IN)
    c.line((512, 0), (512, 52), 9, INK)
    c.circle(512, 82, 46, rgb("#8a6a2f"))
    c.circle(512, 82, 38, BULB)
    c.circle(498, 68, 13, rgb("#fffbe8"))

    # ---- wall clock, exactly 3:00 (upper right, clear of the barbell)
    c.circle(858, 152, 78, INK)
    c.circle(858, 152, 69, CLOCK_FACE)
    for ang in (0, 90, 180, 270):
        a = math.radians(ang)
        c.circle(858 + 54 * math.cos(a), 152 + 54 * math.sin(a), 6, INK)
    c.line((858, 152), (858, 104), 13, INK)          # minute hand: 12
    c.line((858, 152), (902, 152), 15, RED)          # hour hand: 3
    c.circle(858, 152, 9, INK)

    # ---- door bins with sauce bottles on both side walls (fridge cue)
    for bx, bottles in ((44, ((56, RED), (104, CHEESE))),
                        (868, ((880, CREAM), (928, rgb("#9b5de5"))))):
        c.rrect(bx, 440, 112, 268, 18, rgb("#1a4266"))
        for ox, col in bottles:
            c.poly([(ox, 682), (ox, 572), (ox + 11, 542), (ox + 29, 542),
                    (ox + 40, 572), (ox + 40, 682)], col)
            c.rect(ox + 4, 606, 32, 40, CREAM)       # bottle label
            c.rrect(ox + 11, 510, 18, 34, 4, INK)    # cap
        c.rrect(bx, 652, 112, 56, 14, STEEL)
        c.rrect(bx + 9, 663, 94, 13, 6, SHELF_TOP)

    # ---- floor shelf the lifters stand on
    c.rect(0, 862, 1024, 162, SHELF_FACE)
    c.rect(0, 862, 1024, 20, SHELF_TOP)
    c.rect(0, 882, 1024, 7, STEEL)
    c.ellipse(512, 884, 265, 30, rgb("#47687e"))     # hero shadow

    # ================= the milk carton, mid-lift =================
    # legs first (behind the carton): squat, knees out, red sneakers
    limb(c, [(440, 770), (372, 828), (388, 872)], 40)
    limb(c, [(584, 770), (652, 828), (636, 872)], 40)
    for fx, flip in ((388, -1), (636, 1)):
        c.rrect(fx - 62, 852, 124, 42, 20, INK)
        c.rrect(fx - 56, 846, 112, 40, 18, RED)
        c.rect(fx - 56, 874, 112, 12, CREAM)

    # arms up to the bar (behind the carton shoulders, hands over the bar)
    limb(c, [(392, 540), (330, 420), (318, 300)], 42)
    limb(c, [(632, 540), (694, 420), (706, 300)], 42)

    # barbell: bar, then big plates both ends
    c.line((168, 292), (856, 292), 22, INK)
    c.line((168, 292), (856, 292), 13, rgb("#8fa8ba"))
    for px in (196, 252, 730, 786):
        big = px in (196, 786)
        h = 222 if big else 172
        wdt = 58 if big else 50
        c.rrect(px - wdt / 2, 292 - h / 2, wdt, h, 26, INK)
        if big:
            # a whole cheese wheel for a weight: rind out, holes in
            c.rrect(px - wdt / 2 + 6, 292 - h / 2 + 6, wdt - 12, h - 12,
                    21, CHEESE)
            outer = px - wdt / 2 + 6 if px < 512 else px + wdt / 2 - 18
            c.rect(outer, 292 - h / 2 + 16, 12, h - 32, rgb("#e07b2a"))
            for hy, hr in ((228, 11), (262, 8), (330, 12), (362, 8)):
                c.circle(px + (4 if px < 512 else -4), hy, hr, CHEESE_DARK)
        else:
            # a big jar lid for a weight: red gingham, ridged edge
            c.rrect(px - wdt / 2 + 6, 292 - h / 2 + 6, wdt - 12, h - 12,
                    19, RED)
            for ry in range(292 - h // 2 + 22, 292 + h // 2 - 14, 18):
                c.line((px - wdt / 2 + 11, ry), (px + wdt / 2 - 11, ry),
                       6, RED_DARK)
            for ry in range(292 - h // 2 + 31, 292 + h // 2 - 14, 36):
                c.circle(px, ry, 4, CREAM)
        c.circle(px, 292, 15, RED_DARK)              # hub
        c.circle(px, 292, 7, CREAM)
    # strain arcs beside the plates
    c.arc(196, 292, 138, 150, 215, 9, SWEAT)
    c.arc(828, 292, 138, -35, 30, 9, SWEAT)
    # hands gripping the bar
    for hx in (318, 706):
        c.circle(hx, 292, 30, INK)
        c.circle(hx, 292, 23, SKIN)
        for f in (-13, 0, 13):
            c.line((hx + f, 276), (hx + f, 300), 6, rgb("#d99a5b"))

    # carton body with ink outline, gable roof, side fold
    c.rrect(352, 438, 320, 352, 26, INK)
    c.rrect(362, 448, 300, 332, 20, CREAM)
    roof = [(362, 452), (436, 356), (588, 356), (662, 452)]
    c.poly(roof, CREAM_SHADE)
    c.outline_poly(roof, 11, INK)
    c.poly([(588, 356), (662, 452), (588, 452)], rgb("#e3cda0"))  # fold
    c.line((436, 356), (588, 356), 16, INK)                       # ridge
    c.line((588, 356), (588, 452), 8, rgb("#c9ab72"))

    # red headband across the top of the body, tails flying left
    c.poly([(366, 486), (300, 452), (282, 496), (360, 516)], RED_DARK)
    c.poly([(366, 512), (306, 512), (296, 552), (362, 540)], RED)
    c.rrect(356, 470, 312, 46, 14, INK)
    c.rrect(362, 476, 300, 34, 11, RED)
    c.circle(512, 493, 13, CREAM)

    # label band with a white drop
    c.rect(362, 668, 300, 112, LABEL)
    c.rect(362, 668, 300, 14, LABEL_DARK)
    c.poly([(362, 668), (662, 668), (662, 640), (560, 668), (450, 640),
            (362, 668)], LABEL)  # wavy top edge of the label
    drop(c, 512, 722, 1.15, CREAM)

    # face: squeezed-shut eyes, gritted teeth, blush, sweat
    c.polyline([(414, 566), (452, 588), (414, 610)], 15, INK)   # > eye
    c.polyline([(610, 566), (572, 588), (610, 610)], 15, INK)   # < eye
    c.rrect(462, 616, 100, 42, 12, INK)                          # mouth
    c.rrect(469, 622, 86, 30, 9, rgb("#ffffff"))
    for tx in (490, 512, 534):
        c.line((tx, 624), (tx, 650), 5, rgb("#b9c6d0"))
    c.line((471, 637), (553, 637), 5, rgb("#b9c6d0"))
    c.ellipse(404, 632, 30, 17, PINK)
    c.ellipse(620, 632, 30, 17, PINK)
    drop(c, 330, 470, 1.0)
    drop(c, 700, 452, 1.15)
    drop(c, 664, 540, 0.8)
    drop(c, 356, 566, 0.75)

    # ================= the cheering section =================
    # cheese wedge, left: arms up, shouting
    limb(c, [(150, 790), (104, 712)], 26, CHEESE_DARK)
    limb(c, [(238, 776), (282, 700)], 26, CHEESE_DARK)
    wedge = [(84, 862), (292, 862), (292, 716)]
    c.poly(wedge, CHEESE)
    c.outline_poly(wedge, 11, INK)
    c.line((112, 840), (270, 738), 16, rgb("#e07b2a"))  # rind
    for hx, hy, hr in ((150, 826, 17), (238, 842, 13), (252, 782, 11),
                       (118, 850, 9)):
        c.circle(hx, hy, hr, CHEESE_DARK)
    c.circle(206, 800, 8, INK)
    c.circle(244, 800, 8, INK)
    c.ellipse(225, 830, 17, 21, INK)                 # open cheer mouth
    c.ellipse(225, 840, 11, 9, RED)
    # coach's cap on the wedge's tall corner, whistle at its mouth
    c.ellipse(262, 722, 44, 22, INK)
    c.ellipse(262, 718, 38, 18, LABEL)
    c.rrect(214, 722, 62, 13, 6, LABEL_DARK)         # cap brim
    c.line((238, 812), (262, 838), 5, INK)           # whistle lanyard
    c.rrect(254, 834, 30, 16, 7, RED)                # whistle
    c.circle(268, 834, 8, RED_DARK)

    # pickle, right: arms up, grinning, bumps
    limb(c, [(778, 770), (724, 692)], 26, PICKLE_DARK)
    limb(c, [(856, 770), (906, 692)], 26, PICKLE_DARK)
    c.rrect(764, 632, 106, 232, 52, INK)
    c.rrect(773, 641, 88, 214, 44, PICKLE)
    c.line((800, 660), (800, 840), 10, rgb("#7ed491"))
    c.line((836, 660), (836, 840), 10, rgb("#7ed491"))
    for bx, by in ((792, 700), (838, 742), (800, 792), (842, 830),
                   (818, 676)):
        c.circle(bx, by, 7, PICKLE_DARK)
    c.circle(798, 706, 8, INK)
    c.circle(836, 706, 8, INK)
    c.arc(817, 724, 22, 15, 165, 9, INK)             # grin
    c.ellipse(782, 732, 13, 8, PINK)
    c.ellipse(852, 732, 13, 8, PINK)
    glass = rgb("#bfe3f2")
    c.polyline([(748, 776), (748, 856), (770, 878), (864, 878),
                (886, 856), (886, 776)], 13, glass)  # open jar it climbed out of
    c.line((736, 772), (898, 772), 20, glass)        # thick jar rim
    c.line((744, 792), (890, 792), 7, glass)         # rim shadow line
    c.rrect(784, 810, 66, 40, 8, CREAM)              # jar label
    c.ellipse(817, 830, 10, 15, PICKLE)              # pickle on the label
    c.ellipse(928, 868, 36, 13, INK)                 # its lid, tossed aside
    c.ellipse(928, 864, 32, 11, rgb("#d9a441"))

    # the audience: eggs in their carton, watching from the shelf below
    for ax in (172, 342, 512, 682, 852):
        c.ellipse(ax, 948, 66, 74, INK)
        c.ellipse(ax, 948, 58, 66, rgb("#fff8ec"))
        c.circle(ax - 20, 928, 7, INK)               # eyes looking up
        c.circle(ax + 20, 928, 7, INK)
        c.ellipse(ax, 950, 9, 11, INK)               # small wow mouth
    c.rrect(64, 962, 896, 44, 14, rgb("#c9a876"))    # carton front
    for ax in (172, 342, 512, 682, 852):
        c.arc(ax, 964, 58, 180, 360, 10, rgb("#a9855a"))  # carton cups
    c.rect(64, 962, 896, 10, rgb("#e2c491"))

    # fridge door frame over everything: bright liner, dark rubber gasket
    liner, gasket = rgb("#d9e7f0"), rgb("#274b63")
    c.rect(0, 0, 1024, 30, liner)
    c.rect(0, 994, 1024, 30, liner)
    c.rect(0, 0, 30, 1024, liner)
    c.rect(994, 0, 30, 1024, liner)
    c.rect(30, 30, 964, 9, gasket)
    c.rect(30, 985, 964, 9, gasket)
    c.rect(30, 30, 9, 964, gasket)
    c.rect(985, 30, 9, 964, gasket)
    for hy in (170, 780):                            # door hinges, right
        c.rrect(986, hy, 34, 64, 8, STEEL)
        c.circle(1003, hy + 32, 8, INK)

    return c


def encode_png(c):
    """Box-downsample 2x and encode a 1024x1024 RGB PNG."""
    src = c.buf
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        row = bytearray(SIZE * 3)
        for x in range(SIZE):
            i = x * 6
            o = x * 3
            row[o] = (src[r0 + i] + src[r0 + i + 3] +
                      src[r1 + i] + src[r1 + i + 3]) >> 2
            row[o + 1] = (src[r0 + i + 1] + src[r0 + i + 4] +
                          src[r1 + i + 1] + src[r1 + i + 4]) >> 2
            row[o + 2] = (src[r0 + i + 2] + src[r0 + i + 5] +
                          src[r1 + i + 2] + src[r1 + i + 5]) >> 2
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    data = encode_png(draw())
    with open(out, "wb") as fh:
        fh.write(data)
    print(f"wrote {out}: {len(data)} bytes, {SIZE}x{SIZE}")


if __name__ == "__main__":
    main()
