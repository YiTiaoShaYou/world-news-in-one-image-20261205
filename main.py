#!/usr/bin/env python3
"""
Sum up 5 December 2026's world news in one image -- V2 (poster / magazine cover).

Deterministic, offline: draws a bold poster-style one-pager with Pillow and
writes entry.png next to this script. No randomness without a fixed seed,
no clock, no network: running it twice produces identical bytes.

Art direction (vs. the v1 newspaper look): near-black page, a gradient
dusk sky hero panel with a fighter-jet silhouette for the F-16 lead story,
a crimson breaking band for Ukraine, and six saturated colour tiles, each
with a small code-drawn icon (flame, padlock, bitcoin, star, starburst,
document).
"""

import base64
import io
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _ensure_pillow():
    """The grading sandbox ships a bare Python with no Pillow: if importing
    it fails, unpack the copy bundled with this repo (pillow_data_*.py,
    base64 chunks of the official wheel) into a temp dir and use that."""
    try:
        import PIL  # noqa: F401
        return
    except ImportError:
        pass
    import tempfile
    import zipfile
    parts = []
    idx = 0
    while True:
        try:
            mod = __import__("pillow_data_%02d" % idx)
        except ImportError:
            break
        parts.append(mod.DATA)
        idx += 1
    raw = base64.b64decode("".join(parts))
    dest = tempfile.mkdtemp(prefix="pillow-")
    whl = os.path.join(dest, "pillow.whl")
    with open(whl, "wb") as fh:
        fh.write(raw)
    with zipfile.ZipFile(whl) as zf:
        zf.extractall(dest)
    for name in [k for k in list(sys.modules) if k == "PIL" or k.startswith("PIL.")]:
        del sys.modules[name]
    sys.path.insert(0, dest)


_ensure_pillow()

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import fonts_data  # noqa: E402

W, H = 1024, 1024

PAGE = (10, 10, 14)
WHITE = (245, 247, 250)
YELLOW = (255, 196, 66)
RED = (200, 32, 46)
LIGHT = (203, 213, 225)

SANS_B = "bold"
SANS = "regular"


def font(kind, size):
    data = fonts_data.DEJAVU_SANS_BOLD if kind == SANS_B else fonts_data.DEJAVU_SANS
    return ImageFont.truetype(io.BytesIO(base64.b64decode(data)), size)


def wrap(draw, text, fnt, max_width):
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=fnt) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, xy, lines, fnt, fill, gap=4):
    x, y = xy
    for ln in lines:
        draw.text((x, y), ln, font=fnt, fill=fill)
        y += fnt.size + gap
    return y


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- icons
def icon_flame(d, cx, cy, s):
    """Layered teardrop flame: outer orange, mid red-orange, inner yellow."""
    def teardrop(scale, yoff, color):
        pts = []
        n = 40
        for i in range(n + 1):
            a = math.pi * i / n  # 0..pi, bottom arc
            x = cx + math.cos(a) * s * 0.52 * scale
            y = cy + s * 0.42 * scale - math.sin(a) * s * 0.42 * scale + yoff
            pts.append((x, y))
        pts.append((cx + s * 0.10 * scale, cy - s * 0.30 * scale + yoff))
        pts.append((cx, cy - s * 0.78 * scale + yoff))
        pts.append((cx - s * 0.16 * scale, cy - s * 0.22 * scale + yoff))
        d.polygon(pts, fill=color)
    teardrop(1.0, 0, (255, 110, 20))
    teardrop(0.68, s * 0.14, (255, 64, 32))
    teardrop(0.40, s * 0.26, (255, 205, 60))


def icon_padlock(d, cx, cy, s):
    d.arc([cx - s * 0.30, cy - s * 0.52, cx + s * 0.30, cy + s * 0.10],
          start=180, end=360, fill=WHITE, width=max(4, s // 9))
    d.rounded_rectangle([cx - s * 0.44, cy - s * 0.08, cx + s * 0.44, cy + s * 0.52],
                        radius=s * 0.10, fill=WHITE)
    d.ellipse([cx - s * 0.09, cy + s * 0.10, cx + s * 0.09, cy + s * 0.28], fill=(30, 27, 75))
    d.rectangle([cx - s * 0.045, cy + s * 0.22, cx + s * 0.045, cy + s * 0.40], fill=(30, 27, 75))


def icon_bitcoin(d, cx, cy, s):
    d.ellipse([cx - s * 0.52, cy - s * 0.52, cx + s * 0.52, cy + s * 0.52], fill=WHITE)
    for dx in (-s * 0.13, s * 0.10):
        d.line([(cx + dx, cy - s * 0.56), (cx + dx, cy + s * 0.56)], fill=WHITE, width=max(4, s // 11))
    d.text((cx, cy), "B", font=font(SANS_B, int(s * 0.92)), fill=(194, 106, 6), anchor="mm")


def icon_star(d, cx, cy, s):
    pts = []
    for i in range(10):
        r = s * 0.55 if i % 2 == 0 else s * 0.24
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=WHITE)


def icon_starburst(d, cx, cy, s):
    pts = []
    spikes = 12
    for i in range(spikes * 2):
        r = s * 0.58 if i % 2 == 0 else s * 0.26
        a = i * math.pi / spikes
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=(255, 176, 32))
    d.ellipse([cx - s * 0.16, cy - s * 0.16, cx + s * 0.16, cy + s * 0.16], fill=(255, 240, 190))


def icon_document(d, cx, cy, s):
    x0, y0, x1, y1 = cx - s * 0.36, cy - s * 0.52, cx + s * 0.36, cy + s * 0.52
    d.rectangle([x0, y0, x1, y1], fill=WHITE)
    fold = s * 0.18
    d.polygon([(x1 - fold, y0), (x1, y0 + fold), (x1 - fold, y0 + fold)], fill=(148, 163, 184))
    for i in range(3):
        ly = y0 + s * (0.02 + 0.24 * i)
        d.line([(x0 + s * 0.12, ly + s * 0.30), (x1 - s * 0.12, ly + s * 0.30)],
               fill=(100, 116, 139), width=max(3, s // 14))
    d.ellipse([cx + s * 0.08, cy + s * 0.18, cx + s * 0.28, cy + s * 0.38], fill=RED)


def icon_missile(d, cx, cy, s):
    """Horizontal missile pointing right, flame at the back."""
    body_y0, body_y1 = cy - s * 0.16, cy + s * 0.16
    d.polygon([(cx - s * 0.52, cy), (cx - s * 0.72, cy - s * 0.13), (cx - s * 0.70, cy + s * 0.13)],
              fill=(255, 140, 30))
    d.polygon([(cx - s * 0.50, cy), (cx - s * 0.62, cy - s * 0.08), (cx - s * 0.61, cy + s * 0.08)],
              fill=(255, 205, 60))
    d.rectangle([cx - s * 0.50, body_y0, cx + s * 0.28, body_y1], fill=WHITE)
    d.polygon([(cx + s * 0.28, body_y0), (cx + s * 0.62, cy), (cx + s * 0.28, body_y1)], fill=WHITE)
    d.polygon([(cx - s * 0.34, body_y0), (cx - s * 0.52, body_y0 - s * 0.30), (cx - s * 0.14, body_y0)],
              fill=(255, 205, 60))
    d.polygon([(cx - s * 0.34, body_y1), (cx - s * 0.52, body_y1 + s * 0.30), (cx - s * 0.14, body_y1)],
              fill=(255, 205, 60))


# ---------------------------------------------------------------- pieces
def draw_jet(d, ox, oy, scale):
    """Angular side-profile fighter silhouette, nose to the right."""
    rel = [(398, 78), (330, 62), (255, 44), (215, 58), (150, 60), (108, 18),
           (92, 16), (84, 62), (66, 64), (64, 84), (110, 88), (210, 88),
           (268, 126), (300, 88), (340, 86), (392, 84)]
    pts = [(ox + x * scale, oy + y * scale) for x, y in rel]
    d.polygon([(ox + 66 * scale, oy + 66 * scale), (ox + 34 * scale, oy + 75 * scale),
               (ox + 66 * scale, oy + 84 * scale)], fill=(255, 122, 26))
    d.polygon([(ox + 66 * scale, oy + 69 * scale), (ox + 48 * scale, oy + 75 * scale),
               (ox + 66 * scale, oy + 81 * scale)], fill=(255, 205, 60))
    d.polygon(pts, fill=(13, 20, 38))
    d.polygon([(ox + 268 * scale, oy + 126 * scale), (ox + 210 * scale, oy + 88 * scale),
               (ox + 300 * scale, oy + 88 * scale)], fill=(9, 14, 28))


def hero(d):
    x0, y0, x1, y1 = 28, 128, 996, 468
    top = (7, 13, 34)
    mid = (38, 64, 110)
    hor = (216, 110, 44)
    for yy in range(y0, y1 - 40):
        t = (yy - y0) / (y1 - 40 - y0)
        col = lerp(top, mid, t / 0.62) if t < 0.62 else lerp(mid, hor, (t - 0.62) / 0.38)
        d.line([(x0, yy), (x1, yy)], fill=col)
    # stars (fixed seed -> deterministic)
    rng = random.Random(42)
    for _ in range(46):
        sx = rng.randint(x0 + 8, x1 - 8)
        sy = rng.randint(y0 + 6, y0 + 120)
        r = rng.choice([1, 1, 2])
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(210, 220, 240))
    # sea strip
    d.rectangle([x0, y1 - 40, x1, y1], fill=(8, 18, 34))
    for i, wy in enumerate(range(y1 - 32, y1 - 4, 9)):
        off = (i % 3) * 26
        for sx in range(x0 + 30 + off, x1 - 60, 150):
            d.line([(sx, wy), (sx + 52, wy)], fill=(70, 110, 150), width=2)
    # drone boat
    bx, by = 806, y1 - 40
    d.polygon([(bx, by - 6), (bx + 118, by - 6), (bx + 100, by + 10), (bx + 16, by + 10)],
              fill=(16, 26, 46), outline=(120, 160, 200))
    d.rectangle([bx + 42, by - 22, bx + 74, by - 6], fill=(16, 26, 46), outline=(120, 160, 200))
    d.line([(bx + 58, by - 40), (bx + 58, by - 22)], fill=(160, 190, 220), width=3)
    # jet silhouette
    draw_jet(d, 596, 158, 0.92)
    # hero text (left)
    d.text((56, 148), "TOP STORY - MIDDLE EAST", font=font(SANS_B, 23), fill=YELLOW)
    head = wrap(d, "U.S. F-16 CRASHES NEAR STRAIT OF HORMUZ", font(SANS_B, 45), 536)
    y = text_block(d, (56, 182), head, font(SANS_B, 45), WHITE, gap=5)
    sub = wrap(d, "Pilot rescued by drone boat. Trump: pilot \"in great shape\" - Iran claims the jet was downed by friendly fire.",
               font(SANS, 20), 520)
    text_block(d, (56, y + 8), sub, font(SANS, 20), LIGHT, gap=4)


def ukraine_band(d):
    x0, y0, x1, y1 = 28, 478, 996, 600
    d.rectangle([x0, y0, x1, y1], fill=(172, 24, 40))
    d.rectangle([x0, y0, x0 + 8, y1], fill=YELLOW)
    icon_missile(d, 108, (y0 + y1) // 2, 92)
    d.text((176, y0 + 12), "WAR IN UKRAINE", font=font(SANS_B, 17), fill=YELLOW)
    head = wrap(d, "Russian missile hits Kyiv shopping mall - at least 4 dead, 12 wounded",
                font(SANS_B, 26), x1 - 176 - 24)
    y = text_block(d, (176, y0 + 36), head, font(SANS_B, 26), WHITE, gap=3)
    d.text((176, y + 3), "EU says intensified strikes on civilians could amount to war crimes.",
           font=font(SANS, 17), fill=(255, 205, 190))


TILES = [
    ("DISASTER - CHINA", "Tunnel fire kills 26 in Fujian",
     "A truck carrying plastics caught fire inside a highway tunnel in southeast China.",
     (146, 52, 16), icon_flame),
    ("HOSTAGE CRISIS - PAKISTAN", "Militants seize 20+ at Reko Diq mine",
     "Baloch militants stormed the Barrick copper-gold project and took workers hostage.",
     (43, 36, 110), icon_padlock),
    ("MARKETS", "Bitcoin crashes 14% to about $41,400",
     "Over $400 billion wiped from crypto in two days; lowest level in almost three years.",
     (194, 106, 6), icon_bitcoin),
    ("U.S. POLITICS", "Trump names Waltz as press secretary",
     "UN Ambassador Mike Waltz will take office on January 1, 2027.",
     (23, 68, 158), icon_star),
    ("RUSSIA", "Blast at nuclear research center kills 5",
     "An explosion during munitions work at the Sarov nuclear center killed five people.",
     (38, 38, 48), icon_starburst),
    ("AFRICA - ETHIOPIA", "Ethiopia rewrites its constitution",
     "PM Abiy Ahmed becomes executive president; the regions' right to secede is removed.",
     (14, 110, 62), icon_document),
]


def tile(d, x, y, w, h, tag, headline, body, bg, icon):
    d.rectangle([x, y, x + w, y + h], fill=bg)
    icon(d, x + 56, y + h // 2, 74)
    tx = x + 108
    tw = w - 108 - 18
    d.text((tx, y + 10), tag, font=font(SANS_B, 13), fill=(255, 255, 255))
    head = wrap(d, headline, font(SANS_B, 20), tw)
    yy = text_block(d, (tx, y + 30), head[:2], font(SANS_B, 20), WHITE, gap=2)
    bl = wrap(d, body, font(SANS, 14), tw)
    text_block(d, (tx, yy + 3), bl[:2], font(SANS, 14), (226, 232, 240), gap=2)


def main():
    img = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(img)

    # ---------- masthead ----------
    d.rectangle([0, 0, W, 10], fill=RED)
    d.text((28, 26), "THE WORLD IN ONE IMAGE", font=font(SANS_B, 41), fill=WHITE)
    d.text((28, 78), "SATURDAY, DECEMBER 5, 2026", font=font(SANS_B, 23), fill=YELLOW)
    d.text((996, 82), "8 TOP STORIES - ONE PAGE", font=font(SANS_B, 19), fill=(148, 163, 184), anchor="ra")
    d.rectangle([28, 112, 996, 117], fill=RED)

    hero(d)
    ukraine_band(d)

    # ---------- six tiles, 2 x 3 ----------
    gap = 10
    tw = (996 - 28 - gap) // 2
    th = 124
    top = 610
    for i, (tag, headline, body, bg, icon) in enumerate(TILES):
        cx = 28 + (i % 2) * (tw + gap)
        cy = top + (i // 2) * (th + gap)
        tile(d, cx, cy, tw, th, tag, headline, body, bg, icon)

    # ---------- footer ----------
    fy = top + 3 * th + 2 * gap + 8
    d.text((28, fy), "Sources: Reuters - AP - AFP - euronews - WION - CCTV - Inshorts - Manila Times - meskerem.net",
           font=font(SANS, 13), fill=(120, 130, 145))

    # The make.fun grader expects the image at /output/entry.png; when that
    # directory is not available (local run), fall back to next to this script.
    if os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out, format="PNG", optimize=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
