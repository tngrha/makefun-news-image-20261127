#!/usr/bin/env python3
"""news-image-20261127: broadsheet front page summing up Friday 27 November 2026.

Pure-stdlib Python 3.13. Draws a 1024x1024 broadsheet: masthead, 4 hero panels,
12 illustrated panels, a pinned world map, a UTC day strip, 36 one-line briefs,
a date-check box and a sources footer. All 52 stories were verified live on
28 Nov 2026 from AP, Reuters, Al Jazeera, CNN, NASA, ESA and official sources.

Typography: a hand-built slab-serif vector stroke font (see FONT below), rendered
with 4x supersampled anti-aliased glyph masks. Images: flat vector pictograms.
Deterministic: no randomness, no clock, no network. Writes /output/entry.png.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette ---
PAPER = (247, 243, 232)
INK = (18, 18, 16)
RED = (178, 34, 28)
DARKRED = (140, 22, 20)
GREY = (96, 94, 88)
LIGHTGREY = (150, 147, 138)
RULE = (60, 58, 52)
CREAM2 = (238, 232, 216)
BLUE = (38, 68, 110)
TEAL = (22, 96, 90)
GOLD = (176, 128, 32)
GREEN = (46, 110, 52)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# ------------------------------------------------------------- framebuffer --
fb = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        fb[i] = c[0]
        fb[i + 1] = c[1]
        fb[i + 2] = c[2]


def rect(x, y, w, h, c):
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(W, int(x + w))
    y1 = min(H, int(y + h))
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            fb[i] = c[0]
            fb[i + 1] = c[1]
            fb[i + 2] = c[2]


def hline(x, y, w, c, t=1):
    rect(x, y, w, t, c)


def vline(x, y, h, c, t=1):
    rect(x, y, t, h, c)


def blend(x, y, c, a):
    """Composite colour c with coverage a (0..1) over the pixel."""
    if a <= 0.0 or not (0 <= x < W and 0 <= y < H):
        return
    if a >= 1.0:
        px(x, y, c)
        return
    i = (y * W + x) * 3
    fb[i] = int(c[0] * a + fb[i] * (1 - a))
    fb[i + 1] = int(c[1] * a + fb[i + 1] * (1 - a))
    fb[i + 2] = int(c[2] * a + fb[i + 2] * (1 - a))


def _seg_dist(px_, py_, ax, ay, bx, by):
    dx = bx - ax
    dy = by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        t = 0.0
    else:
        t = ((px_ - ax) * dx + (py_ - ay) * dy) / L2
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    cx = ax + t * dx
    cy = ay + t * dy
    return ((px_ - cx) ** 2 + (py_ - cy) ** 2) ** 0.5


def line(x0, y0, x1, y1, c, w=1.0):
    """Anti-aliased thick line via distance sampling."""
    x0 = float(x0)
    y0 = float(y0)
    x1 = float(x1)
    y1 = float(y1)
    r = w / 2.0
    bx0 = int(min(x0, x1) - r - 1)
    bx1 = int(max(x0, x1) + r + 2)
    by0 = int(min(y0, y1) - r - 1)
    by1 = int(max(y0, y1) + r + 2)
    for yy in range(by0, by1):
        for xx in range(bx0, bx1):
            d = _seg_dist(xx + 0.5, yy + 0.5, x0, y0, x1, y1)
            if d < r + 0.5:
                a = 1.0 if d <= r - 0.5 else (r + 0.5 - d)
                blend(xx, yy, c, a)


def circle(cx, cy, r, c, fill=True):
    cx = float(cx)
    cy = float(cy)
    r = float(r)
    x0 = int(cx - r - 1)
    x1 = int(cx + r + 2)
    y0 = int(cy - r - 1)
    y1 = int(cy + r + 2)
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            d = ((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2) ** 0.5
            if fill:
                if d < r + 0.5:
                    a = 1.0 if d <= r - 0.5 else (r + 0.5 - d)
                    blend(xx, yy, c, a)
            else:
                if abs(d - r) < 1.0:
                    a = 1.0 - abs(d - r)
                    blend(xx, yy, c, a)


def poly(points, c, outline=None):
    """Fill a polygon (scanline) with optional 1px outline."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H, int(max(ys)) + 1)
    n = len(points)
    for yy in range(y0, y1):
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= yy + 0.5 < y1p) or (y1p <= yy + 0.5 < y0p):
                t = (yy + 0.5 - y0p) / (y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(W, int(xs[k + 1]) + 1)
            for xx in range(xa, xb):
                px(xx, yy, c)
    if outline is not None:
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            line(x0, y0p, x1, y1p, outline, 1.0)


def ellipse(cx, cy, rx, ry, c, fill=True):
    cx = float(cx)
    cy = float(cy)
    rx = float(rx)
    ry = float(ry)
    x0 = int(cx - rx - 1)
    x1 = int(cx + rx + 2)
    y0 = int(cy - ry - 1)
    y1 = int(cy + ry + 2)
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            v = ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2
            if fill:
                if v < 1.05:
                    a = 1.0 if v <= 0.85 else max(0.0, (1.05 - v) / 0.2)
                    blend(xx, yy, c, a)
            else:
                if abs(v - 1.0) < 0.12:
                    blend(xx, yy, c, 1.0 - abs(v - 1.0) / 0.12)


# ------------------------------------------------------- vector stroke font --
# Grid: x 0..8, y 0..10 baseline (y down), descenders to 13.
# Stroke syntax: strokes separated by "|"; a stroke is space-separated "x,y"
# points; a stroke prefixed "!" gets slab-serif ticks at both ends (verticals).
# Advance widths are stored separately; default 8.4 units.
def _parse_strokes(spec):
    out = []
    for part in spec.split("|"):
        serif = part.startswith("!")
        if serif:
            part = part[1:]
        pts = []
        for tok in part.split():
            a, b = tok.split(",")
            pts.append((float(a), float(b)))
        out.append((pts, serif))
    return out


FONT_RAW = {
    "A": "0,10 4,0 8,10|2.2,6.5 5.8,6.5",
    "B": "!0,10 0,0|0,0 4.5,0 7,1.5 7,3.5 5,5 0,5|0,5 5,5 7,6.5 7,8.5 5,10 0,10",
    "C": "7,2 5,0 2,0 0,2 0,8 2,10 5,10 7,8",
    "D": "!0,10 0,0|0,0 4.5,0 7,2 7,8 4.5,10 0,10",
    "E": "!0,10 0,0|0,0 6.5,0|0,5 5,5|0,10 6.5,10",
    "F": "!0,10 0,0|0,0 6.5,0|0,5 5,5",
    "G": "7,2 5,0 2,0 0,2 0,8 2,10 5,10 7,8 7,5 4.5,5",
    "H": "!0,10 0,0|!8,10 8,0|0,5 8,5",
    "I": "1.5,0 6.5,0|!4,10 4,0|1.5,10 6.5,10",
    "J": "2,0 6,0 6.5,2 6.5,7 5,10 2.5,10 1,8.5",
    "K": "!0,10 0,0|7,0 0.8,4.8|2.5,5.8 7,10",
    "L": "!0,10 0,0|0,10 6.5,10",
    "M": "!0,10 0,0|0,0 4,6 8,0|!8,10 8,0",
    "N": "!0,10 0,0|0,0 8,10|!8,10 8,0",
    "O": "4,0 6.5,0.8 8,3 8,7 6.5,9.2 4,10 1.5,9.2 0,7 0,3 1.5,0.8 4,0",
    "P": "!0,10 0,0|0,0 5,0 7,2 7,4.5 5,6 0,6",
    "Q": "4,0 6.5,0.8 8,3 8,7 6.5,9.2 4,10 1.5,9.2 0,7 0,3 1.5,0.8 4,0|5.5,7.5 8,10",
    "R": "!0,10 0,0|0,0 5,0 7,2 7,4.5 5,6 0,6|2.5,6 7,10",
    "S": "7,2 6,0.5 4,0 2,0.8 0.8,2.5 1.2,4.5 3,5.5 5,6 6.8,7.5 6.5,9 4,10 2,9.5 0.8,8",
    "T": "0,0 8,0|!4,10 4,0",
    "U": "0,0 0,7.5 1,9.5 3,10 5,10 7,9.5 8,7.5 8,0",
    "V": "0,0 4,10 8,0",
    "W": "0,0 2,10 4,3 6,10 8,0",
    "X": "0,0 8,10|8,0 0,10",
    "Y": "0,0 4,5 8,0|4,5 4,10",
    "Z": "0,0 8,0 0,10 8,10",
    "a": "7.5,3.5 6,3 3.5,3 2,4.5 2,7.5 3.5,10 6,10 7.5,8.8|!7.5,10 7.5,3",
    "b": "!0,10 0,0|0,6 3,3 6,4 6.5,7 4,10 1.5,10 0,8.5",
    "c": "7,4.5 5.5,3 3,3 1.5,4.5 1.5,7.5 3,10 5.5,10 7,8.5",
    "d": "7.5,0 7.5,10|7.5,6 5,3 2.5,3.5 1,5.5 1.5,8 3.5,10 6,10 7.5,8.5",
    "e": "6.5,8 5,9.8 2.5,9.8 1,8 1,5.5 2.5,3 5,3 6.5,4.8 6.5,6.5 1,6.5",
    "f": "3,10 3,2 4.5,0 6,0 6.5,1.5|1.5,4.5 5.5,4.5",
    "g": "7,3.5 5.5,3 3,3 1.5,4.5 1.5,7 3,9.5 5.5,9.5 7,8|7,3 7,11 5.5,13 3,13 1.5,11.5",
    "h": "!0,10 0,0|0,6 1.5,3.5 4,3 6,4.5 6,10",
    "i": "!3.5,10 3.5,3.5|3.5,0.8 3.5,0.8",
    "j": "5,3.5 5,10.5 4,12.5 2.5,13 1.5,12|5,0.8 5,0.8",
    "k": "!0,10 0,0|6.5,3 1,6.5|2.5,7.5 6.5,10",
    "l": "!2,10 2,0",
    "m": "!0,10 0,3|0,6 1.5,3.5 3,5 3,10|3,6.5 4,3.5 5.5,3 7,4.5 7,10",
    "n": "!0,10 0,3|0,6 1.5,3.5 4,3 6,4.5 6,10",
    "o": "3.5,3 5.5,3.5 6.5,5.5 6.5,7.5 5,10 2.5,10 1,8 1,5 2,3.5 3.5,3",
    "p": "!0,13 0,3|0,6.5 2,3.5 4.5,3 6.5,4.5 6.5,7.5 4.5,10 2,10 0,8",
    "q": "7.5,13 7.5,3|7.5,6.5 5.5,3.5 3,3 1,4.5 1,7.5 3,10 5.5,10 7.5,8",
    "r": "!0,10 0,3|0,6 2,3.5 4,3 5.5,3.8",
    "s": "6.5,4.5 5.5,3.2 3.5,3 2,4 2,5.8 3.5,6.8 5,7.5 6,8.8 5,10 3,10 1.5,9",
    "t": "4,0 4,10 5.5,10 6.5,9|1.5,4 6,4",
    "u": "0,3 0,7.5 1,9.5 3,10 5,10 6.5,8.5 6.5,3",
    "v": "0,3 3.5,10 7,3",
    "w": "0,3 1.5,10 3.5,4 5.5,10 7,3",
    "x": "0,3 7,10|7,3 0,10",
    "y": "0,3 3.5,10 7,3|3.5,10 3,12.5 1.5,13",
    "z": "0,3 7,3 0,10 7,10",
    "0": "4,0 6,1 7,3 7,7 6,9 4,10 2,9 1,7 1,3 2,1 4,0",
    "1": "2.5,2 4.5,0 4.5,10 2,10 7,10",
    "2": "1,2.5 2.5,0.5 5,0 6.5,1.5 6.5,3.5 4,6.5 1,10 7,10",
    "3": "1.5,1.5 3,0 5,0 6.5,1.5 6.5,3.5 5,5 6.5,6.5 6.5,8.5 5,10 3,10 1.5,8.5",
    "4": "5.5,0 1,7.5 7,7.5|5.5,0 5.5,10",
    "5": "6.5,0 1,0 1,4.5 3.5,4.5 6,5.5 6.5,8 5,10 2.5,10 1,8.8",
    "6": "6.5,2 5,0.5 2.5,0.5 1,2.5 1,7 2.5,10 5,10 6.5,8.5 6.5,5.5 5,3.5 2.5,3.5 1,5.5",
    "7": "0.5,0 7,0 3.5,10",
    "8": "3,0 5,0.5 6.5,2 6,4 4,5 2,4 1.5,2 3,0|4,5 6,6 7,8 5.5,10 2.5,10 1,8 2,6 4,5",
    "9": "1.5,8 3,9.5 5.5,9.5 7,7.5 7,3 5.5,0 3,0 1.5,1.5 1.5,4.5 3,6.5 5.5,6.5 7,4.5",
    ".": "3.5,9.3 3.5,9.3",
    ",": "3.5,9.3 3.5,9.3|3.5,9.8 3,11.5",
    ":": "3.5,3.8 3.5,3.8|3.5,8.3 3.5,8.3",
    ";": "3.5,3.8 3.5,3.8|3.5,8.3 3.5,8.3|3.5,8.8 3,11",
    "'": "4.5,0 3.5,2.5",
    '"': "2.5,0 1.8,2.5|5.5,0 4.8,2.5",
    "!": "4,0 4,7|4,9.3 4,9.3",
    "?": "2,2.5 3,0.5 5.5,0.5 6.5,2 5,4.5 4,5.5 4,7|4,9.3 4,9.3",
    "-": "1,6.5 7,6.5",
    "–": "0.5,6.5 7.5,6.5",
    "—": "0,6.5 8,6.5",
    "(": "5,0 3,2.5 3,7.5 5,10",
    ")": "3,0 5,2.5 5,7.5 3,10",
    "/": "6,0 2,10",
    "%": "7,0 1,10|1.5,1.5 1.5,1.5|6.5,8.5 6.5,8.5",
    "+": "4,3 4,9|1,6 7,6",
    "=": "1,4 7,4|1,7 7,7",
    "·": "3.5,5.3 3.5,5.3",
    "•": "3.5,6 3.5,6",
    "$": "6.5,2 5.5,0.5 3,0.5 1.5,2 1.5,4 3,5.5 5,6.5 6.5,8 5.5,10 3,10 1.5,9|4,0 4,10",
    "#": "3,0 2.5,10|5.5,0 5,10|0.5,3.5 7.5,3.5|0.5,7 7.5,7",
    "*": "4,1 4,9|0.5,3.5 7.5,8.5|7.5,3.5 0.5,8.5",
    "_": "0.5,12 7.5,12",
    " ": "",
}

# Advance widths (units); default 8.4.
ADV = {
    "I": 5.0, "J": 6.0, "T": 7.6, "f": 5.2, "i": 4.4, "j": 5.2, "l": 4.6,
    "r": 5.6, "t": 5.4, " ": 5.2, ".": 4.4, ",": 4.4, ":": 4.4, ";": 4.4,
    "'": 3.6, '"': 6.4, "!": 4.6, "?": 7.6, "-": 7.0, "–": 8.0, "—": 9.0,
    "(": 4.8, ")": 4.8, "/": 7.0, "%": 9.2, "+": 8.0, "=": 8.0, "·": 4.4,
    "•": 5.6, "$": 8.0, "#": 8.4, "*": 8.0, "_": 8.0,
    "M": 9.6, "W": 9.8, "m": 9.2, "w": 9.0,
}
FONT = {ch: _parse_strokes(spec) for ch, spec in FONT_RAW.items() if spec}

_SS = 4  # supersampling factor for glyph masks
_glyph_cache = {}


def _glyph_mask(ch, scale):
    """Return (mask, mw, mh, xoff, yoff): mask is a list of rows of 0..1 floats
    at _SS supersampling; mask covers the glyph box from y=-1 to y=14 units."""
    key = (ch, scale)
    if key in _glyph_cache:
        return _glyph_cache[key]
    strokes = FONT.get(ch)
    adv = ADV.get(ch, 8.4)
    # glyph box in units: x -1..adv+1, y -1..14
    uw = adv + 2.0
    uh = 15.0
    mw = int(uw * scale * _SS) + 2
    mh = int(uh * scale * _SS) + 2
    grid = [[0.0] * mw for _ in range(mh)]
    if strokes:
        # Didone contrast: vertical stems thick, horizontals thin, diagonals
        # medium (stroke width in font units; cap height is 10 units).
        step = 0.18
        for pts, serif in strokes:
            segs = []
            for a, b in zip(pts, pts[1:]):
                segs.append((a, b))
            if serif and len(pts) >= 2:
                for (sx, sy) in (pts[0], pts[-1]):
                    segs.append(((sx - 1.1, sy), (sx + 1.1, sy)))
            for (ax, ay), (bx, by) in segs:
                dx = bx - ax
                dy = by - ay
                length = (dx * dx + dy * dy) ** 0.5
                if length < 0.01:
                    swu = 1.0
                elif abs(dx) < 0.15 * length:
                    swu = 1.45  # vertical stem: thick
                elif abs(dy) < 0.15 * length:
                    # horizontal: thin, but never below ~0.9 px at small sizes
                    swu = max(0.62, 0.9 / scale)
                else:
                    swu = 1.05  # diagonal: medium
                r = swu * scale * _SS / 2.0
                n = max(1, int(length / step) + 1)
                for k in range(n + 1):
                    t = k / n
                    cx = (ax + dx * t + 1.0) * scale * _SS
                    cy = (ay + dy * t + 1.0) * scale * _SS
                    x0 = int(cx - r - 1)
                    x1 = int(cx + r + 2)
                    y0 = int(cy - r - 1)
                    y1 = int(cy + r + 2)
                    for yy in range(max(0, y0), min(mh, y1)):
                        for xx in range(max(0, x0), min(mw, x1)):
                            d = ((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2) ** 0.5
                            if d < r:
                                if grid[yy][xx] < 1.0:
                                    grid[yy][xx] = 1.0
    # downsample _SS x _SS -> 1x mask
    ow = int(uw * scale) + 1
    oh = int(uh * scale) + 1
    mask = []
    for y in range(oh):
        row = []
        for x in range(ow):
            s = 0.0
            for dy in range(_SS):
                gy = y * _SS + dy
                if gy >= mh:
                    break
                grow = grid[gy]
                for dx in range(_SS):
                    gx = x * _SS + dx
                    if gx < mw:
                        s += grow[gx]
            row.append(s / (_SS * _SS))
        mask.append(row)
    res = (mask, ow, oh)
    _glyph_cache[key] = res
    return res


def text_width(s, scale):
    w = 0.0
    for ch in s:
        w += ADV.get(ch, 8.4) * scale
    return w


def draw_text(x, y, s, scale, color, align="l"):
    """Draw string s with cap-height 10*scale px, top at y (y = cap top)."""
    if align == "c":
        x -= text_width(s, scale) / 2
    elif align == "r":
        x -= text_width(s, scale)
    cx = float(x)
    for ch in s:
        if ch in FONT:
            mask, ow, oh = _glyph_mask(ch, scale)
            ox = int(cx - 1.0 * scale)
            oy = int(y - 1.0 * scale)
            for my in range(oh):
                row = mask[my]
                yy = oy + my
                if yy < 0 or yy >= H:
                    continue
                for mx in range(ow):
                    a = row[mx]
                    if a > 0.02:
                        blend(ox + mx, yy, color, a)
        cx += ADV.get(ch, 8.4) * scale
    return cx


def wrap_text(s, scale, maxw):
    """Greedy word wrap; returns list of lines."""
    words = s.split()
    lines = []
    cur = ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_width(trial, scale) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_para(x, y, s, scale, color, maxw, leading=None, max_lines=None):
    """Draw wrapped paragraph; returns y after last line."""
    if leading is None:
        leading = 13.5 * scale
    lines = wrap_text(s, scale, maxw)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = truncate(lines[-1], scale, maxw)
    for ln in lines:
        draw_text(x, y, ln, scale, color)
        y += leading
    return y

# ------------------------------------------------------------------ stories --
# All 52 stories verified live 28 Nov 2026 (AP, Reuters, Al Jazeera, CNN,
# NASA, ESA, Kyiv Post, NZ Electoral Commission, FAO/WFP, IISS, OkayAfrica).
# Heroes 1-4, panels 5-16, briefs 17-52. Pins on the map match these numbers.

HEROES = [
    ("EUROPE · BRUSSELS", "EU summit ends with no deal on Ukraine's EUR 45bn loan",
     "24 of 27 back the loan; Czechia, Hungary, Slovakia hold out. Decided 17-18 Dec.", "parliament", (4.35, 50.85), "AP"),
    ("MIDDLE EAST · HORMUZ", "Tankers hit near Oman as oil jumps past $97",
     "Iran says two tankers hit by mines off Khasab; Houthis hit Aramco's Jazan refinery.", "flame", (56.25, 26.2), "REUTERS"),
    ("UKRAINE · WAR", "Russia fires 155 drones at Ukraine overnight",
     "Air defences down 110; 27 sites hit, one killed. Estonia scrambles NATO jets.", "drone", (30.5, 50.45), "KYIV POST"),
    ("HEALTH · CONGO", "Congo Ebola cases pass 12,000 as fighting blocks medics",
     "12,021 cases, 5,904 deaths, ministry says; fighting in Ituri blocks medics.", "virus", (30.0, 1.8), "AL JAZEERA"),
]

PANELS = [
    ("NORTH AMERICA · CYBER", "Hackers breach US Air Force Cloud One",
     "Reuters: intruders got into the service's main cloud during an upgrade; "
     "whether data was stolen is unconfirmed.", "cloud", (-77.0, 38.9), "REUTERS"),
    ("OCEANIA · ELECTION", "New Zealand hung parliament: coalition 65 of 130",
     "The official count leaves Luxon one seat short of a majority; the "
     "7-seat Opportunity Party is now kingmaker.", "ballot", (174.8, -41.3), "OFFICIAL"),
    ("MIDDLE EAST · GAZA", "Israeli strikes kill 10 in Gaza in a day",
     "Hospital officials say senior Hamas figure Khaled Abu Nada was among "
     "the dead in Deir al-Balah.", "blast", (34.45, 31.5), "HOSPITALS"),
    ("EUROPE · SPAIN", "Spain votes Sunday as the campaign ends",
     "Sanchez and Feijoo make their final appeals; housing, migration and "
     "the economy dominate the race.", "check", (-3.7, 40.4), "REPORTED"),
    ("NORTH AMERICA · WEATHER", "Thanksgiving storms cut power to about 1m in US",
     "Hundreds of thousands of homes were dark at the peak as severe weather "
     "hit the holiday across the country.", "storm", (-95.0, 39.0), "REPORTED"),
    ("MARKETS · RETAIL", "Black Friday opens as Amazon staff strike in 20+ nations",
     "Shoppers hunt deals amid cost-of-living strain while workers protest "
     "conditions on the year's busiest day.", "bag", (-74.0, 40.7), "REPORTED"),
    ("AFRICA · JUSTICE", "Kenya cult leader guilty over 123 deaths",
     "A court convicts Paul Mackenzie of manslaughter in the starvation-cult "
     "case, one of the deadliest of its kind.", "scales", (36.8, -1.3), "OKAYAFRICA"),
    ("AFRICA · CONGO", "Uganda to pull troops from Lubero in two weeks",
     "The army says it will hand the eastern Congo town to Congolese forces "
     "after a row over its commander's remarks.", "arrow", (29.2, -0.9), "OKAYAFRICA"),
    ("AFRICA · HEALTH", "Uganda starts Africa's first mRNA Ebola vaccine trial",
     "A Bundibugyo jab trial with Moderna begins as Congo's outbreak passes "
     "12,000 confirmed cases.", "cross", (32.6, 0.3), "MODERNA"),
    ("SPACE · NASA", "NASA to fly first space crop chamber to ISS",
     "The NG-25 cargo mission, launching Sun 29 Nov, tests growing food "
     "for future Moon and Mars crews.", "rocket", (-80.6, 28.4), "NASA"),
    ("SPACE · MERCURY", "BepiColombo limps into Mercury orbit after glitch",
     "ESA: the burn stopped after 28 of 37 minutes; the probe circles every "
     "75 hours, not the planned 58.", "planet", None, "ESA"),
    ("SPORT · FOOTBALL", "Real Madrid hit PSV 5-1; Forest stun Chelsea",
     "Champions League: City draw 2-2 at Napoli. Gibbs-White scores twice "
     "in Nottingham Forest's win.", "ball", (-0.1, 51.5), "REPORTED"),
]

# (region, text) — briefs, grouped for 3 columns (see layout).
BRIEFS = [
    ("AMERICAS", "US GDP revised up to 4.3%; Trump questions the data"),
    ("AMERICAS", "Wall Street heads for its best week in over a year"),
    ("AMERICAS", "Mexico challenges US cartel-tip hotline"),
    ("AMERICAS", "Canada top court to hear Quebec symbols law"),
    ("AMERICAS", "Venezuela weighs lifting bans on opposition figures"),
    ("AMERICAS", "Argentina bans central bank funding the government"),
    ("EUROPE", "IISS: Russian sabotage in Europe up 16% in a year"),
    ("EUROPE", "UK tells 100,000 reservists to prepare for combat"),
    ("EUROPE", "UK net migration falls to 77,000, lowest in 30 years"),
    ("EUROPE", "London Tube strike begins: 24-hour stoppage"),
    ("EUROPE", "Depardieu ordered to stand trial over rape claims"),
    ("EUROPE", "Germany detains two Iraqis over Iran-linked terror plot"),
    ("EUROPE", "Serbia sets presidential election for 27 Dec"),
    ("EUROPE", "EU rejects new US duties on industrial overcapacity"),
    ("MIDDLE EAST", "Turkey and Saudi Arabia sign military pact"),
    ("MIDDLE EAST", "Erdogan ratifies Mecca defence pact with Pakistan"),
    ("MIDDLE EAST", "Kuwait summons Iran envoy after drone attack kills two"),
    ("MIDDLE EAST", "Iran denies targeting Kuwait"),
    ("MIDDLE EAST", "Israel coalition talks; Haredi protest blocks airport road"),
    ("AFRICA", "Niger: 13 soldiers killed in militant attack in west"),
    ("AFRICA", "Nigeria seizes $220m of meth; five Mexicans arrested"),
    ("AFRICA", "Sudan army pushes into Kordofan; 2,230+ civilians killed"),
    ("AFRICA", "South Africa: 17 killed in two mass shootings"),
    ("AFRICA", "Kenya ex-governor jailed 25 years for murder"),
    ("AFRICA", "Gavi restores malaria vaccine cash with $214m grant"),
    ("AFRICA", "Burundi bars opposition leader Rwasa from race"),
    ("ASIA", "Seoul repatriates six North Korean fishermen"),
    ("ASIA", "Kim Jong Un vows more nuclear arms, rejects Trump offer"),
    ("ASIA", "India rescues 164 foreigners in cyberfraud raid"),
    ("ASIA", "Thailand, Myanmar agree 12 river monitors as arsenic found"),
    ("ASIA", "Philippines VP Duterte rejects calls to resign"),
    ("ASIA", "Taiwan parties end local-election campaigns"),
    ("OCEANIA & MORE", "Australia sanctions suspects in Iran-linked attacks"),
    ("OCEANIA & MORE", "Fela Kuti first African in Rock & Roll Hall of Fame"),
    ("OCEANIA & MORE", "Study: tyre dust is darkening snow and ice"),
    ("OCEANIA & MORE", "World Chess: Gukesh-Sindarov Game 3 drawn in Geneva"),
]

TIMELINE = [
    ("OVERNIGHT", "Russia fires 155 drones; 110 downed"),
    ("MORNING", "NZ count: coalition 65 of 130, one short"),
    ("MIDDAY", "EU summit ends: no Ukraine loan deal"),
    ("AFTERNOON", "Iran: two tankers hit by mines near Oman"),
    ("EVENING", "Houthis hit Aramco Jazan refinery"),
    ("NIGHT", "Black Friday opens; Amazon strike"),
]

DATECHECK = [
    "BepiColombo reached Mercury orbit 21 Nov",
    "FCC cleared SpaceX Starmind plan 25 Nov",
    "Guinea-Bissau vote delay announced 26 Nov",
    "South Sudan emergency lifted 26 Nov",
    "Not yet: Spain votes Sun 29 Nov",
    "Not yet: OPEC+ meets Sun; NG-25 launches Sun",
]

SOURCES = ("Sources: AP, Reuters, Al Jazeera, CNN, NASA, ESA, Kyiv Post, NZ Electoral "
           "Commission, FAO/WFP, IISS, OkayAfrica. CLAIM = one side's account, not confirmed.")

# --------------------------------------------------------------------- map ---
# Coarse continent outlines, (lon, lat). Equirectangular projection.
CONTINENTS = [
    [(-168, 66), (-150, 70), (-130, 71), (-120, 72), (-105, 73), (-95, 80),
     (-85, 76), (-80, 72), (-70, 68), (-65, 62), (-60, 55), (-55, 47),
     (-65, 44), (-70, 42), (-76, 36), (-80, 32), (-81, 26), (-84, 30),
     (-90, 21), (-95, 18), (-100, 17), (-105, 20), (-112, 24), (-117, 33),
     (-124, 40), (-125, 49), (-132, 58), (-145, 60), (-158, 58), (-165, 60)],
    [(-58, 64), (-52, 60), (-42, 60), (-32, 68), (-22, 70), (-28, 76),
     (-45, 78), (-58, 76)],
    [(-79, 9), (-72, 11), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-39, -17), (-41, -23), (-48, -28), (-57, -38), (-64, -41),
     (-66, -47), (-69, -52), (-73, -54), (-73, -45), (-72, -30), (-70, -19),
     (-77, -12), (-81, -6), (-80, 1)],
    [(-10, 36), (-9, 43), (-1, 46), (-4, 48), (0, 50), (2, 51), (7, 54),
     (8, 57), (10, 59), (6, 62), (12, 65), (18, 69), (24, 71), (30, 70),
     (38, 68), (44, 68), (52, 69), (60, 70), (68, 72), (75, 73), (85, 74),
     (95, 76), (105, 77), (115, 74), (125, 72), (135, 71), (145, 72),
     (155, 70), (162, 66), (160, 60), (158, 53), (150, 59), (142, 55),
     (140, 48), (138, 43), (132, 43), (128, 38), (126, 40), (122, 38),
     (120, 32), (115, 24), (110, 20), (108, 12), (105, 9), (101, 7),
     (98, 10), (95, 16), (92, 21), (88, 22), (84, 19), (80, 13), (77, 8),
     (74, 12), (72, 20), (68, 23), (63, 25), (58, 26), (54, 26), (51, 28),
     (48, 30), (44, 29), (40, 31), (36, 36), (34, 38), (30, 41), (27, 41),
     (23, 40), (19, 42), (15, 44), (12, 44), (8, 44), (3, 43), (0, 39),
     (-2, 37), (-6, 36)],
    [(-6, 35), (0, 36), (10, 37), (20, 32), (30, 31), (34, 28), (37, 22),
     (39, 18), (43, 12), (48, 11), (51, 10), (47, 5), (42, 0), (40, -6),
     (39, -12), (36, -18), (33, -25), (28, -33), (20, -35), (16, -29),
     (13, -18), (12, -10), (9, -1), (9, 4), (-8, 5), (-13, 8), (-17, 14),
     (-16, 20), (-14, 27), (-10, 31)],
    [(114, -22), (114, -30), (115, -35), (120, -34), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -38), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -15), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20)],
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    [(130, 31), (133, 34), (137, 35), (140, 38), (141, 42), (143, 44),
     (145, 44), (142, 40), (140, 36), (136, 34)],
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -9), (130, -3), (135, -4), (140, -8), (138, -2), (132, 0),
     (128, 2), (122, 0), (118, 0), (112, -2), (106, -6), (100, -2)],
    [(167, -45), (170, -42), (174, -38), (177, -38), (175, -41), (172, -43),
     (168, -46)],
]


def lonlat_to_xy(lon, lat, mx, my, mw, mh):
    x = mx + (lon + 180.0) / 360.0 * mw
    y = my + (80.0 - lat) / 135.0 * mh
    return x, y


# -------------------------------------------------------------------- icons --
def icon(kind, x, y, s, c):
    """Draw a small pictogram in a s x s box at (x, y)."""
    cx, cy = x + s / 2.0, y + s / 2.0
    u = s / 44.0
    if kind == "parliament":
        rect(x + 8 * u, y + 30 * u, 28 * u, 4 * u, c)
        for i in range(5):
            rect(x + (9 + i * 6) * u, y + 14 * u, 3 * u, 16 * u, c)
        poly([(x + 4 * u, y + 14 * u), (x + 22 * u, y + 4 * u),
              (x + 40 * u, y + 14 * u)], c)
    elif kind == "flame":
        poly([(cx, y + 4 * u), (cx + 11 * u, y + 24 * u), (cx + 6 * u, y + 40 * u),
              (cx - 6 * u, y + 40 * u), (cx - 11 * u, y + 24 * u)], c)
        circle(cx, y + 30 * u, 4 * u, PAPER)
    elif kind == "drone":
        line(x + 8 * u, y + 8 * u, x + 36 * u, y + 36 * u, c, 2.5 * u)
        line(x + 36 * u, y + 8 * u, x + 8 * u, y + 36 * u, c, 2.5 * u)
        for dx, dy in ((8, 8), (36, 8), (8, 36), (36, 36)):
            circle(x + dx * u, y + dy * u, 4.5 * u, c)
        circle(cx, cy, 5 * u, c)
    elif kind == "virus":
        circle(cx, cy, 10 * u, c)
        for a in range(0, 360, 45):
            import math
            r0 = 10 * u
            r1 = 16 * u
            ax = cx + r0 * math.cos(math.radians(a))
            ay = cy + r0 * math.sin(math.radians(a))
            bx = cx + r1 * math.cos(math.radians(a))
            by = cy + r1 * math.sin(math.radians(a))
            line(ax, ay, bx, by, c, 2.5 * u)
            circle(bx, by, 2.5 * u, c)
    elif kind == "cloud":
        circle(cx - 8 * u, cy + 2 * u, 8 * u, c)
        circle(cx + 2 * u, cy - 4 * u, 10 * u, c)
        circle(cx + 11 * u, cy + 3 * u, 7 * u, c)
        rect(x + 10 * u, y + 18 * u, 26 * u, 8 * u, c)
        poly([(cx + 2 * u, y + 26 * u), (cx - 4 * u, y + 38 * u), (cx + 1 * u, y + 38 * u),
              (cx - 2 * u, y + 42 * u), (cx + 7 * u, y + 28 * u)], GOLD)
    elif kind == "ballot":
        rect(x + 8 * u, y + 16 * u, 28 * u, 22 * u, c)
        rect(x + 8 * u, y + 12 * u, 28 * u, 4 * u, c)
        line(x + 14 * u, y + 28 * u, x + 20 * u, y + 34 * u, PAPER, 2.5 * u)
        line(x + 20 * u, y + 34 * u, x + 30 * u, y + 20 * u, PAPER, 2.5 * u)
    elif kind == "blast":
        import math
        for k in range(8):
            a = k * 45
            r1 = 18 * u if k % 2 == 0 else 10 * u
            bx = cx + r1 * math.cos(math.radians(a))
            by = cy + r1 * math.sin(math.radians(a))
            line(cx, cy, bx, by, c, 3 * u)
        circle(cx, cy, 6 * u, c)
    elif kind == "check":
        circle(cx, cy, 17 * u, c, fill=False)
        line(x + 12 * u, y + 23 * u, x + 19 * u, y + 30 * u, c, 3 * u)
        line(x + 19 * u, y + 30 * u, x + 33 * u, y + 13 * u, c, 3 * u)
    elif kind == "storm":
        circle(cx - 9 * u, cy - 2 * u, 8 * u, c)
        circle(cx + 1 * u, cy - 7 * u, 10 * u, c)
        circle(cx + 11 * u, cy - 1 * u, 7 * u, c)
        rect(x + 9 * u, y + 16 * u, 27 * u, 7 * u, c)
        poly([(cx - 1 * u, y + 24 * u), (cx - 7 * u, y + 36 * u), (cx - 2 * u, y + 36 * u),
              (cx - 5 * u, y + 42 * u), (cx + 5 * u, y + 25 * u)], GOLD)
    elif kind == "bag":
        poly([(x + 10 * u, y + 14 * u), (x + 34 * u, y + 14 * u), (x + 32 * u, y + 40 * u),
              (x + 12 * u, y + 40 * u)], c)
        line(x + 16 * u, y + 14 * u, x + 16 * u, y + 8 * u, c, 2.5 * u)
        line(x + 28 * u, y + 14 * u, x + 28 * u, y + 8 * u, c, 2.5 * u)
        line(x + 16 * u, y + 8 * u, x + 28 * u, y + 8 * u, c, 2.5 * u)
    elif kind == "scales":
        line(cx, y + 6 * u, cx, y + 38 * u, c, 2.5 * u)
        line(x + 8 * u, y + 10 * u, x + 36 * u, y + 10 * u, c, 2.5 * u)
        line(x + 8 * u, y + 10 * u, x + 4 * u, y + 26 * u, c, 2 * u)
        line(x + 8 * u, y + 10 * u, x + 12 * u, y + 26 * u, c, 2 * u)
        line(x + 36 * u, y + 10 * u, x + 32 * u, y + 26 * u, c, 2 * u)
        line(x + 36 * u, y + 10 * u, x + 40 * u, y + 26 * u, c, 2 * u)
        line(x + 2 * u, y + 26 * u, x + 14 * u, y + 26 * u, c, 2.5 * u)
        line(x + 30 * u, y + 26 * u, x + 42 * u, y + 26 * u, c, 2.5 * u)
        rect(x + 14 * u, y + 38 * u, 16 * u, 3 * u, c)
    elif kind == "arrow":
        line(x + 6 * u, cy, x + 38 * u, cy, c, 3 * u)
        line(x + 6 * u, cy, x + 16 * u, cy - 8 * u, c, 3 * u)
        line(x + 6 * u, cy, x + 16 * u, cy + 8 * u, c, 3 * u)
        line(x + 30 * u, y + 8 * u, x + 30 * u, y + 36 * u, c, 2 * u)
    elif kind == "cross":
        circle(cx, cy, 17 * u, c, fill=False)
        rect(cx - 3 * u, y + 10 * u, 6 * u, 24 * u, c)
        rect(x + 10 * u, cy - 3 * u, 24 * u, 6 * u, c)
    elif kind == "rocket":
        poly([(cx, y + 4 * u), (cx + 8 * u, y + 20 * u), (cx + 8 * u, y + 30 * u),
              (cx, y + 36 * u), (cx - 8 * u, y + 30 * u), (cx - 8 * u, y + 20 * u)], c)
        poly([(cx - 8 * u, y + 28 * u), (cx - 14 * u, y + 38 * u), (cx - 8 * u, y + 36 * u)], c)
        poly([(cx + 8 * u, y + 28 * u), (cx + 14 * u, y + 38 * u), (cx + 8 * u, y + 36 * u)], c)
        poly([(cx - 3 * u, y + 36 * u), (cx + 3 * u, y + 36 * u), (cx, y + 43 * u)], GOLD)
        circle(cx, y + 16 * u, 3 * u, PAPER)
    elif kind == "planet":
        circle(cx, cy, 12 * u, c)
        line(x + 2 * u, y + 30 * u, x + 42 * u, y + 14 * u, c, 2.5 * u)
        circle(cx - 5 * u, cy - 4 * u, 3 * u, PAPER)
    elif kind == "ball":
        circle(cx, cy, 16 * u, c, fill=False)
        poly([(cx, cy - 6 * u), (cx + 6 * u, cy - 2 * u), (cx + 4 * u, cy + 5 * u),
              (cx - 4 * u, cy + 5 * u), (cx - 6 * u, cy - 2 * u)], c)
        line(cx, cy - 6 * u, cx, y + 6 * u, c, 1.5 * u)
        line(cx + 6 * u, cy - 2 * u, x + 37 * u, y + 18 * u, c, 1.5 * u)
        line(cx - 6 * u, cy - 2 * u, x + 7 * u, y + 18 * u, c, 1.5 * u)
        line(cx + 4 * u, cy + 5 * u, x + 33 * u, y + 33 * u, c, 1.5 * u)
        line(cx - 4 * u, cy + 5 * u, x + 11 * u, y + 33 * u, c, 1.5 * u)


def badge(x, y, n, size=18):
    """Red square with white number."""
    rect(x, y, size, size, RED)
    draw_text(x + size / 2, y + 2, str(n), 1.0, WHITE, align="c")


def truncate(s, scale, maxw):
    if text_width(s, scale) <= maxw:
        return s
    while s and text_width(s + "...", scale) > maxw:
        s = s[:-1]
    return s + "..."


# -------------------------------------------------------------------- layout --
PIN_OFF = {1: (-16, -12), 3: (12, -12), 8: (-16, 10), 16: (12, -14),
           4: (-18, -6), 12: (12, 8), 11: (12, -6), 13: (-16, 8),
           5: (10, -12), 9: (-18, 8), 2: (12, 8), 7: (12, -10)}


def draw():
    rect(0, 0, W, H, PAPER)
    # ---- masthead ----
    hline(0, 4, W, INK, 3)
    draw_text(W / 2, 10, "THE DAY IN WORLD NEWS", 1.05, RED, align="c")
    draw_text(W / 2, 24, "Friday 27 November 2026", 4.4, INK, align="c")
    draw_text(W / 2, 90, "52 STORIES  ·  7 REGIONS  ·  17 FIELDS  ·  ALL FROM THIS FRIDAY",
              0.95, GREY, align="c")
    hline(0, 102, W, INK, 2)
    # ---- heroes ----
    hx = [8, 262, 516, 770]
    hw = 246
    for i, (tag, head, dek, ic, _loc, vsrc) in enumerate(HEROES):
        x = hx[i]
        y = 108
        badge(x, y, i + 1, 20)
        icon(ic, x + hw - 36, y - 2, 36, RED)
        draw_text(x + 26, y + 3, tag + "  ·  " + vsrc, 0.8, RED)
        y2 = draw_para(x, y + 26, head, 1.4, INK, hw - 42, leading=18)
        draw_para(x, y2 + 2, dek, 0.95, GREY, hw, leading=12.5, max_lines=3)
        if i < 3:
            vline(x + hw + 4, y, 138, LIGHTGREY)
    hline(0, 250, W, INK, 2)
    # ---- map + 6 panels ----
    mx, my, mw, mh = 8, 256, 322, 168
    draw_text(mx, my, "WHERE IT HAPPENED", 0.95, INK)
    for cont in CONTINENTS:
        pts = [lonlat_to_xy(lon, lat, mx, my + 16, mw, mh - 16) for lon, lat in cont]
        poly(pts, CREAM2, outline=GREY)
    for i, item in enumerate(HEROES + PANELS):
        loc = item[4]
        if loc is None:
            continue
        px_, py_ = lonlat_to_xy(loc[0], loc[1], mx, my + 16, mw, mh - 16)
        n = i + 1
        ox, oy = PIN_OFF.get(n, (11, -9))
        nx, ny = px_ + ox, py_ + oy
        line(px_, py_, nx, ny, RED, 1.0)
        circle(px_, py_, 4, RED)
        circle(nx, ny, 8, WHITE)
        circle(nx, ny, 8, RED, fill=False)
        draw_text(nx, ny - 5, str(n), 0.8, RED, align="c")
    draw_text(mx, my + mh + 4, "15: DEEP SPACE", 0.85, GREY)
    draw_text(mx, my + mh + 18, "Numbers match the panels.", 0.85, GREY)
    # panels 5-10 (2 cols x 3 rows)
    px0, py0 = 340, 256
    pcw, pch = 336, 62
    for j in range(6):
        tag, head, dek, _ic, _loc, vsrc = PANELS[j]
        x = px0 + (j % 2) * (pcw + 6)
        y = py0 + (j // 2) * (pch + 4)
        badge(x, y, 5 + j, 18)
        draw_text(x + 24, y + 2, tag + "  ·  " + vsrc, 0.8, RED)
        y2 = draw_para(x, y + 20, head, 1.12, INK, pcw - 24, leading=14.5)
        draw_text(x, y2 + 1, truncate(dek, 0.9, pcw), 0.9, GREY)
        if j % 2 == 0:
            vline(x + pcw + 3, y, pch, LIGHTGREY)
    hline(0, 450, W, INK, 1)
    # ---- panels 11-16 (3 cols x 2 rows) ----
    px0, py0 = 8, 456
    pcw, pch = 330, 54
    for j in range(6, 12):
        tag, head, dek, _ic, _loc, vsrc = PANELS[j]
        x = px0 + (j - 6) % 3 * (pcw + 6)
        y = py0 + (j - 6) // 3 * (pch + 4)
        badge(x, y, 5 + j, 18)
        draw_text(x + 24, y + 2, tag + "  ·  " + vsrc, 0.8, RED)
        draw_para(x, y + 20, head, 1.1, INK, pcw - 24, leading=14)
        if (j - 6) % 3 < 2:
            vline(x + pcw + 3, y, pch, LIGHTGREY)
    hline(0, 570, W, INK, 1)
    # ---- UTC timeline strip ----
    draw_text(8, 576, "THE DAY IN UTC", 0.95, INK)
    axis_y = 612
    hline(8, axis_y, W - 16, RULE, 1)
    colw = (W - 16) / 6
    for i, (part, ev) in enumerate(TIMELINE):
        cx = 8 + colw * i + colw / 2
        circle(cx, axis_y, 4, RED)
        draw_text(cx, 594, part, 0.85, RED, align="c")
        draw_para(cx - colw / 2 + 6, axis_y + 8, ev, 0.8, INK, colw - 12,
                  leading=10.5, max_lines=2)
    hline(0, 652, W, INK, 2)
    # ---- briefs ----
    draw_text(8, 658, "ALSO ON FRIDAY 27 NOVEMBER", 1.05, INK)
    draw_text(W - 8, 658, "36 MORE STORIES", 0.95, RED, align="r")
    cols = [
        [("H", "AMERICAS")] + [("B", i) for i in range(0, 6)]
        + [("H", "EUROPE")] + [("B", i) for i in range(6, 12)],
        [("B", i) for i in range(12, 14)]
        + [("H", "MIDDLE EAST")] + [("B", i) for i in range(14, 19)]
        + [("H", "AFRICA")] + [("B", i) for i in range(19, 24)],
        [("B", i) for i in range(24, 26)]
        + [("H", "ASIA")] + [("B", i) for i in range(26, 32)]
        + [("H", "OCEANIA & MORE")] + [("B", i) for i in range(32, 36)],
    ]
    row_h = 19.5
    by0 = 680
    for ci, col in enumerate(cols):
        x = 8 + ci * 340
        for ri, (kind, val) in enumerate(col):
            y = by0 + ri * row_h
            if kind == "H":
                draw_text(x, y, val, 0.85, RED)
            else:
                n = 17 + val
                draw_text(x, y, str(n) + ".", 0.95, RED)
                draw_text(x + 26, y, truncate(BRIEFS[val][1], 0.95, 306), 0.95, INK)
    hline(0, 946, W, INK, 1)
    # ---- date check ----
    draw_text(8, 950, "DATE CHECK - NOT TODAY'S NEWS", 0.95, RED)
    for i, item in enumerate(DATECHECK):
        x = 8 + (i % 3) * 340
        y = 966 + (i // 3) * 18
        draw_text(x, y, "X " + truncate(item, 0.9, 330), 0.9, GREY)
    hline(0, 1000, W, INK, 1)
    # ---- footer ----
    draw_text(8, 1006, SOURCES, 0.78, GREY)


# ---------------------------------------------------------------------- png --
def chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += fb[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    draw()
    n = write_png(os.path.join(outdir, "entry.png"))
    print(f"wrote {outdir}/entry.png ({n} bytes)")


if __name__ == "__main__":
    main()
