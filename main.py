#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Flat-shape 1024x1024 PNG. An orange cat sits bolt upright with a tilted gold
halo, huge blameless eyes and one paw raised in a "who, me?" wave. Beside it
a birthday cake lies toppled on its plate, a picture frame hangs crooked on
the wall, and a trail of white frosting pawprints curves across the rug from
the wreck straight to the cat's feet. The raised paw, one cheek and the chin
are still coated in frosting. No caption: the pawprints solve the crime.
"""

import math
import os

from PIL import Image, ImageDraw

S = 2  # supersample factor, downscaled at the end for clean edges
W = H = 1024 * S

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


def sc(v):
    return v * S


def ellipse(d, cx, cy, rx, ry, fill, outline=None, width=1):
    d.ellipse([sc(cx - rx), sc(cy - ry), sc(cx + rx), sc(cy + ry)],
              fill=fill, outline=outline, width=sc(width))


def circle(d, cx, cy, r, fill, outline=None, width=1):
    ellipse(d, cx, cy, r, r, fill, outline, width)


def rrect(d, x0, y0, x1, y1, r, fill, outline=None, width=1):
    d.rounded_rectangle([sc(x0), sc(y0), sc(x1), sc(y1)], radius=sc(r),
                        fill=fill, outline=outline, width=sc(width))


def poly(d, pts, fill, outline=None, width=1):
    d.polygon([(sc(x), sc(y)) for x, y in pts], fill=fill,
              outline=outline, width=sc(width))


def line(d, pts, fill, width):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill, width=sc(width),
           joint="curve")


def pawprint(d, cx, cy, size, angle_deg, fill):
    """One frosting pawprint: main pad plus four toe beans, rotated."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)

    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca

    pad = [rot(size * math.cos(t), size * 0.82 * math.sin(t))
           for t in [i * math.pi / 24 for i in range(48)]]
    poly(d, pad, fill)
    for dx, dy, r in [(-0.95, -0.95, 0.34), (-0.34, -1.25, 0.38),
                      (0.34, -1.25, 0.38), (0.95, -0.95, 0.34)]:
        tx, ty = rot(dx * size, dy * size)
        circle(d, tx, ty, r * size, fill)


def draw_cake_layer():
    """The toppled cake on its own layer, rotated when pasted."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # plate
    ellipse(d, 250, 852, 186, 36, (205, 216, 222))
    ellipse(d, 250, 843, 186, 36, (238, 244, 246))
    # two cake layers
    poly(d, [(122, 838), (140, 700), (362, 700), (380, 838)], CAKE_DEEP)
    poly(d, [(140, 700), (362, 700), (368, 762), (134, 762)], FROSTING)
    poly(d, [(134, 762), (368, 762), (380, 838), (122, 838)], CAKE_PINK)
    # wedge torn out of the near-right side, sponge showing
    poly(d, [(288, 706), (368, 722), (356, 826), (292, 812)], SPONGE)
    poly(d, [(288, 706), (368, 722), (362, 762), (290, 750)], FROSTING)
    line(d, [(288, 706), (292, 812)], CAKE_DEEP, 7)
    # frosting drips down the front
    for x, ln in [(162, 52), (204, 78), (246, 46), (276, 64)]:
        rrect(d, x, 748, x + 24, 748 + ln, 12, FROSTING)
    # cherries along the top
    for cx, cy in [(182, 692), (250, 686), (318, 690)]:
        circle(d, cx, cy, 18, CHERRY)
        circle(d, cx - 6, cy - 6, 5, (240, 120, 140))
    # one candle still upright, flame out, smoke curling
    rrect(d, 216, 596, 236, 688, 7, (84, 160, 220))
    rrect(d, 216, 620, 236, 636, 4, FROSTING)
    rrect(d, 216, 652, 236, 668, 4, FROSTING)
    line(d, [(226, 590), (216, 566), (234, 546), (224, 522)],
         (200, 216, 220), 7)
    # second candle knocked flat across the top
    poly(d, [(282, 664), (366, 622), (378, 640), (294, 684)], GOLD)
    poly(d, [(318, 648), (334, 640), (342, 656), (326, 664)], FROSTING)
    return layer.rotate(-15, center=(sc(250), sc(845)),
                        resample=Image.BICUBIC)


def draw_scene():
    img = Image.new("RGB", (W, H), WALL)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- room ------------------------------------------------------------
    d.rectangle([0, 0, W, sc(688)], fill=WALL)
    d.rectangle([0, sc(660), W, sc(688)], fill=(13, 44, 50))
    d.rectangle([0, sc(688), W, H], fill=FLOOR)
    for y in range(748, 1024, 66):
        d.line([0, sc(y), W, sc(y)], fill=FLOOR_LINE, width=sc(4))
    ellipse(d, 690, 500, 322, 322, WALL_LIGHT)  # pool of light, cat side

    # crooked picture frame on the wall (collateral damage)
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(frame)
    rrect(fd, 96, 150, 330, 330, 8, (150, 104, 52))
    rrect(fd, 114, 168, 312, 312, 4, (196, 222, 226))
    circle(fd, 262, 214, 26, GOLD)                       # painted sun
    poly(fd, [(114, 312), (196, 238), (262, 312)], (96, 150, 96))
    poly(fd, [(206, 312), (272, 252), (312, 312)], (74, 128, 80))
    frame = frame.rotate(13, center=(sc(213), sc(240)),
                         resample=Image.BICUBIC)
    img.paste(frame, (0, 0), frame)
    d = ImageDraw.Draw(img, "RGBA")
    circle(d, 213, 138, 7, (190, 200, 204))              # the nail it hangs by

    # rug: dark red oval so the white pawprints shout
    ellipse(d, 512, 884, 486, 128, RUG_RING)
    ellipse(d, 512, 884, 452, 112, RUG)

    # ---- cake wreck -------------------------------------------------------
    ellipse(d, 262, 880, 212, 42, FROSTING)              # spilled frosting
    ellipse(d, 140, 862, 96, 30, FROSTING)
    ellipse(d, 392, 866, 88, 28, FROSTING)
    cake = draw_cake_layer()
    img.paste(cake, (0, 0), cake)
    d = ImageDraw.Draw(img, "RGBA")
    circle(d, 468, 902, 19, CHERRY)                      # escaped cherry
    circle(d, 461, 895, 6, (240, 120, 140))
    line(d, [(468, 885), (488, 862)], (90, 140, 70), 5)
    circle(d, 118, 916, 14, CHERRY)                      # and another
    circle(d, 113, 911, 4, (240, 120, 140))

    # ---- the cat ----------------------------------------------------------
    cx = 692
    # tail curled around the front of the base
    line(d, [(cx + 168, 852), (cx + 196, 762), (cx + 176, 676),
             (cx + 126, 628)], FUR_DARK, 52)
    line(d, [(cx + 126, 628), (cx + 100, 600)], FUR, 48)
    # haunches and body
    ellipse(d, cx - 116, 796, 88, 106, FUR)
    ellipse(d, cx + 116, 796, 88, 106, FUR)
    poly(d, [(cx - 126, 888), (cx - 102, 566), (cx + 102, 566),
             (cx + 126, 888)], FUR)
    ellipse(d, cx, 574, 110, 64, FUR)
    ellipse(d, cx, 884, 130, 40, FUR)
    poly(d, [(cx - 60, 598), (cx + 60, 598), (cx + 38, 838),
             (cx - 38, 838)], CREAM)                     # chest bib
    ellipse(d, cx, 598, 60, 28, CREAM)
    for sx, sy in [(cx - 110, 646), (cx - 116, 706), (cx + 110, 646),
                   (cx + 116, 706)]:
        line(d, [(sx, sy), (sx + (26 if sx < cx else -26), sy + 12)],
             FUR_DARK, 13)
    # tail across the front paws
    line(d, [(cx - 168, 886), (cx - 70, 918), (cx + 80, 918),
             (cx + 170, 882)], FUR, 56)
    for tx in (cx - 104, cx - 36, cx + 40, cx + 108):
        line(d, [(tx, 890), (tx + 8, 930)], FUR_DARK, 14)

    # planted front leg
    rrect(d, cx - 82, 722, cx - 32, 886, 24, FUR)
    ellipse(d, cx - 57, 888, 42, 22, FUR)
    for tx in (cx - 76, cx - 57, cx - 38):
        line(d, [(tx, 876), (tx, 894)], FUR_DARK, 5)
    # raised leg: the "who, me?" wave, paw beside the cheek
    line(d, [(cx + 72, 716), (cx + 140, 618)], FUR, 52)
    ellipse(d, cx + 152, 588, 44, 52, FUR)
    for bx, by in [(cx + 126, 578), (cx + 152, 568), (cx + 178, 578)]:
        circle(d, bx, by, 12, PINK)                      # toe beans
    ellipse(d, cx + 152, 604, 18, 14, PINK)              # main pad
    ellipse(d, cx + 152, 552, 34, 18, FROSTING)          # frosting cap
    circle(d, cx + 128, 560, 12, FROSTING)
    circle(d, cx + 176, 560, 12, FROSTING)
    circle(d, cx + 154, 676, 9, FROSTING)                # falling drip
    circle(d, cx + 156, 712, 6, FROSTING)

    # ears
    poly(d, [(cx - 116, 410), (cx - 126, 288), (cx - 32, 358)], FUR)
    poly(d, [(cx + 116, 410), (cx + 126, 288), (cx + 32, 358)], FUR)
    poly(d, [(cx - 102, 390), (cx - 108, 322), (cx - 50, 364)], PINK)
    poly(d, [(cx + 102, 390), (cx + 108, 322), (cx + 50, 364)], PINK)
    # head
    ellipse(d, cx, 460, 142, 122, FUR)
    ellipse(d, cx - 96, 512, 58, 48, FUR)
    ellipse(d, cx + 96, 512, 58, 48, FUR)
    for dx in (-44, 0, 44):
        line(d, [(cx + dx, 354), (cx + dx, 386)], FUR_DARK, 12)
    ellipse(d, cx, 522, 76, 50, CREAM)                   # muzzle
    # huge blameless eyes, straight at the viewer
    for ex in (cx - 56, cx + 56):
        circle(d, ex, 460, 35, (255, 255, 255))
        circle(d, ex, 462, 28, (62, 150, 84))
        circle(d, ex, 462, 13, (24, 24, 28))
        circle(d, ex - 9, 450, 8, (255, 255, 255))
        circle(d, ex + 10, 474, 4, (255, 255, 255))
    line(d, [(cx - 88, 410), (cx - 56, 398), (cx - 26, 410)], FUR_DARK, 9)
    line(d, [(cx + 26, 410), (cx + 56, 398), (cx + 88, 410)], FUR_DARK, 9)
    # prim little nose and mouth
    poly(d, [(cx - 15, 510), (cx + 15, 510), (cx, 528)], (232, 110, 130))
    line(d, [(cx, 528), (cx, 538)], (150, 84, 60), 5)
    d.arc([sc(cx - 34), sc(522), sc(cx), sc(556)], 15, 165,
          fill=(150, 84, 60), width=sc(5))
    d.arc([sc(cx), sc(522), sc(cx + 34), sc(556)], 15, 165,
          fill=(150, 84, 60), width=sc(5))
    # frosting evidence on cheek and chin (nose stays clean and innocent)
    circle(d, cx - 92, 530, 14, FROSTING)
    circle(d, cx - 78, 546, 8, FROSTING)
    circle(d, cx + 20, 560, 10, FROSTING)
    # whiskers
    for sx, sy, ex, ey in [(cx - 70, 518, cx - 180, 498),
                           (cx - 72, 534, cx - 182, 538),
                           (cx - 68, 548, cx - 170, 574),
                           (cx + 70, 518, cx + 180, 498),
                           (cx + 72, 534, cx + 182, 538),
                           (cx + 68, 548, cx + 170, 574)]:
        line(d, [(sx, sy), (ex, ey)], (245, 240, 230), 5)

    # halo, slipped rakishly to one side
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([sc(cx - 94), sc(246), sc(cx + 94), sc(302)],
               outline=GOLD + (255,), width=sc(17))
    halo = halo.rotate(10, center=(sc(cx), sc(274)), resample=Image.BICUBIC)
    img.paste(halo, (0, 0), halo)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- THE CLUE: frosting pawprints, cake -> cat's feet ----------------
    # drawn last, in the foreground on the rug, big enough for a thumbnail
    trail = [(428, 896, 34, 82), (508, 946, 36, 98), (584, 902, 36, 78),
             (650, 950, 38, 96)]
    for px, py, size, ang in trail:
        pawprint(d, px, py, size, ang, FROSTING)
    # final print half under the planted paw, frosting squelching out
    ellipse(d, cx - 57, 902, 52, 20, FROSTING)
    ellipse(d, cx - 57, 890, 42, 18, FUR)
    for tx in (cx - 76, cx - 57, cx - 38):
        line(d, [(tx, 880), (tx, 896)], FUR_DARK, 5)

    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img = draw_scene()
    img.save(out, "PNG", optimize=True)
    size = os.path.getsize(out)
    assert img.size == (1024, 1024), img.size
    assert size <= 1024 * 1024, size
    print(f"wrote {out}: 1024x1024 PNG, {size} bytes")


if __name__ == "__main__":
    main()
