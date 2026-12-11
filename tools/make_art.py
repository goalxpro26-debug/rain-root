#!/usr/bin/env python3
"""Rain Root - all art drawn in code with PIL. No AI images, no
downloads. Embroidery style: stitched black-and-white field with
dashed stitch lines, ONE accent - the big red stall umbrella - plus
warm orange tubers as the only other warm color. The thumbnail is
one big shape: the red umbrella over the field.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(os.path.dirname(HERE), "art")
os.makedirs(ART, exist_ok=True)

rng = random.Random(20261204)

OUT = (28, 26, 34, 255)
WHITE = (245, 242, 230, 255)
GOLD = (255, 205, 60, 255)
RED = (200, 30, 30, 255)
RED_DK = (150, 20, 20, 255)
ORANGE = (235, 130, 40, 255)
SKIN = (200, 200, 200, 255)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def save(img, name):
    p = os.path.join(ART, name)
    img.save(p, "PNG")
    print("wrote", p, img.size)


def circle(d, cx, cy, r, fill, outline=None, width=1):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill,
              outline=outline, width=width)


def rrect(d, box, rad, fill, outline=None, width=1):
    d.rounded_rectangle(box, radius=rad, fill=fill, outline=outline, width=width)


def stitch_rect(d, box, col=(60, 60, 66, 255), dash=7, gap=5, width=2):
    """Dashed stitch outline around a rectangle (embroidery)."""
    x0, y0, x1, y1 = box
    def dashes(xa, ya, xb, yb):
        length = math.hypot(xb - xa, yb - ya)
        n = int(length / (dash + gap))
        for i in range(n + 1):
            t0 = i * (dash + gap) / length
            t1 = min(1.0, t0 + dash / length)
            d.line([(xa + (xb - xa) * t0, ya + (yb - ya) * t0),
                    (xa + (xb - xa) * t1, ya + (yb - ya) * t1)],
                   fill=col, width=width)
    dashes(x0, y0, x1, y0)
    dashes(x1, y0, x1, y1)
    dashes(x1, y1, x0, y1)
    dashes(x0, y1, x0, y0)


def background():
    W, H = 1136, 640
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Black-and-white field: pale gray ground, darker toward the top.
    for y in range(H):
        t = y / H
        c = int(228 - 26 * t)
        d.line([(0, y), (W, y)], fill=(c, c, c + 4, 255))
    # Faint stitch grid across the whole field.
    for x in range(0, W, 130):
        for y in range(0, H, 12):
            d.line([(x, y), (x, y + 6)], fill=(150, 150, 155, 255), width=2)
    for y in range(0, H, 122):
        for x in range(0, W, 12):
            d.line([(x, y), (x + 6, y)], fill=(150, 150, 155, 255), width=2)
    # ---- Border fence along the left edge (stitched posts + wire).
    for y in range(80, H - 40, 64):
        d.line([(18, y), (18, y + 40)], fill=(90, 90, 96, 255), width=5)
    for y in (120, 200, 280, 360, 440, 520):
        d.line([(18, y), (44, y)], fill=(120, 120, 126, 255), width=3)
    # ---- A dirt path from the bottom edge to the stall (right side).
    d.polygon([(880, 640), (940, 640), (1000, 470), (1060, 470),
               (1000, 640)], fill=(205, 198, 188, 255))
    for i in range(14):
        x = 900 + i * 8
        y = 640 - i * 12
        d.ellipse([x, y, x + 6, y + 4], fill=(170, 162, 150, 255))
    # ---- Distant Himalayan ridge, top edge (black silhouette).
    ridge = [(0, 90), (80, 40), (150, 80), (230, 30), (320, 78),
             (410, 45), (500, 82), (600, 38), (700, 80), (800, 48),
             (900, 82), (1000, 42), (1080, 76), (1136, 55), (1136, 0),
             (0, 0)]
    d.polygon(ridge, fill=(52, 52, 58, 255))
    # Snow caps on the peaks (white stitch dashes).
    for cx, cy in ((230, 30), (600, 38), (1000, 42)):
        d.polygon([(cx - 26, cy + 26), (cx, cy), (cx + 26, cy + 26)],
                  fill=(245, 245, 248, 255))
    # ---- Rain clouds (gray blobs) along the top.
    for cx, cy, r in ((180, 110, 42), (520, 100, 52), (880, 105, 46)):
        d.ellipse([cx - r, cy - r // 2, cx + r, cy + r // 2],
                  fill=(120, 122, 130, 255), outline=(80, 82, 90, 255), width=2)
        d.ellipse([cx - r // 2, cy - r // 2 - 14, cx + r // 2, cy + r // 2 - 6],
                  fill=(140, 142, 150, 255))
    # ---- Scattered pebbles and grass tufts (gray, stitched).
    for _ in range(90):
        x = rng.randint(50, 820)
        y = rng.randint(110, H - 10)
        s = rng.randint(2, 5)
        d.ellipse([x, y, x + s, y + s // 2 + 1], fill=(140, 140, 146, 200))
    for _ in range(24):
        x = rng.randint(50, 820)
        y = rng.randint(110, H - 20)
        for dx in (-4, 0, 4):
            d.line([(x + dx, y), (x + dx, y - 8)], fill=(110, 110, 116, 255), width=2)
    # ---- Stall area ground (right side, slightly darker mat).
    d.rectangle([850, 60, 1120, 640], fill=(200, 198, 192, 255))
    stitch_rect(d, [852, 62, 1118, 638], (120, 120, 126, 255))
    save(img, "background.png")


def plot():
    """A field plot, 118x110: dark soil square with a stitched
    border and furrow lines. Tinted by the game when dug."""
    W, H = 118, 110
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rrect(d, [4, 4, W - 4, H - 4], 8, (96, 84, 70, 255), OUT, 3)
    # Furrows: horizontal ridges.
    for y in range(20, H - 8, 16):
        d.line([(10, y), (W - 10, y)], fill=(74, 62, 50, 255), width=4)
        d.line([(10, y + 4), (W - 10, y + 4)], fill=(120, 106, 88, 255), width=2)
    # Stitch dashes on the border.
    stitch_rect(d, [8, 8, W - 8, H - 8], (220, 210, 190, 255), dash=6, gap=5)
    # A few soil clods.
    for _ in range(8):
        x = rng.randint(14, W - 20)
        y = rng.randint(14, H - 16)
        d.ellipse([x, y, x + 6, y + 4], fill=(70, 58, 46, 255))
    save(img, "plot.png")


def mark():
    """Probe mark, 64x64: a stitched ring with a centre dot. The
    game tints it: gray-blue COLD, orange WARM, red HOT."""
    W, H = 64, 64
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for a in range(0, 360, 30):
        x0 = 32 + 24 * math.cos(math.radians(a))
        y0 = 32 + 24 * math.sin(math.radians(a))
        x1 = 32 + 28 * math.cos(math.radians(a))
        y1 = 32 + 28 * math.sin(math.radians(a))
        d.line([(x0, y0), (x1, y1)], fill=(255, 255, 255, 255), width=4)
    d.ellipse([10, 10, 54, 54], outline=(255, 255, 255, 255), width=3)
    circle(d, 32, 32, 7, (255, 255, 255, 255))
    save(img, "mark.png")


def umbrella():
    """The big red stall umbrella, 300x120: the ONE big red shape.
    Alternating red panels with white stitch seams and a pole."""
    W, H = 300, 120
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Canopy: half-dome, alternating red / darker red panels.
    for i in range(8):
        x0 = 10 + i * 35
        x1 = x0 + 35
        col = RED if i % 2 == 0 else RED_DK
        d.pieslice([10, 10, 290, 210], 180 + i * 22.5, 180 + (i + 1) * 22.5,
                   fill=col, outline=OUT)
    # Scalloped edge.
    for i in range(8):
        cx = 10 + i * 35 + 17
        d.pieslice([cx - 18, 88, cx + 18, 124], 0, 180,
                   fill=RED if i % 2 == 0 else RED_DK, outline=OUT)
    # Stitch seams radiating from the top.
    for i in range(1, 8):
        a = math.radians(180 + i * 22.5)
        x = 150 + 140 * math.cos(a)
        y = 110 + 100 * math.sin(a)
        for t in (0.35, 0.55, 0.75, 0.95):
            sx = 150 + (x - 150) * t
            sy = 110 + (y - 110) * t
            d.line([(sx - 3, sy), (sx + 3, sy)], fill=(255, 255, 255, 255), width=2)
    # Top knob + pole stub.
    circle(d, 150, 12, 8, GOLD, OUT, 2)
    d.rectangle([146, 100, 154, 118], fill=(90, 70, 50, 255), outline=OUT, width=1)
    save(img, "umbrella.png")


def _customer(fname, coat, scarf, hat_col):
    """A traveler, 64x80, front view: coat, scarf, hat, face.
    Grayscale coats; only the scarf carries a warm accent."""
    W, H = 64, 80
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 74, 56, 78], fill=(0, 0, 0, 90))
    # Legs + boots.
    d.rectangle([24, 52, 31, 72], fill=(52, 54, 66, 255), outline=OUT, width=2)
    d.rectangle([33, 52, 40, 72], fill=(52, 54, 66, 255), outline=OUT, width=2)
    d.ellipse([20, 70, 32, 76], fill=(70, 52, 38, 255), outline=OUT, width=2)
    d.ellipse([32, 70, 44, 76], fill=(70, 52, 38, 255), outline=OUT, width=2)
    # Coat.
    rrect(d, [18, 28, 46, 54], 6, coat, OUT, 2)
    d.rectangle([18, 46, 46, 50], fill=(40, 40, 44, 255))
    # Arms.
    rrect(d, [12, 30, 19, 50], 4, coat, OUT, 2)
    rrect(d, [45, 30, 52, 50], 4, coat, OUT, 2)
    circle(d, 15, 52, 4, SKIN, OUT, 1)
    circle(d, 49, 52, 4, SKIN, OUT, 1)
    # Scarf (warm accent) + stitch dashes.
    d.rectangle([22, 26, 42, 32], fill=scarf, outline=OUT, width=1)
    d.line([(44, 30), (50, 44)], fill=scarf, width=5)
    # Neck + head.
    d.rectangle([29, 24, 35, 29], fill=SKIN, outline=OUT, width=1)
    circle(d, 32, 18, 10, SKIN, OUT, 2)
    circle(d, 28, 18, 1, (20, 20, 24, 255))
    circle(d, 36, 18, 1, (20, 20, 24, 255))
    d.arc([28, 20, 36, 25], 20, 160, fill=(20, 20, 24, 255), width=1)
    # Hat.
    d.pieslice([22, 6, 42, 22], 180, 360, fill=hat_col, outline=OUT)
    d.ellipse([18, 13, 46, 18], fill=hat_col, outline=OUT, width=1)
    save(img, fname)


def customers():
    _customer("customer1.png", (70, 70, 76, 255), ORANGE, (40, 40, 46, 255))
    _customer("customer2.png", (120, 118, 126, 255), RED, (90, 88, 92, 255))
    _customer("customer3.png", (150, 148, 152, 255), ORANGE, (60, 60, 66, 255))


def potato():
    """A potato, 56x48: warm tan oval with eyes and stitch marks."""
    W, H = 56, 48
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([4, 6, 52, 42], fill=(205, 160, 100, 255), outline=OUT, width=2)
    d.ellipse([12, 12, 44, 30], fill=(220, 178, 118, 255))
    for x, y in ((16, 18), (30, 26), (38, 16), (24, 34)):
        circle(d, x, y, 2, (150, 105, 60, 255))
    for x in (14, 24, 34):
        d.line([(x, 36), (x + 4, 36)], fill=(150, 105, 60, 255), width=2)
    save(img, "potato.png")


def yam():
    """A yam, 56x48: long warm orange-brown root with rings."""
    W, H = 56, 48
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(8, 24), (20, 8), (44, 10), (52, 24), (44, 40), (20, 40)],
              fill=(200, 120, 60, 255), outline=OUT, width=2)
    for x in (22, 32, 42):
        d.line([(x, 12), (x - 4, 38)], fill=(160, 90, 40, 255), width=3)
    d.ellipse([44, 20, 54, 28], fill=(140, 80, 40, 255), outline=OUT, width=1)
    save(img, "yam.png")


def taro():
    """A taro, 56x48: round warm brown corm with a sprout."""
    W, H = 56, 48
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.line([(28, 16), (24, 4)], fill=(110, 140, 90, 255), width=4)
    d.line([(28, 16), (34, 6)], fill=(110, 140, 90, 255), width=4)
    d.ellipse([8, 14, 48, 44], fill=(170, 130, 90, 255), outline=OUT, width=2)
    d.ellipse([14, 20, 42, 38], fill=(190, 150, 105, 255))
    for a in range(0, 360, 60):
        x = 28 + 12 * math.cos(math.radians(a))
        y = 29 + 9 * math.sin(math.radians(a))
        circle(d, int(x), int(y), 2, (140, 100, 60, 255))
    save(img, "taro.png")


def ginger():
    """A ginger root, 56x48: knobby warm yellow-orange rhizome."""
    W, H = 56, 48
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 16, 50, 36], fill=(225, 175, 90, 255), outline=OUT, width=2)
    for cx, cy, r in ((14, 18, 9), (28, 14, 10), (42, 20, 9),
                      (20, 32, 9), (36, 32, 9)):
        circle(d, cx, cy, r, (235, 190, 110, 255), outline=OUT, width=2)
    for cx, cy in ((14, 18), (28, 14), (42, 20)):
        circle(d, cx, cy, 3, (180, 130, 60, 255))
    save(img, "ginger.png")


def star():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 30 if i % 2 == 0 else 13
        pts.append((32 + r * math.cos(ang), 32 + r * math.sin(ang)))
    d.polygon(pts, fill=GOLD, outline=OUT, width=2)
    save(img, "star.png")


def lock():
    img = Image.new("RGBA", (40, 52), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.arc([8, 4, 32, 28], 180, 360, fill=OUT, width=5)
    rrect(d, [6, 22, 34, 48], 5, (90, 95, 105, 255), OUT, 3)
    circle(d, 20, 32, 4, GOLD, OUT, 2)
    d.rectangle([18, 34, 22, 42], fill=GOLD, outline=OUT)
    save(img, "lock.png")


def particle():
    img = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    circle(d, 12, 12, 9, WHITE, OUT, 2)
    circle(d, 12, 12, 4, GOLD)
    save(img, "particle.png")


if __name__ == "__main__":
    background()
    plot()
    mark()
    umbrella()
    customers()
    potato()
    yam()
    taro()
    ginger()
    star()
    lock()
    particle()
    print("art done")
