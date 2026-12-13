#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Flat-shape 1024x1024 PNG, drawn with the Python standard library only
(no Pillow: the grader's pinned python3.13 image has no third-party
packages, so this file rasterises shapes itself and encodes the PNG
with zlib/struct). An orange cat sits bolt upright with a tilted gold
halo, huge blameless eyes and one paw raised in a "who, me?" wave.
Beside it a birthday cake lies toppled on its plate, a picture frame
hangs crooked on the wall, and a trail of white frosting pawprints
curves across the rug from the wreck straight to the cat's feet. The
raised paw, one cheek and the chin are still coated in frosting.
No caption: the pawprints solve the crime.
"""

import binascii
import math
import os
import struct
import zlib

S = 2  # supersample factor, box-downscaled at the end for clean edges
SIZE = 1024
W = H = SIZE * S

WALL = (18, 58, 66)
WALL_LIGHT = (26, 78, 88)
FLOOR = (74, 47, 32)
FLOOR_LINE = (58, 36, 23)
RUG = (122, 36, 44)
RUG_RING = (150, 54, 60)
FROSTING = (250, 244, 230)
CAKE_PINK = (238, 150, 172)
CAKE_DEEP = (224, 116, 146)
SPONGE = (252, 226, 196)
CHERRY = (196, 30, 52)
FUR = (238, 138, 44)
FUR_DARK = (206, 104, 28)
CREAM = (252, 238, 214)
PINK = (244, 183, 197)
GOLD = (250, 204, 72)
WHITE = (255, 255, 255)


class Canvas:
    """RGB raster at supersampled resolution; scanline shape fills."""

    def __init__(self, color):
        self.rows = [bytearray(bytes(color) * W) for _ in range(H)]

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        self.rows[y][x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S)):
            self.span(y, int(x0 * S), int(x1 * S) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        y_lo = max(0, int((cy - ry) * S))
        y_hi = min(H - 1, int((cy + ry) * S))
        for y in range(y_lo, y_hi + 1):
            dy = ((y + 0.5) / S - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self.span(y, int((cx - dx) * S), int((cx + dx) * S), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        y_lo = max(0, int(min(ys) * S))
        y_hi = min(H - 1, int(max(ys) * S))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            fy = (y + 0.5) / S
            nodes = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if (yy0 <= fy < yy1) or (yy1 <= fy < yy0):
                    nodes.append(x0 + (fy - yy0) * (x1 - x0) / (yy1 - yy0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i] * S), int(nodes[i + 1] * S), color)

    def line(self, pts, color, width):
        r = width / 2.0
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / max(1.0, r / 2.0)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, color)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)]:
            self.circle(cx, cy, r, color)

    def downscale(self):
        """Box-average the 2x supersample down to 1024x1024 rows."""
        out = []
        for y in range(SIZE):
            r0 = self.rows[2 * y]
            r1 = self.rows[2 * y + 1]
            row = bytearray(SIZE * 3)
            for x in range(SIZE):
                i = x * 6
                o = x * 3
                row[o] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
                row[o + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
                row[o + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
            out.append(bytes(row))
        return out


def rot(pts, cx, cy, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa,
             cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def ellipse_pts(cx, cy, rx, ry, n=72):
    return [(cx + rx * math.cos(2 * math.pi * i / n),
             cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def pawprint(c, cx, cy, size, angle_deg, color):
    """One frosting pawprint: main pad plus four toe beans, rotated."""
    pad = [(cx + size * 1.05 * math.cos(t), cy + size * 0.8 * math.sin(t))
           for t in [i * math.pi / 24 for i in range(48)]]
    c.polygon(rot(pad, cx, cy, angle_deg), color)
    for dx, dy, r in [(-0.82, -0.78, 0.27), (-0.28, -1.02, 0.30),
                      (0.28, -1.02, 0.30), (0.82, -0.78, 0.27)]:
        tx, ty = rot([(cx + dx * size, cy + dy * size)], cx, cy, angle_deg)[0]
        c.circle(tx, ty, r * size, color)


def draw_cake(c):
    """Toppled two-layer birthday cake, tilted -15 degrees on its plate."""
    cx, cy, deg = 250, 845, -15

    def P(pts):
        return rot(pts, cx, cy, deg)

    def E(ex, ey, rx, ry, color):
        c.polygon(P(ellipse_pts(ex, ey, rx, ry)), color)

    def C(ex, ey, r, color):
        px, py = P([(ex, ey)])[0]
        c.circle(px, py, r, color)

    E(250, 852, 186, 36, (205, 216, 222))          # plate
    E(250, 843, 186, 36, (238, 244, 246))
    c.polygon(P([(122, 838), (140, 700), (362, 700), (380, 838)]), CAKE_DEEP)
    c.polygon(P([(140, 700), (362, 700), (368, 762), (134, 762)]), FROSTING)
    c.polygon(P([(134, 762), (368, 762), (380, 838), (122, 838)]), CAKE_PINK)
    # wedge torn out of the near-right side, sponge showing
    c.polygon(P([(288, 706), (368, 722), (356, 826), (292, 812)]), SPONGE)
    c.polygon(P([(288, 706), (368, 722), (362, 762), (290, 750)]), FROSTING)
    c.line(P([(288, 706), (292, 812)]), CAKE_DEEP, 7)
    for x, ln in [(162, 52), (204, 78), (246, 46), (276, 64)]:
        c.polygon(P([(x, 748), (x + 24, 748), (x + 24, 748 + ln),
                     (x, 748 + ln)]), FROSTING)    # frosting drips
        C(x + 12, 748 + ln, 12, FROSTING)
    for ex, ey in [(182, 692), (250, 686), (318, 690)]:
        C(ex, ey, 18, CHERRY)                      # cherries along the top
        C(ex - 6, ey - 6, 5, (240, 120, 140))
    # one candle still upright, flame out, smoke curling
    c.polygon(P([(216, 596), (236, 596), (236, 688), (216, 688)]),
              (84, 160, 220))
    for sy in (620, 652):
        c.polygon(P([(216, sy), (236, sy), (236, sy + 16), (216, sy + 16)]),
                  FROSTING)
    c.line(P([(226, 590), (216, 566), (234, 546), (224, 522)]),
           (200, 216, 220), 7)
    # second candle knocked flat across the top
    c.polygon(P([(282, 664), (366, 622), (378, 640), (294, 684)]), GOLD)
    c.polygon(P([(318, 648), (334, 640), (342, 656), (326, 664)]), FROSTING)


def draw_scene():
    c = Canvas(WALL)

    # ---- room -------------------------------------------------------------
    c.rect(0, 0, 1024, 688, WALL)
    c.rect(0, 660, 1024, 688, (13, 44, 50))
    c.rect(0, 688, 1024, 1024, FLOOR)
    for y in range(748, 1024, 66):
        c.line([(0, y), (1024, y)], FLOOR_LINE, 4)
    c.ellipse(690, 500, 322, 322, WALL_LIGHT)      # pool of light, cat side

    # crooked picture frame on the wall (collateral damage), tilted 13 deg
    fx, fy = 213, 240

    def F(pts):
        return rot(pts, fx, fy, 13)

    c.polygon(F([(96, 150), (330, 150), (330, 330), (96, 330)]), (150, 104, 52))
    c.polygon(F([(114, 168), (312, 168), (312, 312), (114, 312)]),
              (196, 222, 226))
    sx, sy = F([(262, 214)])[0]
    c.circle(sx, sy, 26, GOLD)                     # painted sun
    c.polygon(F([(114, 312), (196, 238), (262, 312)]), (96, 150, 96))
    c.polygon(F([(206, 312), (272, 252), (312, 312)]), (74, 128, 80))
    c.circle(213, 138, 7, (190, 200, 204))         # the nail it hangs by

    # rug: dark red oval so the white pawprints shout
    c.ellipse(512, 884, 486, 128, RUG_RING)
    c.ellipse(512, 884, 452, 112, RUG)

    # ---- cake wreck --------------------------------------------------------
    c.ellipse(262, 880, 212, 42, FROSTING)         # spilled frosting
    c.ellipse(140, 862, 96, 30, FROSTING)
    c.ellipse(392, 866, 88, 28, FROSTING)
    draw_cake(c)
    c.circle(468, 902, 19, CHERRY)                 # escaped cherry
    c.circle(461, 895, 6, (240, 120, 140))
    c.line([(468, 885), (488, 862)], (90, 140, 70), 5)
    c.circle(118, 916, 14, CHERRY)                 # and another
    c.circle(113, 911, 4, (240, 120, 140))

    # ---- the cat -----------------------------------------------------------
    cx = 692
    c.line([(cx + 168, 852), (cx + 196, 762), (cx + 176, 676),
            (cx + 126, 628)], FUR_DARK, 52)        # tail up the side
    c.line([(cx + 126, 628), (cx + 100, 600)], FUR, 48)
    c.ellipse(cx - 116, 796, 88, 106, FUR)         # haunches
    c.ellipse(cx + 116, 796, 88, 106, FUR)
    c.polygon([(cx - 126, 888), (cx - 102, 566), (cx + 102, 566),
               (cx + 126, 888)], FUR)              # body
    c.ellipse(cx, 574, 110, 64, FUR)
    c.ellipse(cx, 884, 130, 40, FUR)
    c.polygon([(cx - 60, 598), (cx + 60, 598), (cx + 38, 826),
               (cx - 38, 826)], CREAM)             # chest bib
    c.ellipse(cx, 598, 60, 28, CREAM)
    c.ellipse(cx, 826, 38, 22, CREAM)
    for sx, sy in [(cx - 110, 646), (cx - 116, 706), (cx + 110, 646),
                   (cx + 116, 706)]:
        c.line([(sx, sy), (sx + (26 if sx < cx else -26), sy + 12)],
               FUR_DARK, 13)                       # flank stripes
    c.line([(cx - 168, 886), (cx - 70, 918), (cx + 80, 918),
            (cx + 170, 882)], FUR, 56)             # tail across front paws
    for tx in (cx - 104, cx - 36, cx + 40, cx + 108):
        c.line([(tx, 890), (tx + 8, 930)], FUR_DARK, 14)

    c.rrect(cx - 82, 722, cx - 32, 886, 24, FUR)   # planted front leg
    c.ellipse(cx - 57, 888, 42, 22, FUR)
    for tx in (cx - 76, cx - 57, cx - 38):
        c.line([(tx, 876), (tx, 894)], FUR_DARK, 5)
    # raised leg: the "who, me?" wave, paw beside the cheek
    c.line([(cx + 72, 716), (cx + 140, 618)], FUR, 52)
    c.ellipse(cx + 152, 588, 44, 52, FUR)
    for bx, by in [(cx + 126, 578), (cx + 152, 568), (cx + 178, 578)]:
        c.circle(bx, by, 12, PINK)                 # toe beans
    c.ellipse(cx + 152, 604, 18, 14, PINK)         # main pad
    c.ellipse(cx + 152, 552, 34, 18, FROSTING)     # frosting cap
    c.circle(cx + 128, 560, 12, FROSTING)
    c.circle(cx + 176, 560, 12, FROSTING)
    c.circle(cx + 154, 676, 9, FROSTING)           # falling drip
    c.circle(cx + 156, 712, 6, FROSTING)

    c.polygon([(cx - 116, 410), (cx - 126, 288), (cx - 32, 358)], FUR)
    c.polygon([(cx + 116, 410), (cx + 126, 288), (cx + 32, 358)], FUR)
    c.polygon([(cx - 102, 390), (cx - 108, 322), (cx - 50, 364)], PINK)
    c.polygon([(cx + 102, 390), (cx + 108, 322), (cx + 50, 364)], PINK)
    c.ellipse(cx, 460, 142, 122, FUR)              # head
    c.ellipse(cx - 96, 512, 58, 48, FUR)
    c.ellipse(cx + 96, 512, 58, 48, FUR)
    for dx in (-44, 0, 44):
        c.line([(cx + dx, 354), (cx + dx, 386)], FUR_DARK, 12)
    c.ellipse(cx, 522, 76, 50, CREAM)              # muzzle
    for ex in (cx - 56, cx + 56):                  # huge blameless eyes
        c.circle(ex, 460, 35, WHITE)
        c.circle(ex, 462, 28, (62, 150, 84))
        c.circle(ex, 462, 13, (24, 24, 28))
        c.circle(ex - 9, 450, 8, WHITE)
        c.circle(ex + 10, 474, 4, WHITE)
    c.line([(cx - 88, 410), (cx - 56, 398), (cx - 26, 410)], FUR_DARK, 9)
    c.line([(cx + 26, 410), (cx + 56, 398), (cx + 88, 410)], FUR_DARK, 9)
    c.polygon([(cx - 15, 510), (cx + 15, 510), (cx, 528)],
              (232, 110, 130))                     # prim little nose
    c.line([(cx, 528), (cx, 538)], (150, 84, 60), 5)
    for mx in (cx - 17, cx + 17):                  # mouth arcs
        arc = [(mx + 17 * math.cos(math.radians(a)),
                539 + 17 * math.sin(math.radians(a)))
               for a in range(15, 166, 10)]
        c.line(arc, (150, 84, 60), 5)
    c.circle(cx - 92, 530, 14, FROSTING)           # frosting on cheek/chin
    c.circle(cx - 78, 546, 8, FROSTING)
    c.circle(cx + 20, 560, 10, FROSTING)
    for sx, sy, ex, ey in [(cx - 70, 518, cx - 180, 498),
                           (cx - 72, 534, cx - 182, 538),
                           (cx - 68, 548, cx - 170, 574),
                           (cx + 70, 518, cx + 180, 498),
                           (cx + 72, 534, cx + 182, 538),
                           (cx + 68, 548, cx + 170, 574)]:
        c.line([(sx, sy), (ex, ey)], (245, 240, 230), 5)   # whiskers

    # halo, slipped rakishly to one side: thick tilted ellipse ring
    ring = ellipse_pts(cx, 274, 94, 28, 96)
    ring = rot(ring, cx, 274, 10)
    c.line(ring + [ring[0]], GOLD, 17)

    # ---- THE CLUE: frosting pawprints, cake -> cat's feet -----------------
    for px, py, size, ang in [(462, 924, 32, 64), (536, 956, 33, 82),
                              (608, 918, 33, 62)]:
        pawprint(c, px, py, size, ang, FROSTING)
    c.ellipse(cx - 57, 904, 54, 20, FROSTING)      # squelch under paw
    c.ellipse(cx - 57, 890, 42, 19, FUR)

    return c.downscale()


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if out_dir:
        out = os.path.join(out_dir, "entry.png")
    else:
        out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    data = png_bytes(draw_scene())
    assert len(data) <= 1024 * 1024, len(data)
    with open(out, "wb") as fh:
        fh.write(data)
    os.chmod(out, 0o644)
    print(f"wrote {out}: 1024x1024 PNG, {len(data)} bytes")


if __name__ == "__main__":
    main()
