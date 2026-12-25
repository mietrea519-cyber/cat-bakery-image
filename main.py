#!/usr/bin/env python3
"""A cat secretly running a Christmas bakery at 2 a.m.

Pure-standard-library storybook illustration: a tiny scanline rasterizer
draws the scene at double size, box-downsamples it for soft edges, and
encodes /output/entry.png with zlib + struct. No Pillow, no network.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024           # final image size
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)

# palette: warm bakery amber against a cold blue night
INK = (58, 34, 28)
WALL = (96, 52, 48)
WALL_D = (74, 38, 40)
CREAM = (250, 231, 196)
WOOD = (146, 92, 52)
WOOD_D = (104, 62, 36)
WOOD_L = (186, 130, 76)
NIGHT = (24, 38, 78)
NIGHT_L = (52, 78, 128)
MOON = (250, 240, 200)
SNOW = (240, 246, 252)
CAT = (238, 146, 56)
CAT_L = (252, 196, 120)
CAT_D = (196, 104, 34)
WHITE = (255, 252, 244)
RED = (190, 44, 44)
RED_L = (226, 84, 72)
GREEN = (46, 112, 66)
GREEN_L = (84, 158, 92)
GOLD = (244, 190, 74)
PINK = (244, 160, 168)
FIRE = (250, 140, 40)
FIRE_L = (255, 206, 92)
BREAD = (214, 150, 76)
BREAD_D = (168, 104, 48)
GREY = (150, 148, 156)
GREY_D = (104, 102, 112)


def _set(x, y, col, alpha=1.0):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if alpha >= 1.0:
            canvas[i:i + 3] = bytes(col)
        else:
            canvas[i] = int(canvas[i] * (1 - alpha) + col[0] * alpha)
            canvas[i + 1] = int(canvas[i + 1] * (1 - alpha) + col[1] * alpha)
            canvas[i + 2] = int(canvas[i + 2] * (1 - alpha) + col[2] * alpha)


def rect(x, y, w, h, col, alpha=1.0):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS), int((y + h) * SS)
    for yy in range(max(0, y0), min(CH, y1)):
        base = yy * CW
        for xx in range(max(0, x0), min(CW, x1)):
            _set(xx, yy, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(max(0, int(cy - ry)), min(CH, int(cy + ry) + 1)):
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for xx in range(max(0, int(cx - dx)), min(CW, int(cx + dx) + 1)):
            _set(xx, yy, col, alpha)


def circle(cx, cy, r, col, alpha=1.0):
    ellipse(cx, cy, r, r, col, alpha)


def poly(points, col, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for xx in range(max(0, int(nodes[i])), min(CW, int(nodes[i + 1]) + 1)):
                _set(xx, yy, col, alpha)


def line(x1, y1, x2, y2, width, col, alpha=1.0):
    dist = max(abs(x2 - x1), abs(y2 - y1), 1)
    steps = int(dist * 2) + 1
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, col, alpha)


def outline_ellipse(cx, cy, rx, ry, width, col):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, col)
        prev = p


def rrect(x, y, w, h, r, col, alpha=1.0):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, alpha)


FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    ' ': ["00000"] * 7,
}


def text(s, cx, y, scale, col):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * scale, y + gy * scale, scale, scale, col)
        x += 6 * scale


def garland(x1, y1, x2, y2, sag, bulbs=True):
    prev = None
    for i in range(61):
        t = i / 60
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t + sag * 4 * t * (1 - t)
        if prev:
            line(prev[0], prev[1], x, y, 7, GREEN)
        prev = (x, y)
        if i % 6 == 3:
            circle(x + 6, y + 8, 8, GREEN_L)
            circle(x - 7, y + 9, 7, GREEN)
        if bulbs and i % 10 == 5:
            cols = [RED_L, GOLD, (120, 200, 240), PINK]
            c = cols[(i // 10) % 4]
            circle(x, y + 16, 15, c, 0.25)
            circle(x, y + 16, 8, c)
            circle(x - 3, y + 13, 3, WHITE)


def loaf(cx, cy, w, col=BREAD):
    ellipse(cx, cy, w / 2, w / 4.2, col)
    for dx in (-0.24, 0, 0.24):
        line(cx + dx * w - 7, cy - w / 9, cx + dx * w + 7, cy - w / 16, 5, CREAM)


def cupcake(cx, cy, s, frosting):
    poly([(cx - 26 * s, cy), (cx + 26 * s, cy), (cx + 18 * s, cy + 38 * s),
          (cx - 18 * s, cy + 38 * s)], RED)
    for dx in (-14, 0, 14):
        line(cx + dx * s, cy + 4 * s, cx + dx * 0.7 * s, cy + 34 * s, 4 * s, CREAM)
    ellipse(cx, cy - 8 * s, 30 * s, 17 * s, frosting)
    ellipse(cx, cy - 24 * s, 20 * s, 14 * s, frosting)
    circle(cx, cy - 40 * s, 8 * s, RED_L)


def gingerbread_man(cx, cy, s):
    circle(cx, cy - 30 * s, 15 * s, BREAD_D)
    rrect(cx - 14 * s, cy - 16 * s, 28 * s, 44 * s, 12 * s, BREAD_D)
    line(cx - 12 * s, cy - 6 * s, cx - 34 * s, cy + 12 * s, 13 * s, BREAD_D)
    line(cx + 12 * s, cy - 6 * s, cx + 34 * s, cy + 12 * s, 13 * s, BREAD_D)
    line(cx - 7 * s, cy + 24 * s, cx - 16 * s, cy + 50 * s, 14 * s, BREAD_D)
    line(cx + 7 * s, cy + 24 * s, cx + 16 * s, cy + 50 * s, 14 * s, BREAD_D)
    circle(cx - 5 * s, cy - 33 * s, 2.6 * s, WHITE)
    circle(cx + 5 * s, cy - 33 * s, 2.6 * s, WHITE)
    circle(cx, cy - 4 * s, 4 * s, RED_L)
    circle(cx, cy + 10 * s, 4 * s, GREEN_L)


def steam(cx, cy, s=1.0):
    for k, dx in enumerate((0,)):
        prev = None
        for i in range(25):
            t = i / 24
            x = cx + dx * s + 9 * s * math.sin(t * 4.2 + k * 2.4)
            y = cy - t * 48 * s
            if prev:
                line(prev[0], prev[1], x, y, 8 * s, WHITE, 0.16)
            prev = (x, y)


def mouse(cx, cy, s, flip=1, scarf=RED):
    # tail, body, head, ear, nose, scarf, feet: a tiny secret customer
    prev = None
    for i in range(21):
        t = i / 20
        x = cx - flip * (30 + 55 * t) * s
        y = cy + 26 * s - 34 * s * t * t
        if prev:
            line(prev[0], prev[1], x, y, 5 * s, PINK)
        prev = (x, y)
    ellipse(cx, cy, 42 * s, 34 * s, GREY)
    ellipse(cx + flip * 8 * s, cy + 12 * s, 26 * s, 20 * s, (205, 203, 210))
    circle(cx + flip * 38 * s, cy - 26 * s, 26 * s, GREY)
    circle(cx + flip * 24 * s, cy - 50 * s, 15 * s, GREY_D)
    circle(cx + flip * 24 * s, cy - 50 * s, 9 * s, PINK)
    poly([(cx + flip * 52 * s, cy - 34 * s), (cx + flip * 82 * s, cy - 20 * s),
          (cx + flip * 50 * s, cy - 10 * s)], GREY)
    circle(cx + flip * 80 * s, cy - 21 * s, 6 * s, PINK)
    circle(cx + flip * 46 * s, cy - 32 * s, 5 * s, INK)
    circle(cx + flip * 48 * s, cy - 34 * s, 2 * s, WHITE)
    for dy in (-6, 2):
        line(cx + flip * 72 * s, cy + dy * s - 16 * s,
             cx + flip * 102 * s, cy + dy * s - 20 * s, 2.5 * s, WHITE, 0.8)
    ellipse(cx + flip * 20 * s, cy - 12 * s, 20 * s, 11 * s, scarf)
    rrect(cx + flip * 6 * s - 6 * s, cy - 6 * s, 13 * s, 34 * s, 6 * s, scarf)
    line(cx + flip * 6 * s - 6 * s, cy + 22 * s, cx + flip * 6 * s + 7 * s,
         cy + 22 * s, 4 * s, CREAM)
    ellipse(cx - 18 * s, cy + 34 * s, 17 * s, 8 * s, PINK)
    ellipse(cx + flip * 24 * s, cy + 34 * s, 17 * s, 8 * s, PINK)


def paw_print(cx, cy, s, angle, col, alpha=0.75):
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(dx, dy):
        return cx + (dx * ca - dy * sa) * s, cy + (dx * sa + dy * ca) * s
    x, y = rot(0, 6)
    ellipse(x, y, 11 * s, 9 * s, col, alpha)
    for dx, dy in ((-13, -6), (-5, -12), (4, -12), (12, -6)):
        x, y = rot(dx, dy)
        circle(x, y, 5 * s, col, alpha)


def scene():
    # ---- room shell -------------------------------------------------------
    rect(0, 0, W, H, WALL)
    for i in range(9):  # soft vertical wall stripes
        rect(i * 128, 0, 64, 760, WALL_D, 0.35)
    rect(0, 748, W, 276, WOOD_D)                       # floor
    for i in range(6):
        rect(0, 748 + i * 46, W, 5, INK, 0.35)
    for i in range(12):
        line(i * 96 - 40, 1024, i * 96 + 60, 748, 4, INK, 0.25)
    ellipse(512, 500, 560, 430, (255, 196, 110), 0.16)  # warm lamplight pool

    # ---- arched night window, left ---------------------------------------
    rrect(52, 92, 252, 430, 110, WOOD_D)
    rrect(70, 110, 216, 394, 96, NIGHT)
    ellipse(178, 300, 104, 190, NIGHT_L, 0.45)
    circle(228, 186, 38, MOON)
    circle(212, 174, 34, NIGHT)
    for sx, sy, sr in ((112, 170, 4), (150, 240, 3), (104, 320, 4),
                       (250, 300, 3), (196, 392, 4), (128, 436, 3), (258, 420, 4)):
        circle(sx, sy, sr, SNOW)
        line(sx - 9, sy, sx + 9, sy, 2.5, SNOW, 0.8)
        line(sx, sy - 9, sx, sy + 9, 2.5, SNOW, 0.8)
    for i in range(52):  # falling snow, hashed scatter (no diagonal trails)
        hx = (i * 2654435761) % 997
        hy = (i * 2246822519) % 991
        circle(84 + hx % 190, 128 + hy % 350, 3.2, SNOW, 0.85)
    ellipse(140, 492, 86, 34, SNOW)
    ellipse(238, 496, 66, 28, SNOW)
    line(178, 112, 178, 502, 10, WOOD_D)
    line(72, 310, 284, 310, 10, WOOD_D)
    rect(40, 512, 276, 22, WOOD)
    # hanging CLOSED sign: nobody is supposed to be here
    line(128, 330, 150, 382, 4, GOLD)
    line(228, 330, 206, 382, 4, GOLD)
    rrect(108, 380, 140, 62, 10, CREAM)
    rrect(114, 386, 128, 50, 8, RED)
    text("CLOSED", 178, 398, 3.4, CREAM)

    # ---- clock: two in the morning ----------------------------------------
    circle(392, 168, 62, WOOD_D)
    circle(392, 168, 52, CREAM)
    for a in range(12):
        ang = a * math.pi / 6
        circle(392 + 42 * math.sin(ang), 168 - 42 * math.cos(ang), 4, INK)
    line(392, 168, 392 + 30, 168 - 22, 8, INK)   # hour hand near 2
    line(392, 168, 392, 168 - 40, 6, RED)        # minute hand on 12
    circle(392, 168, 7, RED)

    # ---- shelves of jars and loaves, right --------------------------------
    for sy in (150, 268):
        rect(700, sy + 62, 292, 16, WOOD)
        rect(700, sy + 62, 292, 5, WOOD_L)
    for jx, jc in ((736, RED_L), (792, GOLD), (848, GREEN_L)):
        rrect(jx, 168, 42, 46, 9, (222, 236, 240))
        rrect(jx + 4, 186, 34, 24, 7, jc)
        rect(jx + 2, 160, 38, 12, WOOD_D)
    loaf(930, 196, 96)
    loaf(738, 318, 88)
    loaf(826, 318, 88, BREAD_D)
    gingerbread_man(932, 282, 0.85)
    # little gingerbread house
    rrect(884, 356, 96, 76, 6, BREAD_D)
    poly([(876, 360), (932, 308), (988, 360)], RED)
    for dx in (-34, -12, 12, 34):
        circle(932 + dx, 348 - abs(dx) * 0.55, 7, WHITE)
    rrect(918, 388, 28, 44, 12, WOOD_D)
    circle(902, 384, 9, GOLD)
    circle(962, 384, 9, GOLD)

    # ---- brick oven with a fire going, right ------------------------------
    rrect(742, 452, 250, 300, 26, (150, 84, 66))
    for row in range(7):
        for colx in range(4):
            rrect(756 + colx * 60 + (row % 2) * 28, 466 + row * 40, 50, 30, 6,
                  (166, 98, 76), 0.8)
    rect(820, 356, 54, 104, (150, 84, 66))       # chimney pipe
    rect(812, 348, 70, 18, WOOD_D)
    ellipse(867, 610, 88, 104, INK)              # oven mouth
    ellipse(867, 622, 74, 88, (84, 36, 24))
    ellipse(867, 668, 62, 42, FIRE, 0.9)
    for fx, fh in ((822, 74), (852, 104), (884, 88), (912, 62)):
        poly([(fx - 20, 692), (fx, 692 - fh), (fx + 20, 692)], FIRE)
        poly([(fx - 11, 692), (fx, 692 - fh * 0.62), (fx + 11, 692)], FIRE_L)
    loaf(820, 700, 74, GOLD)
    loaf(914, 700, 74, GOLD)
    ellipse(867, 622, 120, 130, FIRE, 0.13)      # firelight halo
    rect(730, 740, 274, 18, WOOD_D)


    # ---- garlands and string lights across the top ------------------------
    garland(-10, 26, 350, 66, 58)
    garland(340, 60, 700, 30, 66)
    garland(690, 30, 1034, 70, 58)
    # wreath on the wall
    outline_ellipse(648, 152, 44, 44, 24, GREEN)
    outline_ellipse(648, 152, 44, 44, 11, GREEN_L)
    for a in range(10):
        ang = a * math.pi / 5
        circle(648 + 44 * math.cos(ang), 152 + 44 * math.sin(ang), 6, RED_L)
    poly([(648, 200), (626, 228), (648, 218), (670, 228)], RED)

    # ---- the cat, caught mid-shift ----------------------------------------
    # tail curling out from behind the counter, tip twitching up
    prev = None
    for i in range(41):
        t = i / 40
        x = 618 + 130 * t
        y = 700 - 150 * math.sin(t * math.pi * 0.72)
        if prev:
            line(prev[0], prev[1], x, y, 34 - 10 * t, CAT)
        prev = (x, y)
        if i in (10, 20, 30):
            circle(x, y, 17, CAT_D, 0.55)
    circle(748, 588, 20, CREAM)
    # body in a flour-dusted apron
    ellipse(500, 640, 138, 168, CAT)
    ellipse(500, 676, 104, 132, WHITE)                       # apron
    poly([(452, 560), (548, 560), (574, 806), (426, 806)], WHITE)
    line(452, 560, 500, 500, 13, RED)                        # apron straps
    line(548, 560, 500, 500, 13, RED)
    rrect(458, 700, 84, 58, 10, (238, 226, 206))             # apron pocket
    line(458, 700, 542, 700, 6, RED_L)
    line(528, 706, 552, 648, 11, WOOD_L)                     # spoon in pocket
    ellipse(556, 638, 15, 20, WOOD_L)
    for fx, fy in ((452, 620), (540, 648), (486, 782), (556, 760)):
        paw_print(fx, fy, 0.8, 0.4, (226, 214, 196), 0.9)    # floury paw marks
    # left arm raised: one paw pressed to the lips -- shhh
    line(408, 596, 356, 512, 52, CAT)
    line(356, 512, 448, 452, 46, CAT)
    for i in range(3):
        line(392 - i * 4, 560 - i * 26, 372 - i * 4, 548 - i * 26, 12, CAT_D)
    # right arm holding a tray of fresh gingerbread out to the customers
    line(592, 596, 686, 640, 52, CAT)
    ellipse(724, 628, 96, 20, GREY_D)
    ellipse(724, 620, 96, 20, GREY)
    gingerbread_man(676, 566, 0.8)
    gingerbread_man(728, 558, 0.9)
    gingerbread_man(780, 566, 0.8)
    steam(724, 512, 0.8)
    circle(668, 646, 30, CAT)                                # paw under tray
    circle(668, 646, 30, CAT_L, 0.35)
    # head: wide caught-in-the-act eyes
    poly([(388, 344), (392, 226), (486, 296)], CAT)          # ears
    poly([(612, 344), (608, 226), (514, 296)], CAT)
    poly([(406, 320), (410, 254), (462, 298)], PINK)
    poly([(594, 320), (590, 254), (538, 298)], PINK)
    ellipse(500, 392, 128, 112, CAT)
    ellipse(500, 436, 82, 62, CAT_L)                         # muzzle
    for dx in (-52, -18, 18, 52):                            # forehead stripes
        line(500 + dx, 292, 500 + dx * 0.9, 326, 13, CAT_D)
    for sx in (-1, 1):                                       # cheek stripes
        line(500 + sx * 112, 396, 500 + sx * 84, 404, 11, CAT_D)
        line(500 + sx * 108, 428, 500 + sx * 82, 430, 11, CAT_D)
    for sx in (-1, 1):                                       # huge round eyes
        circle(500 + sx * 52, 384, 34, WHITE)
        circle(500 + sx * 52, 388, 19, (52, 96, 60))
        circle(500 + sx * 52, 390, 10, INK)
        circle(500 + sx * 44, 378, 6, WHITE)
    line(424, 336, 470, 324, 10, INK)                         # raised brows
    line(576, 336, 530, 324, 10, INK)
    poly([(486, 428), (514, 428), (500, 444)], RED_L)        # nose
    ellipse(500, 462, 13, 16, INK)                           # small 'o' mouth
    for sx in (-1, 1):                                       # whiskers
        for dy, tilt in ((-8, -14), (4, 0), (16, 14)):
            line(500 + sx * 62, 440 + dy, 500 + sx * 152, 440 + dy + tilt,
                 4, WHITE, 0.9)
    circle(404, 442, 20, PINK, 0.55)                         # blush
    circle(596, 442, 20, PINK, 0.55)
    # chef hat, slightly askew, holly tucked in the band
    ellipse(508, 252, 104, 62, WHITE)
    circle(448, 226, 52, WHITE)
    circle(520, 206, 60, WHITE)
    circle(584, 232, 46, WHITE)
    rrect(416, 262, 184, 44, 16, (240, 236, 226))
    line(416, 292, 600, 292, 6, (214, 206, 192))
    circle(578, 284, 11, RED_L)
    circle(560, 272, 10, GREEN_L)
    circle(596, 272, 10, GREEN)
    # the shushing paw, drawn over the muzzle
    ellipse(462, 470, 30, 36, CAT)
    for dx in (-16, 0, 16):
        line(462 + dx, 442, 462 + dx, 466, 5, CAT_D)
    ellipse(462, 492, 24, 18, CAT_L)
    ellipse(296, 338, 84, 38, CREAM)
    poly([(352, 356), (430, 438), (330, 368)], CREAM)
    ellipse(296, 338, 84, 38, CREAM)
    text("SHHH!", 296, 324, 4.0, RED)

    # ---- counter across the front -----------------------------------------
    rect(28, 806, 700, 218, WOOD)
    rect(12, 782, 732, 34, WOOD_L)
    rect(12, 782, 732, 8, (214, 164, 104))
    for i in range(4):
        rrect(56 + i * 168, 846, 132, 140, 12, WOOD_D, 0.55)
        rrect(68 + i * 168, 858, 108, 116, 10, WOOD, 0.8)
    garland(30, 828, 360, 828, 44)
    garland(370, 828, 716, 828, 44)
    # goods on the counter: cake stand, cupcakes, pie, rolling pin, flour
    line(150, 782, 150, 726, 12, GREY_D)
    ellipse(150, 724, 86, 16, GREY)
    rrect(92, 664, 116, 58, 10, PINK)
    rrect(92, 664, 116, 20, 10, WHITE)
    for dx in (-38, 0, 38):
        circle(150 + dx, 652, 11, RED_L)
        circle(150 + dx - 3, 648, 4, WHITE)
    steam(150, 626, 0.7)
    cupcake(292, 730, 0.95, CREAM)
    cupcake(362, 736, 0.85, PINK)
    ellipse(612, 762, 78, 26, GREY_D)                        # pie tin
    ellipse(612, 752, 72, 24, BREAD)
    for dx in (-40, -14, 14, 40):
        line(612 + dx - 12, 740, 612 + dx + 12, 762, 8, BREAD_D)
    steam(612, 716, 0.8)
    ellipse(486, 792, 120, 13, WHITE, 0.5)                   # spilled flour
    line(432, 764, 538, 764, 26, WOOD_L)                     # rolling pin
    line(406, 764, 432, 764, 14, WOOD_D)
    line(538, 764, 564, 764, 14, WOOD_D)
    # flour sack slumped by the counter
    poly([(760, 1024), (748, 902), (786, 862), (846, 862), (876, 902),
          (868, 1024)], (226, 208, 176))
    ellipse(816, 866, 34, 16, WHITE)
    text("FLOUR", 816, 934, 3.0, WOOD_D)
    paw_print(816, 982, 1.0, 0.2, WOOD_D, 0.6)

    # tail draped over the counter edge, tip curled up
    prev = None
    for i in range(41):
        t = i / 40
        x = 652 + 66 * math.sin(t * math.pi * 0.85)
        y = 786 + 168 * t - 46 * t * t
        if prev:
            line(prev[0], prev[1], x, y, 32 - 9 * t, CAT)
        prev = (x, y)
        if i in (12, 24):
            circle(x, y, 15, CAT_D, 0.5)
    circle(706, 908, 19, CREAM)
    # chalk menu leaning on the counter front: tonight's secret special
    rrect(492, 852, 164, 140, 10, WOOD_D)
    rrect(502, 862, 144, 120, 8, (44, 62, 58))
    text("TONIGHT", 574, 874, 2.9, GOLD)
    text("WARM MILK", 574, 904, 2.5, CREAM)
    text("MOUSE PIE", 574, 930, 2.5, CREAM)
    text("SHHH...", 574, 956, 2.5, PINK)
    # rug under the secret customers
    ellipse(238, 992, 238, 38, RED, 0.75)
    ellipse(238, 992, 196, 27, (160, 52, 52), 0.8)
    ellipse(238, 992, 150, 18, GOLD, 0.35)

    # ---- secret customers: a queue of mice with a coin --------------------
    mouse(238, 928, 1.05, 1, RED)
    mouse(112, 952, 0.9, 1, GREEN)
    mouse(372, 956, 0.85, 1, (70, 110, 180))
    circle(330, 902, 17, GOLD)                               # coin held up high
    circle(330, 902, 12, (255, 220, 120))
    text("1", 330, 894, 2.2, WOOD_D)
    line(316, 934, 326, 916, 9, GREY)
    # floury paw-print trail sneaking across the floor
    for i, (px, py) in enumerate(((452, 1002), (676, 1004), (722, 976),
                                  (700, 1012))):
        paw_print(px, py, 0.95, -0.5 if i % 2 else 0.3, WHITE, 0.55)
    # small Christmas tree in the corner by the oven
    poly([(958, 1024), (958, 962), (986, 962), (986, 1024)], WOOD_D)
    for ty, tw in ((986, 74), (916, 60), (852, 44)):
        poly([(972 - tw, ty), (972 + tw, ty), (972, ty - 92)], GREEN)
    for ox, oy, oc in ((-38, 950, RED_L), (30, 930, GOLD), (-20, 884, PINK),
                       (22, 862, RED_L), (0, 820, GOLD)):
        circle(972 + ox, oy, 9, oc)
    poly([(972, 736), (980, 758), (1002, 758), (984, 772), (990, 794),
          (972, 780), (954, 794), (960, 772), (942, 758), (964, 758)], GOLD)
    # vignette to keep the edges night-quiet
    for i in range(26):
        a = 0.028
        rect(0, i * 3, W, 3, (20, 10, 16), a)
        rect(0, H - (i + 1) * 3, W, 3, (20, 10, 16), a)
        rect(i * 3, 0, 3, H, (20, 10, 16), a)
        rect(W - (i + 1) * 3, 0, 3, H, (20, 10, 16), a)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    scene()
    os.makedirs("/output", exist_ok=True)
    size = write_png("/output/entry.png")
    print(f"wrote /output/entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
