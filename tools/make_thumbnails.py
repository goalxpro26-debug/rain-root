#!/usr/bin/env python3
"""Rain Root - GD thumbnails from a real gameplay screenshot.
Rules enforced: JPG only; exact sizes 512x384 / 512x512 / 200x120 /
1280x720 / 1280x550; no squeezing (crops match target aspect exactly);
200x120 and 1280x550 have NO text, logo, or buttons; main sizes carry
large bold title text; no IP (all original art).
Usage: python3 tools/make_thumbnails.py [source.png]
Default source: verify/03-play.png (L1 start: 24-plot field, mission
banner, stall awning + 3 travelers on the right, MODE bottom-left,
REPAIR bottom-right, digger bar).
Layout (page coords, PNG y down = 640 - GUI y): HUD strip y 0-55,
mission banner y 60-85, field plots x 40-820 y 90-570, stall +
travelers x 830-1136 y 60-520, MODE button x 25-195 y 575-620,
REPAIR button x 860-1100 y 575-620, hint strip y 612-640.
All crops start at y=90 (below the HUD and mission banner) and end
at y=570 (above the MODE/REPAIR buttons and hint strip), so no
buttons appear in any thumbnail. The 512 sizes crop the field;
the wide sizes crop the full field + stall.
"""
import sys
import os
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)


def crop_exact(im, box, tw, th):
    """Crop `box` (x0,y0,x1,y1) adjusted to exactly tw:th aspect, centred."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    want = tw / th
    if w / h > want:
        nw = int(h * want)
        cx = (x0 + x1) // 2
        x0, x1 = cx - nw // 2, cx + nw // 2
    else:
        nh = int(w / want)
        cy = (y0 + y1) // 2
        y0, y1 = cy - nh // 2, cy + nh // 2
    return im.crop((x0, y0, x1, y1)).resize((tw, th), Image.LANCZOS)


def add_title(im, lines, y_frac, scale=1.0):
    """Large bold white title with dark outline, centred at y_frac."""
    d = ImageDraw.Draw(im)
    W, H = im.size
    fs = int(W * 0.115 * scale)
    font = ImageFont.truetype(FONT, fs)
    while True:
        widths = [d.textbbox((0, 0), ln, font=font,
                             stroke_width=max(2, fs // 12))[2] for ln in lines]
        if max(widths) <= int(W * 0.92) or fs <= 10:
            break
        fs = int(fs * 0.92)
        font = ImageFont.truetype(FONT, fs)
    lh = int(fs * 1.25)
    total = lh * len(lines)
    y = int(H * y_frac - total / 2)
    for line in lines:
        bb = d.textbbox((0, 0), line, font=font, stroke_width=max(2, fs // 12))
        tw = bb[2] - bb[0]
        d.text(((W - tw) / 2, y), line, font=font, fill=(255, 255, 255),
               stroke_width=max(2, fs // 12), stroke_fill=(20, 20, 40))
        y += lh
    return im


def save(im, path):
    im.convert('RGB').save(path, 'JPEG', quality=90)
    print('wrote', path, im.size)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        PROJ, 'verify', '03-play.png')
    im = Image.open(src).convert('RGB')
    out = os.path.join(PROJ, 'dist', 'gd-upload')
    os.makedirs(out, exist_ok=True)
    jobs = [
        # Field, left-weighted: plots cols 1-5 + stall edge. Title
        # centred over the field, clear of the HUD and buttons.
        ('thumbnail_512x384.jpg', (40, 90, 860, 570), 512, 384,
         ['RAIN ROOT'], 0.5, 0.7),
        # Field left-centre, exact 1:1. Title centred over the plots.
        ('thumbnail_512x512.jpg', (40, 90, 600, 570), 512, 512,
         ['RAIN ROOT'], 0.5, 0.7),
        # Full field + stall, no text: the 5:3 crop centres on the
        # field and the awning.
        ('thumbnail_200x120.jpg', (40, 90, 1136, 570), 200, 120,
         None, 0, 1.0),
        # Full field + stall, 16:9. Title centred over the field.
        ('thumbnail_1280x720.jpg', (40, 90, 1136, 570), 1280, 720,
         ['RAIN ROOT'], 0.5, 0.7),
        # Full-width field band, no title: starts x=24 so the stall
        # awning is in frame; ends y=570 so no buttons appear.
        ('thumbnail_1280x550.jpg', (24, 90, 1112, 570), 1280, 550,
         None, 0, 1.0),
    ]
    for name, box, tw, th, title, y_frac, scale in jobs:
        img = crop_exact(im, box, tw, th)
        if title:
            img = add_title(img, title, y_frac, scale=scale)
        save(img, os.path.join(out, name))


if __name__ == '__main__':
    main()
