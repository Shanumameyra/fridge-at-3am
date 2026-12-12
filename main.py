#!/usr/bin/env python3
"""The Fridge at 3 A.M. — a guilty cake interrogated by the leftovers.

Pure-stdlib, offline, deterministic procedural illustration.
Writes one 1024x1024 PNG. Rendered at 2x and box-downsampled for
smooth edges; no randomness, no clock, no external assets.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2                      # supersample factor
CW, CH = W * SS, H * SS

# palette (r, g, b)
INK    = (24, 32, 54)       # outlines / night ink
NIGHT  = (10, 17, 38)
NIGHT2 = (5, 8, 20)
CREAM  = (238, 244, 238)    # fridge shell
SHELL_D = (168, 190, 196)
WALL   = (196, 232, 230)    # fridge interior back wall
WALL_T = (224, 246, 240)
WALL_L = (150, 198, 202)
WALL_R = (132, 184, 192)
SHELF  = (214, 240, 238)
SHELF_E = (120, 172, 182)
GLOW   = (255, 240, 180)
PINK   = (244, 130, 160)
PINK_D = (214, 84, 124)
CAKE   = (250, 222, 168)
CAKE_D = (232, 184, 112)
CHERRY = (204, 32, 56)
MILK   = (248, 250, 252)
MILK_B = (64, 132, 214)
MILK_D = (36, 84, 160)
CHEESE = (250, 196, 64)
CHEESE_D = (224, 156, 32)
CARROT = (240, 116, 40)
LEAF   = (64, 168, 88)
EGG    = (252, 248, 238)
YOLK   = (250, 180, 48)
JAM    = (196, 40, 84)
PICKLE = (96, 176, 84)
WHITE  = (255, 255, 255)
BLACK  = (16, 20, 34)


class Canvas:
    """RGB raster with scanline primitives (coordinates in 1024-space)."""

    def __init__(self):
        self.px = [bytearray(CW * 3) for _ in range(CH)]

    # -- low level -----------------------------------------------------
    def _seg(self, y, x0, x1, col, alpha=255):
        """Fill horizontal segment on device row y, device x in [x0, x1)."""
        if y < 0 or y >= CH:
            return
        x0 = max(0, x0)
        x1 = min(CW, x1)
        if x1 <= x0:
            return
        row = self.px[y]
        if alpha >= 255:
            row[x0 * 3:x1 * 3] = bytes(col) * (x1 - x0)
        else:
            a = alpha / 255.0
            ia = 1.0 - a
            r, g, b = col
            for x in range(x0, x1):
                i = x * 3
                row[i] = int(row[i] * ia + r * a)
                row[i + 1] = int(row[i + 1] * ia + g * a)
                row[i + 2] = int(row[i + 2] * ia + b * a)

    def vgrad(self, top, bottom):
        for y in range(CH):
            t = y / (CH - 1)
            col = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            self.px[y][:] = bytes(col) * CW

    # -- shapes (logical coords, scaled by SS) -------------------------
    def rect(self, x, y, w, h, col, alpha=255):
        x0, x1 = int(x * SS), int((x + w) * SS)
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._seg(yy, x0, x1, col, alpha)

    def rrect(self, x, y, w, h, rad, col, alpha=255):
        rad = min(rad, w / 2, h / 2)
        for ly in range(int(y), int(y + h) + 1):
            dy = 0.0
            if ly < y + rad:
                dy = (y + rad) - ly
            elif ly > y + h - rad:
                dy = ly - (y + h - rad)
            inset = rad - math.sqrt(max(0.0, rad * rad - dy * dy)) if dy else 0.0
            for s in range(SS):
                self._seg(ly * SS + s, int((x + inset) * SS),
                          int((x + w - inset) * SS), col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        y0, y1 = int(cy - ry), int(cy + ry) + 1
        for ly in range(y0, y1):
            t = (ly - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for s in range(SS):
                self._seg(ly * SS + s, int((cx - dx) * SS),
                          int((cx + dx) * SS), col, alpha)

    def circle(self, cx, cy, r, col, alpha=255):
        self.ellipse(cx, cy, r, r, col, alpha)

    def ring(self, cx, cy, r, width, col, alpha=255):
        """Outline circle drawn as many small stamps along the rim."""
        steps = max(24, int(2 * math.pi * r / 3))
        for i in range(steps):
            a = 2 * math.pi * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2, col, alpha)

    def poly(self, pts, col, alpha=255):
        """Scanline polygon fill (even-odd)."""
        ys = [p[1] for p in pts]
        n = len(pts)
        for ly in range(int(min(ys)), int(max(ys)) + 1):
            yc = ly + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for s in range(SS):
                for i in range(0, len(nodes) - 1, 2):
                    self._seg(ly * SS + s, int(nodes[i] * SS),
                              int(nodes[i + 1] * SS), col, alpha)

    def line(self, x1, y1, x2, y2, width, col, alpha=255):
        """Thick line = quad + round caps."""
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
        self.circle(x1, y1, width / 2, col, alpha)
        self.circle(x2, y2, width / 2, col, alpha)

    def curve(self, pts, width, col, alpha=255):
        """Smooth polyline through pts (quadratic midpoints)."""
        if len(pts) < 3:
            self.line(pts[0][0], pts[0][1], pts[-1][0], pts[-1][1],
                      width, col, alpha)
            return
        prev = pts[0]
        for i in range(1, len(pts) - 1):
            mx = (pts[i][0] + pts[i + 1][0]) / 2
            my = (pts[i][1] + pts[i + 1][1]) / 2
            for t_i in range(13):
                t = t_i / 12
                x = (1 - t) ** 2 * prev[0] + 2 * (1 - t) * t * pts[i][0] + t * t * mx
                y = (1 - t) ** 2 * prev[1] + 2 * (1 - t) * t * pts[i][1] + t * t * my
                self.circle(x, y, width / 2, col, alpha)
            prev = (mx, my)
        self.line(prev[0], prev[1], pts[-1][0], pts[-1][1], width, col, alpha)

    # -- output --------------------------------------------------------
    def downsample(self):
        """Box 2x2 -> final 1024x1024 rows (bytes)."""
        rows = []
        for y in range(H):
            r0 = self.px[2 * y]
            r1 = self.px[2 * y + 1]
            out = bytearray(W * 3)
            for x in range(W):
                i = 6 * x
                j = 3 * x
                out[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
                out[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
                out[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
            rows.append(bytes(out))
        return rows


def write_png(path, rows):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = b"".join(b"\x00" + r for r in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ---------------------------------------------------------------- scene
def eyes(c, cx, cy, gap, r, look_x, look_y, lid=0.0):
    """Pair of cartoon eyes looking toward (look_x, look_y) direction."""
    for sx in (-gap, gap):
        c.circle(cx + sx, cy, r + 3, INK)
        c.circle(cx + sx, cy, r, WHITE)
        px = cx + sx + look_x * r * 0.42
        py = cy + look_y * r * 0.42
        c.circle(px, py, r * 0.46, BLACK)
        c.circle(px - r * 0.16, py - r * 0.18, r * 0.15, WHITE)
    if lid > 0:  # sleepy / guilty lids
        for sx in (-gap, gap):
            c.ellipse(cx + sx, cy - r * (1 - lid), r + 4, r * lid + 3, INK)


def brow(c, x1, y1, x2, y2):
    c.line(x1, y1, x2, y2, 9, INK)


def arm(c, x1, y1, x2, y2, glove=WHITE):
    c.line(x1, y1, x2, y2, 17, INK)
    c.line(x1, y1, x2, y2, 10, glove)
    c.circle(x2, y2, 15, INK)
    c.circle(x2, y2, 11, glove)


def shoe(c, cx, cy, flip=1):
    c.ellipse(cx, cy, 30, 13, INK)
    c.ellipse(cx + 6 * flip, cy - 4, 24, 10, (52, 64, 96))


def fridge(c):
    """Dark kitchen, glowing open fridge shell + interior depth."""
    c.vgrad(NIGHT, NIGHT2)
    # faint kitchen tiles / stars of dust in the dark
    for i in range(26):
        x = (i * 173) % 1024
        y = (i * 291) % 900
        if 110 < x < 914 and 30 < y < 990:
            continue
        c.circle(x, y, 2.5, (120, 150, 200), 90)
    # floor pool of fridge light
    c.ellipse(512, 978, 430, 52, (70, 110, 130), 120)
    c.ellipse(512, 972, 330, 36, (120, 180, 190), 110)
    # shell
    c.rrect(118, 34, 788, 948, 54, INK)
    c.rrect(126, 42, 772, 932, 48, SHELL_D)
    c.rrect(134, 50, 756, 916, 42, CREAM)
    # interior cavity with side-wall depth
    c.rrect(178, 94, 668, 828, 30, INK)
    c.rrect(186, 102, 652, 812, 26, WALL_L)
    # back wall (inset = perspective)
    c.poly([(232, 140), (792, 140), (792, 884), (232, 884)], WALL)
    c.poly([(232, 140), (792, 140), (792, 430), (232, 430)], WALL_T)
    # ceiling + side shading
    c.poly([(186, 102), (838, 102), (792, 140), (232, 140)], (238, 252, 246))
    c.poly([(792, 140), (838, 102), (838, 914), (792, 884)], WALL_R)
    c.poly([(186, 102), (232, 140), (232, 884), (186, 914)], WALL_L)
    c.poly([(232, 884), (792, 884), (838, 914), (186, 914)], (140, 190, 196))
    # door seal hint + hinge dots on the right edge
    for hy in (210, 520, 830):
        c.circle(862, hy, 10, SHELL_D)
        c.circle(862, hy, 5, INK)
    # interior lamp + glow
    for r, a in ((190, 30), (140, 40), (92, 54)):
        c.circle(512, 168, r, GLOW, a)
    c.rrect(452, 118, 120, 34, 16, INK)
    c.rrect(458, 123, 108, 24, 12, (255, 246, 200))
    c.circle(512, 135, 11, (255, 224, 120))
    # vent slits top-left of back wall
    for i in range(4):
        c.rrect(258, 168 + i * 16, 74, 7, 3, (140, 190, 196))
    # sticky note with a crescent moon (no words needed)
    c.poly([(352, 168), (420, 158), (428, 226), (360, 236)], INK)
    c.poly([(356, 172), (416, 163), (423, 221), (363, 230)], (255, 232, 140))
    c.circle(392, 196, 17, (240, 190, 60))
    c.circle(402, 190, 15, (255, 232, 140))
    c.circle(368, 216, 3, INK)
    c.circle(414, 178, 3, INK)


def clock(c, cx, cy, r):
    """Wall clock inside the fridge: hands at 3:00 sharp."""
    c.circle(cx + 5, cy + 7, r, (110, 160, 168), 160)
    c.circle(cx, cy, r, INK)
    c.circle(cx, cy, r - 7, WHITE)
    for i in range(12):
        a = i * math.pi / 6
        rr = r - 18
        c.circle(cx + rr * math.sin(a), cy - rr * math.cos(a),
                 5 if i % 3 == 0 else 3, INK)
    c.line(cx, cy, cx, cy - r + 24, 9, INK)          # minute hand -> 12
    c.line(cx, cy, cx + r - 30, cy, 12, INK)          # hour hand -> 3
    c.circle(cx, cy, 8, CHERRY)
    c.circle(cx, cy, 3.5, WHITE)


def shelf(c, y):
    c.poly([(214, y), (810, y), (838, y + 26), (186, y + 26)], SHELF_E)
    c.poly([(214, y), (810, y), (826, y + 16), (198, y + 16)], SHELF)
    c.line(198, y + 16, 826, y + 16, 5, (170, 216, 218))


def top_shelf_watchers(c):
    """Sleepy onlookers peeking over the top shelf (y=352)."""
    # jam jar, left
    c.rrect(252, 252, 76, 104, 16, INK)
    c.rrect(258, 258, 64, 92, 12, JAM)
    c.rrect(250, 238, 80, 26, 8, INK)
    c.rrect(255, 242, 70, 18, 6, (240, 200, 90))
    c.ellipse(278, 292, 10, 26, WHITE, 70)
    eyes(c, 290, 306, 15, 10, 0.7, 0.7, lid=0.35)
    c.ellipse(290, 330, 8, 6, INK)  # little o mouth
    # egg in a cup, centre-left
    c.ellipse(408, 300, 40, 50, INK)
    c.ellipse(408, 300, 35, 45, EGG)
    c.poly([(368, 330), (448, 330), (436, 356), (380, 356)], MILK_B)
    c.poly([(368, 330), (448, 330), (444, 342), (372, 342)], MILK_D)
    eyes(c, 408, 296, 14, 10, 0.5, 0.8, lid=0.3)
    c.curve([(396, 322), (408, 316), (420, 322)], 5, INK)
    # carrot leaning, centre-right, greens up
    for dx, dy in ((-16, -52), (0, -66), (16, -52)):
        c.curve([(588, 262), (588 + dx, 262 + dy // 2), (588 + dx * 1.4, 262 + dy)],
                11, LEAF)
    c.poly([(556, 258), (620, 258), (596, 356), (580, 356)], INK)
    c.poly([(562, 264), (614, 264), (594, 348), (582, 348)], CARROT)
    for yy, ww in ((292, 20), (314, 15), (334, 10)):
        c.line(588 - ww, yy, 588 + ww, yy - 4, 5, (196, 82, 24))
    eyes(c, 588, 282, 13, 9, -0.4, 0.8, lid=0.25)
    # pickle jar tucked between egg and carrot, one pickle awake
    c.rrect(462, 272, 62, 84, 14, INK)
    c.rrect(468, 278, 50, 72, 10, (196, 232, 210))
    c.ellipse(486, 318, 11, 28, PICKLE)
    c.ellipse(506, 324, 9, 23, (76, 152, 70))
    c.rrect(460, 258, 66, 22, 7, INK)
    c.rrect(465, 262, 56, 14, 5, (120, 200, 140))
    eyes(c, 486, 310, 0, 6, 0.6, 0.6, lid=0.4)


def milk_detective(c):
    """Milk carton standing guard, flashlight on the suspect."""
    # shadow + shoes
    c.ellipse(300, 782, 86, 17, (90, 140, 150), 130)
    shoe(c, 268, 776, -1)
    shoe(c, 336, 776, 1)
    # body
    c.rrect(228, 452, 148, 318, 20, INK)
    c.rrect(236, 460, 132, 302, 15, MILK)
    # gable roof
    c.poly([(228, 462), (302, 388), (376, 462)], INK)
    c.poly([(240, 456), (302, 398), (364, 456)], MILK_B)
    c.poly([(302, 398), (364, 456), (302, 456)], MILK_D)
    c.rrect(282, 378, 42, 24, 8, INK)
    c.rrect(287, 382, 32, 16, 6, (240, 200, 90))
    # blue label band + cow spots (no text)
    c.rect(236, 640, 132, 58, MILK_B)
    c.ellipse(272, 560, 26, 18, (206, 228, 248))
    c.ellipse(336, 600, 20, 14, (206, 228, 248))
    c.circle(302, 669, 19, WHITE)
    c.circle(302, 669, 13, MILK_B)
    c.circle(302, 669, 6, WHITE)
    # stern face, eyes locked on the cake (to the right)
    brow(c, 258, 512, 288, 524)
    brow(c, 348, 512, 318, 524)
    eyes(c, 302, 544, 26, 17, 0.9, 0.25)
    c.line(282, 592, 322, 592, 8, INK)               # flat, unimpressed
    c.circle(256, 578, 11, PINK, 120)
    # left arm on hip, right arm aims the flashlight
    arm(c, 240, 618, 206, 686)
    arm(c, 366, 606, 374, 600)
    # flashlight, held high so it clears the cake's frosting
    c.poly([(362, 574), (408, 580), (406, 614), (360, 610)], INK)
    c.poly([(368, 580), (402, 585), (401, 608), (366, 604)], (90, 104, 128))
    c.ellipse(407, 597, 9, 18, (255, 246, 200))


def cake_suspect(c):
    """The cake: a slice gone, frosting on its face, fork in hand."""
    # plate
    c.ellipse(522, 782, 168, 30, (90, 140, 150), 130)
    c.ellipse(522, 768, 162, 30, INK)
    c.ellipse(522, 764, 154, 27, (226, 240, 244))
    c.ellipse(522, 762, 118, 19, (196, 222, 228))
    # body: sponge layers with a wedge already missing (right side)
    c.rrect(398, 540, 248, 224, 26, INK)
    c.rrect(406, 548, 232, 208, 20, CAKE)
    c.rect(406, 618, 232, 26, PINK)                  # jam layer
    c.rect(406, 684, 232, 22, CAKE_D)
    # missing-slice notch: dark crumb interior, jagged bite edge
    c.poly([(638, 560), (560, 612), (576, 648), (548, 676),
            (584, 706), (560, 756), (638, 756)], (150, 104, 58))
    c.poly([(630, 572), (572, 616), (586, 646), (562, 674),
            (592, 702), (574, 744), (630, 744)], (196, 148, 88))
    for bx, by in ((596, 632), (606, 678), (590, 716)):
        c.circle(bx, by, 6, (150, 104, 58))
    # frosting cap with drips
    c.rrect(390, 500, 264, 74, 30, INK)
    c.rrect(398, 507, 248, 60, 24, PINK)
    for dx, ln in ((424, 34), (470, 48), (516, 30), (562, 44), (606, 30)):
        c.rrect(dx, 548, 26, ln, 12, PINK)
        c.circle(dx + 13, 548 + ln, 13, PINK)
    c.ellipse(470, 526, 52, 13, (252, 178, 200), 160)
    # sprinkles
    for i, (sx, sy) in enumerate(((438, 530), (486, 518), (532, 534),
                                  (578, 520), (612, 538), (460, 546))):
        col = (MILK_B, LEAF, (250, 210, 80), WHITE, MILK_B, LEAF)[i]
        c.line(sx - 8, sy, sx + 8, sy - 6, 6, col)
    # cherry, tilted, stem askew
    c.curve([(522, 486), (534, 462), (556, 454)], 7, (96, 64, 40))
    c.circle(522, 492, 27, INK)
    c.circle(522, 492, 22, CHERRY)
    c.circle(514, 484, 7, WHITE, 200)
    # guilty face: eyes darting away from the milk, frosting moustache
    brow(c, 448, 584, 478, 574)
    brow(c, 532, 574, 562, 584)
    eyes(c, 505, 606, 27, 18, 0.95, -0.35, lid=0.18)
    c.ellipse(505, 652, 34, 15, PINK)                # frosting on the mouth
    c.ellipse(488, 646, 16, 10, (252, 178, 200))
    c.curve([(486, 660), (505, 650), (524, 660)], 6, INK)   # wobbly mouth
    c.circle(446, 640, 13, PINK_D, 130)
    c.circle(566, 640, 13, PINK_D, 130)
    # sweat drops
    for sx, sy in ((416, 566), (596, 556)):
        c.poly([(sx, sy - 16), (sx - 9, sy + 6), (sx + 9, sy + 6)], (140, 210, 240))
        c.circle(sx, sy + 6, 9, (140, 210, 240))
    # both arms up: "wasn't me" — while the fork lies on the plate
    arm(c, 404, 668, 362, 612)
    arm(c, 640, 672, 678, 618)
    # fork on the plate in front, pink frosting still on the tines
    c.line(452, 748, 520, 762, 9, (130, 150, 172))
    for t in (-10, 0, 10):
        c.line(520, 762 + t // 2, 552, 756 + t, 6, (130, 150, 172))
    c.circle(544, 754, 11, PINK)
    c.circle(528, 764, 8, PINK)
    # crumbs: the evidence trail across the plate
    for cx_, cy_, r in ((452, 762, 7), (492, 772, 5), (560, 768, 8),
                        (606, 758, 6), (640, 772, 5), (522, 778, 4)):
        c.circle(cx_, cy_, r, CAKE_D)
        c.circle(cx_ - 2, cy_ - 2, r // 2, CAKE)


def cheese_witness(c):
    """Cheese wedge pointing at the culprit, mouth agape."""
    c.ellipse(742, 782, 84, 16, (90, 140, 150), 130)
    shoe(c, 706, 776, -1)
    shoe(c, 776, 776, 1)
    # wedge body (point up-left, rind on the right)
    c.poly([(648, 756), (742, 520), (830, 600), (830, 756)], INK)
    c.poly([(660, 748), (744, 536), (820, 606), (820, 748)], CHEESE)
    c.poly([(744, 536), (820, 606), (820, 748), (786, 748), (786, 622)], CHEESE_D)
    # holes
    for hx, hy, r in ((712, 676, 17), (762, 716, 13), (700, 724, 10),
                      (752, 606, 11)):
        c.circle(hx, hy, r, CHEESE_D)
        c.circle(hx - 3, hy - 3, r - 5, (240, 176, 44))
    # shocked face toward the cake (left)
    brow(c, 688, 596, 714, 586)
    brow(c, 764, 586, 788, 596)
    eyes(c, 738, 618, 25, 17, -0.9, 0.2)
    c.ellipse(738, 664, 15, 19, INK)                 # gasp
    c.ellipse(738, 672, 9, 10, (196, 84, 100))
    c.circle(690, 650, 11, (244, 150, 90), 140)
    # accusing arm points left at the cake; other arm up in alarm
    arm(c, 668, 690, 612, 656)
    arm(c, 816, 676, 856, 606)


def crisper(c):
    """Bottom drawer: greens pressed to the glass, fast asleep."""
    c.rrect(232, 812, 560, 72, 16, INK)
    c.rrect(240, 818, 544, 60, 12, (168, 216, 206))
    for i, gx in enumerate(range(286, 760, 62)):
        c.ellipse(gx, 852, 30, 24, LEAF if i % 2 else (84, 190, 104))
        c.ellipse(gx - 10, 842, 16, 13, (120, 214, 140))
    c.rrect(240, 818, 544, 60, 12, WHITE, 46)        # frosty glass
    c.rrect(462, 804, 100, 16, 8, SHELF_E)           # drawer handle


def cold_vapor(c):
    """Wisps of cold air spilling over the main shelf."""
    for pts, w, a in (
            ([(250, 800), (330, 776), (420, 800), (510, 780)], 20, 52),
            ([(540, 806), (640, 782), (740, 804), (812, 786)], 18, 46),
            ([(300, 430), (380, 408), (470, 428)], 14, 40),
            ([(600, 420), (690, 400), (772, 420)], 14, 36)):
        c.curve(pts, w, WHITE, a)
    # frost sparkles
    for sx, sy in ((262, 470), (788, 452), (300, 742), (770, 330), (238, 640)):
        c.line(sx - 9, sy, sx + 9, sy, 4, WHITE, 190)
        c.line(sx, sy - 9, sx, sy + 9, 4, WHITE, 190)
        c.circle(sx, sy, 3, WHITE, 220)


def render():
    c = Canvas()
    fridge(c)
    clock(c, 712, 218, 56)
    top_shelf_watchers(c)
    shelf(c, 352)
    # flashlight beam first, so it washes over the cake but under faces
    milk_detective(c)
    cake_suspect(c)
    # interrogation beam: torch -> cake's guilty face
    c.poly([(430, 570), (430, 598), (596, 690), (596, 540)],
           (255, 206, 84), 96)
    c.poly([(430, 577), (430, 591), (580, 656), (580, 566)],
           (255, 236, 160), 80)
    # torch redrawn over the cake edge so the milk clearly holds it
    c.poly([(362, 574), (408, 580), (406, 614), (360, 610)], INK)
    c.poly([(368, 580), (402, 585), (401, 608), (366, 604)], (90, 104, 128))
    c.ellipse(407, 597, 9, 18, (255, 246, 200))
    c.circle(396, 588, 15, INK)
    c.circle(396, 588, 11, WHITE)
    cheese_witness(c)
    shelf(c, 786)
    crisper(c)
    cold_vapor(c)
    return c.downsample()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    rows = render()
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rows)
    except OSError:
        # harness-first fallback: beside this file, then cwd
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "entry.png")
            size = write_png(path, rows)
        except OSError:
            path = os.path.join(os.getcwd(), "entry.png")
            size = write_png(path, rows)
    print(f"wrote {path} ({size} bytes, {W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
