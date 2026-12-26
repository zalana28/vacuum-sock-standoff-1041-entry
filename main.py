#!/usr/bin/env python3
"""Wordless Standoff: Robot Vacuum vs. One Stubborn Sock.

Pure Python standard library. A tiny shape rasterizer draws the whole
scene into a supersampled pixel buffer, box-downsamples it for smooth
edges, and encodes a 1024x1024 PNG with zlib + struct. No text anywhere
in the picture. Fully deterministic: no randomness, no clock, no I/O
besides the output file.
"""

import math
import os
import struct
import zlib

OUT = 1024          # final image edge
SS = 2              # supersampling factor
W = OUT * SS        # internal buffer edge


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.buf = bytearray(W * W * 3)

    def px(self, x, y, color, alpha=1.0):
        if 0 <= x < W and 0 <= y < W:
            i = (y * W + x) * 3
            if alpha >= 1.0:
                self.buf[i:i + 3] = bytes(color)
            elif alpha > 0.0:
                r, g, b = color
                a = alpha
                ia = 1.0 - a
                self.buf[i] = int(r * a + self.buf[i] * ia)
                self.buf[i + 1] = int(g * a + self.buf[i + 1] * ia)
                self.buf[i + 2] = int(b * a + self.buf[i + 2] * ia)

    # -- filled axis-aligned rectangle (coords in 1024 space) --
    def rect(self, x0, y0, x1, y1, color, alpha=1.0):
        X0, Y0 = int(x0 * SS), int(y0 * SS)
        X1, Y1 = int(x1 * SS), int(y1 * SS)
        for y in range(max(0, Y0), min(W, Y1)):
            for x in range(max(0, X0), min(W, X1)):
                self.px(x, y, color, alpha)

    # -- filled ellipse --
    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        CX, CY, RX, RY = cx * SS, cy * SS, rx * SS, ry * SS
        y_lo, y_hi = int(CY - RY), int(CY + RY) + 1
        for y in range(max(0, y_lo), min(W, y_hi)):
            t = (y - CY) / RY
            if abs(t) >= 1.0:
                continue
            half = RX * math.sqrt(1.0 - t * t)
            x_lo, x_hi = int(CX - half), int(CX + half) + 1
            for x in range(max(0, x_lo), min(W, x_hi)):
                self.px(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    # -- filled polygon, scanline even-odd --
    def poly(self, pts, color, alpha=1.0):
        P = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in P]
        y_lo, y_hi = int(min(ys)), int(max(ys)) + 1
        n = len(P)
        for y in range(max(0, y_lo), min(W, y_hi)):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x0, y0 = P[i]
                x1, y1 = P[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                x_lo, x_hi = int(nodes[k]), int(nodes[k + 1]) + 1
                for x in range(max(0, x_lo), min(W, x_hi)):
                    self.px(x, y, color, alpha)

    # -- thick line segment with round caps --
    def line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        X0, Y0, X1, Y1 = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        R = width * SS / 2.0
        dx, dy = X1 - X0, Y1 - Y0
        seg2 = dx * dx + dy * dy or 1.0
        x_lo = int(min(X0, X1) - R - 1)
        x_hi = int(max(X0, X1) + R + 2)
        y_lo = int(min(Y0, Y1) - R - 1)
        y_hi = int(max(Y0, Y1) + R + 2)
        for y in range(max(0, y_lo), min(W, y_hi)):
            for x in range(max(0, x_lo), min(W, x_hi)):
                t = ((x - X0) * dx + (y - Y0) * dy) / seg2
                t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                qx, qy = X0 + t * dx, Y0 + t * dy
                if (x - qx) ** 2 + (y - qy) ** 2 <= R * R:
                    self.px(x, y, color, alpha)

    def polyline(self, pts, width, color, alpha=1.0, close=False):
        seq = list(pts) + ([pts[0]] if close else [])
        for a, b in zip(seq, seq[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color, alpha)

    # -- ellipse outline drawn as a parametric polyline --
    def ellipse_ring(self, cx, cy, rx, ry, width, color, alpha=1.0,
                     a0=0.0, a1=2 * math.pi):
        steps = 90
        pts = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.polyline(pts, width, color, alpha)

    # -- quadratic bezier stroke --
    def curve(self, p0, p1, p2, width, color, alpha=1.0):
        pts = []
        for i in range(33):
            t = i / 32.0
            u = 1.0 - t
            pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
        self.polyline(pts, width, color, alpha)


def mix(c0, c1, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c0, c1))


# ---------------------------------------------------------------- palette
WALL_HI = (247, 222, 178)
WALL_LO = (238, 190, 138)
FLOOR_HI = (176, 118, 72)
FLOOR_LO = (140, 88, 50)
INK = (38, 30, 34)
RUG_RED = (158, 52, 44)
RUG_CREAM = (242, 220, 180)
RUG_FIELD = (33, 78, 86)
RUG_GOLD = (222, 164, 74)
SOFA = (122, 142, 116)
SOFA_DK = (98, 118, 94)
VAC_BODY = (44, 52, 62)
VAC_TOP = (72, 88, 104)
VAC_RIM = (24, 30, 38)
ORANGE = (245, 124, 32)
SOCK = (250, 240, 218)
SOCK_RED = (206, 48, 52)
SOCK_SHADE = (232, 210, 176)
DUST = (226, 214, 196)
BUNNY = (168, 156, 146)


def room(c):
    # wall gradient
    for y in range(0, 640, 4):
        c.rect(0, y, OUT, y + 4, mix(WALL_HI, WALL_LO, y / 640))
    # floor gradient + planks
    for y in range(640, OUT, 4):
        c.rect(0, y, OUT, y + 4, mix(FLOOR_HI, FLOOR_LO, (y - 640) / 384))
    for i, y in enumerate(range(672, OUT, 52)):
        c.line(0, y, OUT, y, 3, (112, 68, 38), 0.55)
        for x in range((i * 173) % 340, OUT, 340):
            c.line(x, y, x - 14, y + 52, 3, (112, 68, 38), 0.4)
    c.rect(0, 624, OUT, 644, (250, 236, 204))          # baseboard
    c.line(0, 624, OUT, 624, 3, (196, 158, 112))

    # window, top right: the high-noon sun pours in
    c.rect(806, 58, 972, 300, (255, 248, 220))
    c.rect(822, 74, 956, 284, (255, 236, 168))
    c.circle(918, 128, 34, (255, 214, 92))
    c.line(889, 74, 889, 284, 8, (250, 236, 204))
    c.line(822, 179, 956, 179, 8, (250, 236, 204))
    c.polyline([(806, 58), (972, 58), (972, 300), (806, 300)], 9,
               (196, 140, 92), close=True)

    # clock on the wall, hands dead on twelve: high noon
    c.circle(512, 142, 66, (120, 76, 48))
    c.circle(512, 142, 56, (252, 246, 230))
    for k in range(12):
        a = k * math.pi / 6
        c.line(512 + 44 * math.sin(a), 142 - 44 * math.cos(a),
               512 + 52 * math.sin(a), 142 - 52 * math.cos(a), 5, INK)
    c.line(512, 142, 512, 100, 7, INK)                  # minute hand up
    c.line(512, 142, 519, 108, 9, INK)                  # hour hand up too
    c.circle(512, 142, 7, SOCK_RED)

    # framed picture, top left (abstract hills, no words)
    c.rect(64, 84, 252, 244, (120, 76, 48))
    c.rect(78, 98, 238, 230, (196, 224, 226))
    c.circle(196, 134, 22, (250, 200, 84))
    c.poly([(78, 230), (140, 158), (196, 230)], (110, 150, 104))
    c.poly([(140, 230), (206, 176), (238, 230)], (84, 124, 84))

    # sofa along the back wall, kept quiet so the duel owns the frame
    c.rect(196, 452, 828, 640, SOFA_DK)
    c.rect(196, 452, 828, 560, SOFA)
    for x in (408, 616):
        c.line(x, 462, x, 632, 6, SOFA_DK)
    c.rect(168, 520, 232, 648, SOFA_DK)
    c.rect(792, 520, 856, 648, SOFA_DK)
    c.rect(252, 486, 352, 566, (222, 164, 74))          # cushion
    c.rect(672, 486, 772, 566, (188, 96, 78))           # cushion

    # plant, right corner
    c.poly([(884, 640), (958, 640), (944, 552), (898, 552)], (172, 92, 58))
    for dx, dy, r in ((-38, -88, 34), (0, -118, 40), (40, -84, 34),
                      (-18, -58, 30), (22, -56, 30)):
        c.ellipse(921 + dx, 552 + dy, r, r * 0.72, (74, 128, 76))
    # floor lamp, left corner
    c.line(96, 648, 96, 392, 8, (90, 64, 44))
    c.poly([(58, 392), (134, 392), (118, 312), (74, 312)], (250, 222, 164))
    c.ellipse(96, 652, 40, 9, (90, 64, 44))


def rug(c):
    # the duel ground: big patterned rug in perspective
    c.poly([(118, 692), (906, 692), (986, 976), (38, 976)], RUG_RED)
    c.poly([(150, 712), (874, 712), (940, 950), (84, 950)], RUG_CREAM)
    c.poly([(182, 732), (842, 732), (896, 926), (128, 926)], RUG_FIELD)
    # diamond pattern, shrinking toward the back
    for row, (y, s) in enumerate(((776, 15), (838, 19), (902, 23))):
        for x in range(238 + (row % 2) * 52, 820, 104):
            c.poly([(x, y - s), (x + s, y), (x, y + s), (x - s, y)],
                   RUG_GOLD, 0.8)
            c.circle(x, y, 4, RUG_RED, 0.9)
    # border ticks
    for x in range(190, 860, 44):
        c.poly([(x, 700), (x + 10, 712), (x, 724), (x - 10, 712)],
               RUG_CREAM, 0.9)


def shadows_and_light(c):
    # long noon shadows stretching away from each duelist
    c.ellipse(348, 884, 215, 34, (20, 26, 30), 0.34)
    c.ellipse(742, 888, 150, 28, (20, 26, 30), 0.34)
    # sunbeam from the window across the rug
    c.poly([(822, 90), (956, 90), (760, 940), (430, 940)],
           (255, 226, 140), 0.16)
    c.poly([(860, 90), (920, 90), (700, 940), (540, 940)],
           (255, 236, 170), 0.14)


def vacuum(c):
    cx, cy = 292, 778
    # side brush first (behind body edge): raised like a gunslinger's hand,
    # bristles fanned and ready to draw
    c.line(438, 812, 492, 762, 15, VAC_RIM)
    hub = (500, 754)
    for ang in (-78, -52, -28, -4, 20, 44):
        a = math.radians(ang)
        tip = (hub[0] + 62 * math.cos(a), hub[1] + 62 * math.sin(a))
        c.line(hub[0], hub[1], tip[0], tip[1], 9, ORANGE)
        c.circle(tip[0], tip[1], 7, (250, 170, 64))
    c.circle(hub[0], hub[1], 17, VAC_RIM)
    c.circle(hub[0], hub[1], 8, ORANGE)

    # body: squat disc with a fat front bumper facing the sock
    c.ellipse(cx, cy + 26, 196, 104, VAC_RIM)
    c.ellipse(cx, cy, 196, 104, VAC_BODY)
    c.ellipse(cx - 6, cy - 16, 172, 86, VAC_TOP)
    c.ellipse(cx - 44, cy - 44, 96, 40, (104, 126, 146), 0.75)   # sheen
    c.ellipse_ring(cx, cy + 8, 188, 96, 7, (16, 20, 26), 0.85,
                   math.radians(18), math.radians(162))
    # bumper strip on the front (right) face
    c.ellipse_ring(cx, cy + 10, 182, 92, 20, (58, 68, 80),
                   a0=math.radians(-38), a1=math.radians(52))
    # lidar turret
    c.ellipse(cx - 52, cy - 88, 46, 26, VAC_RIM)
    c.ellipse(cx - 52, cy - 98, 46, 26, (58, 70, 84))
    c.circle(cx - 52, cy - 104, 10, ORANGE)
    # control buttons
    c.circle(cx + 58, cy - 62, 13, (30, 38, 48))
    c.circle(cx + 58, cy - 62, 6, (120, 220, 160))
    c.circle(cx + 96, cy - 38, 10, (30, 38, 48))

    # the eye: one glaring sensor eye locked on the sock
    ex, ey = cx + 128, cy + 6
    c.ellipse(ex, ey, 40, 34, (252, 248, 238))
    c.circle(ex + 16, ey + 2, 16, INK)
    c.circle(ex + 21, ey - 4, 5, (255, 255, 255))
    c.line(ex - 42, ey - 40, ex + 40, ey - 18, 15, INK)   # angry brow
    # gritted grille mouth
    for i in range(4):
        x = cx + 96 + i * 22
        c.line(x, cy + 56, x, cy + 78, 8, (16, 20, 26))
    c.line(cx + 86, cy + 56, cx + 172, cy + 56, 6, (16, 20, 26))
    c.line(cx + 86, cy + 78, cx + 172, cy + 78, 6, (16, 20, 26))

    # tiny cowboy hat, tilted low over the brow
    c.poly([(cx - 146, cy - 84), (cx + 38, cy - 116), (cx + 62, cy - 92),
            (cx - 118, cy - 60)], (146, 96, 54))
    c.poly([(cx - 96, cy - 92), (cx - 80, cy - 152), (cx - 30, cy - 164),
            (cx - 2, cy - 110)], (166, 112, 64))
    c.poly([(cx - 92, cy - 104), (cx - 8, cy - 120), (cx - 2, cy - 106),
            (cx - 86, cy - 90)], (96, 58, 34))

    # dust kicked up behind the wheels
    for x, y, r in ((96, 862, 30), (132, 884, 38), (78, 892, 24),
                    (168, 896, 26)):
        c.circle(x, y, r, DUST, 0.55)


def sock(c):
    # one lone sock, standing upright and refusing to move.
    # Tube leans toward the vacuum; foot planted, toe pointed at the enemy.
    outline = [(700, 452), (798, 438), (806, 700), (812, 806),
               (800, 858), (640, 862), (598, 838), (606, 796),
               (664, 766), (694, 724)]
    c.poly(outline, SOCK)
    # heel shading
    c.poly([(806, 700), (812, 806), (800, 858), (742, 860), (748, 740)],
           SOCK_SHADE)
    # red stripes on the tube (width follows the lean)
    for y, h in ((500, 22),):
        t = (y - 452) / 272.0
        xl = 700 + (694 - 700) * t - 4
        xr = 798 + (806 - 798) * t + 4
        c.poly([(xl, y), (xr, y - 8), (xr, y - 8 + h), (xl, y + h)],
               SOCK_RED)
    # toe cap + a stripe on the foot
    c.poly([(640, 862), (598, 838), (606, 796), (664, 766), (676, 862)],
           SOCK_RED)
    c.poly([(700, 862), (724, 862), (716, 772), (694, 788)], SOCK_RED, 0.85)
    # cuff at the top, folded over
    c.poly([(694, 452), (804, 436), (808, 486), (698, 502)], SOCK_RED)
    c.poly([(694, 452), (804, 436), (806, 458), (696, 474)], (232, 92, 92))
    for x in range(716, 796, 16):
        c.line(x, 446 - (x - 700) * 0.16, x + 2, 494 - (x - 700) * 0.16,
               5, (168, 36, 42), 0.8)
    # bold outline so it pops at thumbnail size
    c.polyline(outline, 9, INK, close=True)

    # arms akimbo: elbows out, fists on hips, utterly unbothered
    c.line(702, 640, 648, 690, 13, INK)
    c.line(648, 690, 688, 736, 13, INK)
    c.circle(690, 738, 13, SOCK)
    c.ellipse_ring(690, 738, 13, 13, 5, INK)
    c.line(802, 632, 862, 676, 13, INK)
    c.line(862, 676, 820, 730, 13, INK)
    c.circle(818, 732, 13, SOCK)
    c.ellipse_ring(818, 732, 13, 13, 5, INK)

    # face: narrowed eyes staring down the vacuum, flat grim mouth
    for ex in (728, 772):
        c.ellipse(ex, 566, 17, 13, (252, 248, 238))
        c.circle(ex - 7, 568, 7, INK)                    # pupils left
    c.line(706, 534, 746, 550, 11, INK)                  # brows slope in
    c.line(796, 532, 758, 550, 11, INK)
    c.line(728, 608, 776, 608, 9, INK)                   # grim flat mouth
    c.line(728, 608, 724, 618, 8, INK)
    c.line(776, 608, 780, 618, 8, INK)
    # sweat bead of pure nerve
    c.circle(824, 520, 9, (140, 200, 235))
    c.poly([(816, 518), (832, 518), (824, 496)], (140, 200, 235))

    # dust puffs at the planted toe
    for x, y, r in ((586, 866, 24), (622, 884, 30), (838, 868, 26)):
        c.circle(x, y, r, DUST, 0.5)


def standoff_extras(c):
    # tumbleweed dust bunny rolling through the middle of the duel
    bx, by = 548, 852
    for dx, dy, r in ((-34, 6, 26), (0, -14, 32), (34, 6, 26),
                      (-16, 16, 24), (18, 16, 24), (0, 4, 30)):
        c.circle(bx + dx, by + dy, r, BUNNY, 0.85)
    for a_deg in range(0, 360, 30):
        a = math.radians(a_deg)
        c.line(bx + 18 * math.cos(a), by + 14 * math.sin(a),
               bx + 52 * math.cos(a), by + 40 * math.sin(a),
               5, (128, 114, 102), 0.8)
    c.circle(bx - 12, by - 6, 5, INK)
    c.circle(bx + 12, by - 6, 5, INK)
    # little motion arcs behind it
    c.ellipse_ring(bx - 66, by, 22, 30, 5, DUST, 0.8,
                   math.radians(110), math.radians(250))
    c.ellipse_ring(bx - 96, by, 18, 24, 5, DUST, 0.6,
                   math.radians(110), math.radians(250))

    # dotted sight-line between the two glares
    x = 478
    while x < 668:
        c.circle(x, 760 - (x - 478) * 0.55, 5, (255, 244, 210), 0.75)
        x += 30
    # tension ticks around both heads
    for x0, y0, x1, y1 in ((452, 640, 478, 618), (470, 682, 502, 668),
                           (648, 470, 622, 448), (640, 516, 610, 508)):
        c.line(x0, y0, x1, y1, 8, INK, 0.75)


def finish(c):
    """Box-downsample SSxSS -> OUTxOUT, applying a gentle vignette."""
    raw = bytearray()
    half = OUT / 2.0
    for oy in range(OUT):
        raw.append(0)                                    # filter: none
        dy = (oy - half) / half
        for ox in range(OUT):
            dx = (ox - half) / half
            d2 = dx * dx + dy * dy
            v = 1.0 - 0.30 * max(0.0, d2 - 0.55)         # vignette
            r = g = b = 0
            base = (oy * SS * W + ox * SS) * 3
            for sy in range(SS):
                row = base + sy * W * 3
                for sx in range(SS):
                    i = row + sx * 3
                    r += c.buf[i]
                    g += c.buf[i + 1]
                    b += c.buf[i + 2]
            n = SS * SS
            raw += bytes((min(255, int(r / n * v)),
                          min(255, int(g / n * v)),
                          min(255, int(b / n * v))))
    return bytes(raw)


def png_bytes(raw):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))


def main():
    c = Canvas()
    room(c)
    rug(c)
    shadows_and_light(c)
    vacuum(c)
    sock(c)
    standoff_extras(c)
    data = png_bytes(finish(c))

    out_dir = os.environ.get("OUTPUT_DIR")
    if out_dir:
        path = os.path.join(out_dir, "entry.png")
    elif os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        path = os.path.join(os.getcwd(), "entry.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print(path)


if __name__ == "__main__":
    main()
