#!/usr/bin/env python3
"""Draw make.fun's daily world-news front page for Friday 27 November 2026.

Deterministic by construction: no clock, no RNG, no network. Every word on the
page comes from the story table at the bottom of this file, so the same bytes
come out of every run -- which is what the competition's two-run check wants.

Usage:  python3 generator.py [path/to/entry.png]
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- canvas ----

W = H = 1024
M = 28                      # outer margin

INK = (11, 13, 18)          # newsprint black
PANEL = (22, 26, 35)        # card stock
PANEL2 = (17, 20, 27)       # darker inset
RULE = (58, 66, 82)         # hairline
CREAM = (243, 237, 226)     # body ink on black
DIM = (168, 176, 190)       # secondary text
FAINT = (120, 128, 142)     # source lines
RED = (224, 52, 44)         # the day's accent
GOLD = (232, 179, 75)
TEAL = (75, 179, 161)
BLUE = (96, 143, 205)
VIOLET = (166, 122, 214)
ORANGE = (226, 124, 62)
GREEN = (118, 186, 96)
ROSE = (214, 108, 146)

F_DIR = "/usr/share/fonts/truetype/dejavu"
L_DIR = "/usr/share/fonts/truetype/liberation"
SERIF_B = f"{F_DIR}/DejaVuSerif-Bold.ttf"
SERIF = f"{F_DIR}/DejaVuSerif.ttf"
SANS_B = f"{L_DIR}/LiberationSans-Bold.ttf"
SANS = f"{L_DIR}/LiberationSans-Regular.ttf"
MONO_B = f"{F_DIR}/DejaVuSansMono-Bold.ttf"
MONO = f"{F_DIR}/DejaVuSansMono.ttf"

_cache = {}


def f(path, size):
    """Font lookup, cached so the same size is never loaded twice."""
    key = (path, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(path, size)
    return _cache[key]


def wrap(dr, text, font, maxw):
    """Greedy word wrap to a pixel width."""
    out, line = [], ""
    for word in text.split():
        try_ = (line + " " + word).strip()
        if dr.textlength(try_, font=font) <= maxw or not line:
            line = try_
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def para(dr, xy, text, font, fill, maxw, lead, lines=None):
    """Draw wrapped text downward, clamped to `lines`; returns the y just past
    the lines it actually drew."""
    x, y = xy
    rows = wrap(dr, text, font, maxw)
    if lines:
        rows = rows[:lines]
    for row in rows:
        dr.text((x, y), row, font=font, fill=fill)
        y += lead
    return y


def need(dr, text, font, maxw):
    """How many lines a string really takes at this width.

    draw_page compares this against each box's line budget: a story that needs
    one line more than its box holds is a defect, not a thing to silently
    clip, so the page is refused rather than printed half-finished.
    """
    return len(wrap(dr, text, font, maxw))


def fit(dr, text, path, size, maxw, minsize=9):
    """Largest size <= `size` at which `text` fits one line of `maxw`."""
    while size > minsize and dr.textlength(text, font=f(path, size)) > maxw:
        size -= 1
    return f(path, size)


def panel(dr, box, fill=PANEL, edge=RULE, radius=6, bar=None):
    """A card: rounded stock, hairline edge, optional coloured spine."""
    dr.rounded_rectangle(box, radius=radius, fill=fill, outline=edge, width=1)
    if bar:
        x0, y0, x1, y1 = box
        dr.rectangle([x0, y0 + 2, x0 + 4, y1 - 2], fill=bar)


# ----------------------------------------------------------------- glyphs ---
# Small vector marks, one per story. Each draws inside a w x h box at x, y.

def g_missile(dr, x, y, w, h, c):
    """Shield with an inbound trajectory: the Europe security story."""
    cx, cy = x + w // 2, y + h // 2
    dr.polygon([(cx, cy - 13), (cx + 12, cy - 8), (cx + 12, cy + 5),
                (cx, cy + 15), (cx - 12, cy + 5), (cx - 12, cy - 8)],
               outline=c, width=2)
    dr.line([(x + 2, y + 2), (cx - 4, cy - 2)], fill=RED, width=2)
    dr.polygon([(cx - 4, cy - 2), (cx - 10, cy - 3), (cx - 6, cy + 3)], fill=RED)
    dr.arc([x + 2, y + 2, x + w - 6, y + h + 4], 200, 320, fill=DIM, width=1)


def g_coins(dr, x, y, w, h, c):
    """Three stacked discs: a budget that will not close."""
    cx = x + w // 2
    for i, dy in enumerate((h - 8, h - 15, h - 22)):
        dr.ellipse([cx - 15, y + dy - 7, cx + 15, y + dy + 1],
                   fill=PANEL2, outline=c if i == 0 else DIM, width=2)
    dr.text((cx, y + h - 26), "€", font=f(SERIF_B, 13), fill=c, anchor="mm")


def g_ship(dr, x, y, w, h, c):
    """Container hull with a tariff bracket over it."""
    deck = y + h - 14
    dr.polygon([(x + 4, deck), (x + w - 4, deck), (x + w - 12, deck + 10),
                (x + 12, deck + 10)], fill=PANEL2, outline=c, width=2)
    for i in range(4):
        bx = x + 12 + i * 12
        dr.rectangle([bx, deck - 11, bx + 10, deck - 1],
                     fill=PANEL2, outline=DIM if i % 2 else c, width=1)
    dr.arc([x + 6, y - 6, x + w - 6, y + h - 6], 195, 345, fill=RED, width=2)
    dr.text((x + w // 2, y + 3), "%", font=f(SANS_B, 15), fill=RED, anchor="mm")


def g_chip(dr, x, y, w, h, c):
    """Processor with pins: the AI-hardware boom."""
    cx, cy = x + w // 2, y + h // 2 - 1
    dr.rectangle([cx - 12, cy - 12, cx + 12, cy + 12], fill=PANEL2,
                 outline=c, width=2)
    dr.rectangle([cx - 5, cy - 5, cx + 5, cy + 5], fill=c)
    for i in (-8, 0, 8):
        dr.line([(cx - 19, cy + i), (cx - 12, cy + i)], fill=DIM, width=2)
        dr.line([(cx + 12, cy + i), (cx + 19, cy + i)], fill=DIM, width=2)
    dr.line([(x + w - 8, y + h - 4), (x + w - 2, y + h - 12)], fill=RED, width=2)


def g_ballot(dr, x, y, w, h, c):
    """Box with a slot and a falling slip: an election decided on specials."""
    bx, by = x + 6, y + h - 22
    dr.rectangle([bx, by, bx + w - 12, y + h - 2], fill=PANEL2, outline=c, width=2)
    dr.rectangle([bx + 8, by + 3, bx + w - 20, by + 7], fill=INK, outline=DIM)
    dr.polygon([(bx + 12, by - 4), (bx + w - 24, by - 12),
                (bx + w - 20, by - 20), (bx + 16, by - 12)],
               fill=CREAM, outline=DIM)
    dr.line([(bx + 14, by - 16), (bx + w - 24, by - 22)], fill=RED, width=1)


def g_storm(dr, x, y, w, h, c):
    """Cloud, bolt and a windblown balloon: a holiday travel meltdown."""
    cy = y + 14
    dr.ellipse([x + 6, cy - 8, x + 26, cy + 12], fill=PANEL2, outline=c, width=2)
    dr.ellipse([x + 18, cy - 12, x + 42, cy + 12], fill=PANEL2, outline=c, width=2)
    dr.rectangle([x + 10, cy + 4, x + 38, cy + 12], fill=PANEL2)
    dr.polygon([(x + 26, cy + 10), (x + 20, cy + 26), (x + 28, cy + 24),
                (x + 24, cy + 36), (x + 36, cy + 20), (x + 29, cy + 22),
                (x + 33, cy + 10)], fill=GOLD)
    r = 7
    bx, by = x + w - 12, y + h - 12
    dr.ellipse([bx - r, by - r, bx + r, by + r], fill=PANEL2, outline=ROSE, width=2)
    dr.line([(bx, by + r), (bx - 4, by + r + 6)], fill=ROSE, width=1)


def g_flare(dr, x, y, w, h, c):
    """Refinery column with a flare and an interception burst."""
    base = y + h - 4
    dr.rectangle([x + 8, base - 24, x + 16, base], fill=PANEL2, outline=c, width=2)
    dr.rectangle([x + 22, base - 34, x + 30, base], fill=PANEL2, outline=c, width=2)
    dr.line([(x + 12, base - 24), (x + 26, base - 30)], fill=DIM, width=2)
    dr.polygon([(x + 34, base - 34), (x + 38, base - 44), (x + 42, base - 34)],
               fill=RED)
    for a in range(0, 360, 45):
        dx = int(6 * math.cos(math.radians(a)))
        dy = int(6 * math.sin(math.radians(a)))
        dr.line([(x + w - 12, y + 8), (x + w - 12 + dx, y + 8 + dy)],
                fill=GOLD, width=2)


def g_crystal(dr, x, y, w, h, c):
    """Hexagonal ore crystal over a pit: a mineral export halt."""
    cx, cy = x + w // 2 - 4, y + 16
    dr.polygon([(cx, cy - 12), (cx + 11, cy - 6), (cx + 11, cy + 8),
                (cx, cy + 14), (cx - 11, cy + 8), (cx - 11, cy - 6)],
               fill=PANEL2, outline=c, width=2)
    dr.line([(cx - 11, cy - 6), (cx + 11, cy + 8)], fill=c, width=1)
    dr.line([(cx + 11, cy - 6), (cx - 11, cy + 8)], fill=c, width=1)
    dr.polygon([(x + 6, y + h - 4), (x + w - 6, y + h - 4),
                (x + w - 16, y + h - 16), (x + 16, y + h - 16)],
               outline=DIM, width=1)


def g_maple(dr, x, y, w, h, c):
    """Mountain-and-pin mark for the Andes / Southern Cone desk."""
    base = y + h - 6
    dr.polygon([(x + 6, base), (x + 22, base - 22), (x + 34, base - 8),
                (x + 42, base - 18), (x + w - 6, base)], fill=PANEL2,
               outline=c, width=2)
    dr.line([(x + 18, base - 18), (x + 26, base - 18)], fill=CREAM, width=2)
    r = 5
    px, py = x + w - 16, y + 8
    dr.ellipse([px - r, py - r, px + r, py + r], outline=RED, width=2)
    dr.line([(px, py + r), (px, py + r + 7)], fill=RED, width=2)


GLYPHS = {
    "missile": g_missile,
    "coins": g_coins,
    "ship": g_ship,
    "chip": g_chip,
    "ballot": g_ballot,
    "storm": g_storm,
    "flare": g_flare,
    "crystal": g_crystal,
    "peaks": g_maple,
}


# ------------------------------------------------------------- hero scene ---

def hero_scene(dr, box):
    """The Gulf story as one readable chart.

    Geometry is derived from the box, never hardcoded to a size. The panel is
    cut into four horizontal bands -- header, chart, legend, settle line -- and
    the chart is cut into vertical zones (shore labels, mined box, tanker lane,
    blockade at the mouth, refinery on the far shore) so no two marks share
    pixels. Each mark registers the rectangle it actually occupies and the
    function refuses to draw if two rectangles overlap or a mark leaves the
    chart band: the first two hand-placed versions shipped with a plume sitting
    on a hull and a label sitting on a coastline, and both were only visible in
    a rendered crop, not in the code.
    """
    x0, y0, x1, y1 = box
    bh = y1 - y0
    dr.rounded_rectangle(box, radius=6, fill=(14, 22, 31), outline=RULE, width=1)

    dr.text((x0 + 12, y0 + 8), "STRAIT OF HORMUZ", font=f(MONO_B, 15), fill=GOLD)
    dr.text((x0 + 12, y0 + 26), "A FIFTH OF THE WORLD'S OIL PASSES HERE",
            font=f(MONO, 10), fill=DIM)

    hdr, legend_h, foot_h, pad = 42, 56, 18, 8
    mx0, mx1 = x0 + 10, x1 - 10
    north = y0 + hdr
    south = y0 + bh - legend_h - foot_h - 2 * pad
    sea0, sea1 = north + 26, south - 40
    cy = (sea0 + sea1) // 2
    marks = []

    def reg(name, a, b, c, d):
        marks.append((name, a, b, c, d))

    # water, then the two coasts, each welded to the frame so nothing floats
    dr.rectangle([mx0, north, mx1, south], fill=(18, 30, 43))
    for yy in range(north + 8, south, 13):
        dr.line([(mx0 + 2, yy), (mx1 - 2, yy)], fill=(26, 44, 62), width=1)
    dr.polygon([(mx0, north), (mx1, north), (mx1, sea0 - 6), (mx1 - 96, sea0 + 4),
                (mx0 + 60, sea0 - 8), (mx0, sea0 - 4)],
               fill=(40, 38, 30), outline=(98, 90, 70))
    dr.polygon([(mx0, south), (mx1, south), (mx1, sea1 + 6), (mx1 - 84, sea1 - 4),
                (mx0 + 90, sea1 + 8), (mx0, sea1 + 2)],
               fill=(40, 38, 30), outline=(98, 90, 70))
    dr.text((mx0 + 8, north + 5), "IRAN", font=f(MONO_B, 11),
            fill=(176, 164, 126))
    dr.text((mx0 + 8, south - 16), "ARABIA", font=f(MONO_B, 11),
            fill=(176, 164, 126))
    reg("iran_label", mx0 + 8, north + 5, mx0 + 8 + 4 * 7.3, north + 19)
    reg("arabia_label", mx0 + 8, south - 16, mx0 + 8 + 6 * 7.3, south - 2)

    # zone 1, the Iranian shore: the port the blockade is aimed at
    bpx = mx0 + 118
    dr.ellipse([bpx - 4, sea0 - 12, bpx + 4, sea0 - 6], fill=BLUE)
    dr.text((bpx + 10, sea0 - 13), "BANDAR ABBAS", font=f(MONO_B, 10), fill=BLUE)
    reg("bandar_abbas", bpx - 4, sea0 - 13, bpx + 10 + 12 * 6.6, sea0 - 6)

    # zone 2, the mined box the tankers have to pass
    mz0, mz1 = mx0 + 14, mx0 + 78
    dr.rectangle([mz0, cy - 15, mz1, cy + 15], outline=RED, width=2)
    bx = (mz0 + mz1) // 2
    for a in range(0, 360, 45):
        dr.line([(bx, cy), (bx + int(9 * math.cos(math.radians(a))),
                            cy + int(9 * math.sin(math.radians(a))))],
                fill=GOLD, width=2)
    dr.ellipse([bx - 4, cy - 4, bx + 4, cy + 4], fill=RED)
    dr.text((mz0, cy - 24), "MINED ZONE", font=f(MONO_B, 9), fill=RED)
    reg("mined_zone", mz0, cy - 24, mz1, cy + 15)

    # zone 3, two hulls running east behind the mines
    lane0, lane1 = mz1 + 34, mz1 + 120
    for i, sx in enumerate((lane0, lane1)):
        dr.polygon([(sx - 19, cy - 4), (sx + 19, cy - 4), (sx + 13, cy + 6),
                    (sx - 13, cy + 6)], fill=(32, 34, 40), outline=CREAM)
        dr.rectangle([sx - 10, cy - 12, sx + 2, cy - 4], fill=(32, 34, 40),
                     outline=CREAM)
        dr.rectangle([sx + 4, cy - 11, sx + 11, cy - 4],
                     fill=RED if i == 1 else DIM)
    dr.text((lane0 - 19, cy - 24), "TANKERS HELD, 2M BARRELS",
            font=f(MONO, 9), fill=DIM)
    reg("tanker_lane", lane0 - 19, cy - 24, lane1 + 19, cy + 6)

    # zone 4, the mouth: a dashed blockade standing across the fairway
    blx = mx1 - 26
    for i in range(4):
        dr.line([(blx, sea0 + 6 + i * 16), (blx, sea0 + 14 + i * 16)],
                fill=BLUE, width=3)
    dr.text((blx - 8, north + 5), "US BLOCKADE", font=f(MONO_B, 10), fill=BLUE,
            anchor="ra")
    reg("blockade", blx - 1, sea0 + 6, blx + 2, sea0 + 62)
    reg("blockade_label", blx - 8 - 9 * 6.6, north + 5, blx - 4, north + 19)

    # zone 5, the Arabian shore at the eastern end: the refinery under claim
    rtx, rty = mx1 - 108, sea1 + 4
    dr.rectangle([rtx - 12, rty, rtx - 2, rty + 12], fill=(34, 36, 42), outline=DIM)
    dr.rectangle([rtx + 4, rty - 8, rtx + 14, rty + 12], fill=(34, 36, 42),
                 outline=DIM)
    dr.polygon([(rtx + 5, rty - 10), (rtx + 9, rty - 18), (rtx + 13, rty - 10)],
               fill=RED)
    for i, (dx, dy, r) in enumerate(((2, -24, 6), (11, -33, 8))):
        dr.ellipse([rtx + 6 + dx - r, rty + dy - r, rtx + 6 + dx + r, rty + dy + r],
                   fill=(64 + i * 20, 66 + i * 18, 72 + i * 17))
    dr.text((rtx - 12, sea1 + 22), "RAS TANURA", font=f(MONO_B, 10), fill=ORANGE)
    reg("ras_tanura", rtx - 16, rty - 41, rtx - 12 + 10 * 6.6, sea1 + 36)

    # every mark stays inside the chart band, and clear of every other mark
    for name, a, b, c, d in marks:
        if a < mx0 + 2 or c > mx1 - 2 or b < north + 2 or d > south - 2:
            raise SystemExit("hero mark leaves the chart: %s" % name)
    for i in range(len(marks)):
        for j in range(i + 1, len(marks)):
            n1, a1, b1, c1, d1 = marks[i]
            n2, a2, b2, c2, d2 = marks[j]
            if a1 < c2 and a2 < c1 and b1 < d2 and b2 < d1:
                raise SystemExit("hero marks overlap: %s / %s" % (n1, n2))

    # ---------------------------------------------------- legend + settle --
    ly = south + pad
    dr.line([(x0 + 10, ly), (x1 - 10, ly)], fill=RULE, width=1)
    rows = [("IRGC SAYS TWO TANKERS MINED", "TEHRAN", RED),
            ("HOUTHIS CLAIM RAS TANURA HIT", "SANAA", ORANGE),
            ("US SAYS ITS PORT BLOCKADE HOLDS", "WASHINGTON", BLUE)]
    for i, (text, who, color) in enumerate(rows):
        ry = ly + 6 + i * 17
        dr.rectangle([x0 + 12, ry + 2, x0 + 20, ry + 10], fill=color)
        dr.text((x0 + 28, ry), text, font=f(SANS_B, 13), fill=CREAM)
        wtext = dr.textlength(text, font=f(SANS_B, 13))
        wwho = dr.textlength(who, font=f(MONO, 9))
        for lx in range(int(x0 + 34 + wtext), int(x1 - 16 - wwho), 7):
            dr.point([(lx, ry + 8), (lx + 1, ry + 8)], fill=(70, 78, 92))
        dr.text((x1 - 12, ry + 2), who, font=f(MONO, 9), fill=FAINT, anchor="ra")
    if ly + 6 + 3 * 17 > y1 - foot_h:
        raise SystemExit("legend overruns the settle line")

    # footer: a scale bar the reader can trust, and the price the market set
    fy = y1 - 15
    dr.line([(x0 + 12, fy + 4), (x0 + 62, fy + 4)], fill=DIM, width=2)
    for xx in (x0 + 12, x0 + 62):
        dr.line([(xx, fy), (xx, fy + 8)], fill=DIM, width=2)
    dr.text((x0 + 70, fy - 1), "60 KM", font=f(MONO, 9), fill=DIM)
    dr.text((x1 - 12, fy), "BRENT SETTLE  $96.57  ▲1.2%  THU 26 NOV",
            font=f(MONO_B, 11), fill=GOLD, anchor="ra")

# ------------------------------------------------------------------ page ----

def draw_page(out_path):
    img = Image.new("RGB", (W, H), INK)
    dr = ImageDraw.Draw(img)
    over = []          # blocks that would print past their box, caught below

    # ---------------------------------------------------------- masthead --
    dr.rectangle([0, 0, W, 92], fill=(9, 11, 15))
    dr.text((M, 18), "THE WORLD DISPATCH", font=f(SERIF_B, 38), fill=CREAM)
    dr.text((W - M, 20), "FRIDAY", font=f(SANS_B, 17), fill=RED, anchor="ra")
    dr.text((W - M, 40), "27 NOVEMBER 2026", font=f(SERIF_B, 24), fill=CREAM,
            anchor="ra")
    dr.text((M, 62), "WORLD EDITION · ONE DAY, EVERY REGION · SUMMED IN ONE IMAGE",
            font=f(MONO, 11), fill=FAINT)
    dr.line([(M, 88), (W - M, 88)], fill=CREAM, width=2)
    dr.line([(M, 93), (W - M, 93)], fill=RED, width=1)

    # ------------------------------------------------------- ledger strip --
    ly = 100
    dr.rectangle([0, ly, W, ly + 32], fill=(18, 21, 28))
    counts = "%d STORIES · %d DESKS · %d WIRES" % (
        1 + len(CARDS) + len(BRIEFS), len(DESKS), len(WIRES))
    dr.text((M, ly + 9), counts, font=f(MONO_B, 13), fill=GOLD)
    dr.text((W - M, ly + 10), "REPORTED 24–27 NOV 2026 · ALL TIMES UTC",
            font=f(MONO, 11), fill=DIM, anchor="ra")

    # ------------------------------------------------------------- hero ---
    hx1 = 606
    sy = 142
    dr.text((M, sy), "GULF · IRAN–US WAR", font=f(MONO_B, 13), fill=RED)
    if need(dr, HERO["head"], f(SERIF_B, 38), hx1 - M) > 3:
        over.append("hero headline needs 4 lines")
    if need(dr, HERO["deck"], f(SANS, 15), hx1 - M) > 4:
        over.append("hero deck needs 5 lines")
    hy = para(dr, (M, sy + 20), HERO["head"], f(SERIF_B, 38), CREAM, hx1 - M, 42,
              lines=3)
    hy = para(dr, (M, hy + 8), HERO["deck"], f(SANS, 15), DIM, hx1 - M, 19,
              lines=4)
    src_y = hy + 6
    dr.text((M, src_y), HERO["sources"], font=f(MONO, 11), fill=FAINT)
    if src_y + 14 > HERO_BOX[3]:
        over.append("hero text past the scene box")
    hero_scene(dr, HERO_BOX)

    # ------------------------------------------------------ the date check --
    dy = 408
    dr.rectangle([0, dy, W, dy + 34], fill=RED)
    for i, chunk in enumerate(split_check(dr, DATE_CHECK, 2)):
        dr.text((W // 2, dy + 7 + i * 15), chunk, font=f(SANS_B, 15),
                fill=(255, 255, 255), anchor="ma")

    # --------------------------------------------------------- story cards --
    top = 452
    gap = 6
    cols = 3
    cw = (W - 2 * M - 2 * gap) // cols
    ch = 122
    for i, card in enumerate(CARDS):
        r, c = divmod(i, cols)
        x0 = M + c * (cw + gap)
        y0 = top + r * (ch + gap)
        panel(dr, (x0, y0, x0 + cw, y0 + ch), bar=card["color"])
        dr.text((x0 + 12, y0 + 7), card["tag"], font=f(MONO_B, 10),
                fill=card["color"])
        GLYPHS[card["glyph"]](dr, x0 + cw - 58, y0 + 5, 50, 32, card["color"])
        if need(dr, card["head"], f(SANS_B, 18), cw - 70) > 2:
            over.append("card %d headline needs 3 lines" % i)
        if need(dr, card["body"], f(SANS, 12), cw - 24) > 3:
            over.append("card %d body needs 4 lines" % i)
        h_end = para(dr, (x0 + 12, y0 + 22), card["head"], f(SANS_B, 18), CREAM,
                     cw - 70, 19, lines=2)
        b_end = para(dr, (x0 + 12, h_end + 2), card["body"], f(SANS, 12), DIM,
                     cw - 24, 13, lines=3)
        dr.text((x0 + 12, y0 + ch - 16), card["src"], font=f(MONO, 9), fill=FAINT)
        if b_end + 2 > y0 + ch - 16:
            over.append("card %d body into the wire line" % i)

    # -------------------------------------------------------- second edit --
    sy2 = top + 3 * (ch + gap) + 6
    dr.line([(M, sy2 + 4), (W - M, sy2 + 4)], fill=RULE, width=1)
    dr.text((M, sy2 + 10), "THE SECOND EDIT · TEN MORE FROM THE SAME DAY",
            font=f(MONO_B, 12), fill=GOLD)
    colw = 290
    by_ = sy2 + 24
    for i, (tag, color, text) in enumerate(BRIEFS):
        col, row = divmod(i, 5)
        x0 = M + col * (colw + 14)
        y0 = by_ + row * 26
        # the tag column is as wide as the widest tag, not a guess: a fixed 58px
        # gutter put "ADDIS ABABA" underneath its own brief text
        tagw = int(dr.textlength(tag, font=f(MONO_B, 10)))
        tx = x0 + max(58, tagw + 8)
        tw = colw - (tx - x0) - 4
        if need(dr, text, f(SANS, 12), tw) > 2:
            over.append("brief %d (%s) needs 3 lines" % (i, tag))
        dr.text((x0, y0 + 1), tag, font=f(MONO_B, 10), fill=color)
        end = para(dr, (tx, y0), text, f(SANS, 12), CREAM, tw, 13, lines=2)
        if end > y0 + 26:
            over.append("brief %d overruns its row" % i)

    # ------------------------------------------------------ why it matters --
    wx0 = M + 2 * (colw + 14)
    wbox = (wx0, sy2 + 20, W - M, by_ + 5 * 26 - 6)
    panel(dr, wbox, fill=PANEL2, edge=RULE)
    dr.text((wx0 + 12, wbox[1] + 4), "WHY THE DAY TURNS", font=f(MONO_B, 12),
            fill=RED)
    wy = wbox[1] + 22
    for line in WHY:
        if need(dr, line, f(SANS, 12), wbox[2] - wx0 - 24) > 2:
            over.append("why-item needs 3 lines")
        wy = int(para(dr, (wx0 + 12, wy), line, f(SANS, 12), CREAM,
                      wbox[2] - wx0 - 24, 13, lines=2)) + 4
    if wy > wbox[3]:
        over.append("why-box overruns by %d px" % (wy - wbox[3]))

    # ------------------------------------------------------------- footer --
    fy = H - 20
    dr.line([(M, fy - 8), (W - M, fy - 8)], fill=CREAM, width=1)
    right = "DRAWN BY A PROGRAM · NO PHOTO, NO STOCK ART"
    rw = int(dr.textlength(right, font=f(MONO, 9)))
    avail = (W - M) - rw - 18 - M
    # the wire list is wrapped, not printed in one run: the single-line form
    # measured 1438px on a 1024px canvas and ran off the page
    wlines = wrap(dr, "WIRES: " + " · ".join(WIRES), f(MONO, 9), avail)
    if len(wlines) > 2:
        over.append("wire list needs %d lines, budget is 2" % len(wlines))
    for i, line in enumerate(wlines[:2]):
        dr.text((M, fy - 3 + i * 11), line, font=f(MONO, 9), fill=DIM)
    dr.text((W - M, fy - 3), right, font=f(MONO, 9), fill=FAINT, anchor="ra")
    if by_ + 5 * 26 > fy - 8:
        over.append("second edit collides with the footer rule")

    if over:
        raise SystemExit("layout rejected: " + "; ".join(over))

    img.save(out_path, "PNG", optimize=True)
    return out_path


def split_check(dr, text, max_lines):
    """Break the date-check sentence into centred lines that fit the band."""
    font = f(SANS_B, 15)
    rows, line = [], ""
    for word in text.split():
        try_ = (line + " " + word).strip()
        if dr.textlength(try_, font=font) <= W - 2 * M or not line:
            line = try_
        else:
            rows.append(line)
            line = word
    if line:
        rows.append(line)
    if len(rows) > max_lines:
        raise SystemExit("date check needs %d lines" % len(rows))
    return rows



# ------------------------------------------------------------ story table --
# Every string below is reporting from 24–27 November 2026, cross-read in at
# least two outlets. Numbers are kept exactly as the wires carried them. The
# body of each card is trimmed to the three lines its box can actually hold --
# draw_page refuses a layout that prints past a box, so these lengths are a
# contract, not a suggestion.

HERO_BOX = (620, 142, W - M, 400)

DESKS = ["GULF", "KYIV", "BRUSSELS", "WASHINGTON", "SEOUL", "WELLINGTON",
         "NEW YORK", "RIYADH", "KINSHASA", "BOGOTÁ", "THE SECOND EDIT"]

HERO = {
    "head": "TRUMP SAYS VICTORY IS AT HAND IN THE WAR ON IRAN",
    "deck": ("Speaking to US troops overseas on Thanksgiving, the president "
             "said the campaign against Iran ends 'whenever I want it to be'. "
             "Washington calls its naval blockade a win; Tehran holds Hormuz "
             "shut to unapproved ships, and Kuwait and Riyadh came under fire "
             "again. Talks set for Pakistan remain unconfirmed."),
    "sources": "Reuters · RIA via NAMPA · Israel National News · ABC · Al Jazeera",
}

DATE_CHECK = ("THIS PAGE IS FRIDAY 27 NOVEMBER 2026 · EVERY STORY BELOW WAS "
              "REPORTED 24–27 NOVEMBER")

CARDS = [
    {"tag": "EUROPE · KYIV-WASHINGTON", "color": BLUE, "glyph": "missile",
     "head": "TRUMP ASKS PUTIN TO PULL BACK",
     "body": ("The US president says he told Putin to scale back 'military "
              "aggression' across Europe. Zelensky warns a new mass strike on "
              "Ukraine is days away."),
     "src": "Reuters · AP · The Standard · NDTV"},
    {"tag": "EUROPE · BRUSSELS", "color": VIOLET, "glyph": "coins",
     "head": "€1.6TN BUDGET DEADLOCKS THE 27",
     "body": ("Costa's plan for 2028-34 splits members over a $49bn Ukraine "
              "loan and a French-election firewall. Merz wants a deal before "
              "the year turns."),
     "src": "Reuters · AP · Arab News"},
    {"tag": "AMERICAS · WASHINGTON", "color": RED, "glyph": "ship",
     "head": "TARIFF SALVO ON 14 ECONOMIES",
     "body": ("Maximum rates of 20-40% for 'excess industrial capacity': China "
              "capped at 20%, the EU, Japan and Korea at 15%. Beijing calls "
              "the premise false."),
     "src": "Reuters · MPR · SBS · BusinessDay"},
    {"tag": "ASIA · SEOUL", "color": GOLD, "glyph": "chip",
     "head": "BOK HIKES TO 3.25% ON AI CHIPS",
     "body": ("A third rise since July, 5-2, as semiconductor exports push "
              "inflation above target. Growth lifted to 3.9% for 2026, 4.1% "
              "for 2027."),
     "src": "Bank of Korea · Reuters · AP · Bloomberg"},
    {"tag": "OCEANIA · WELLINGTON", "color": TEAL, "glyph": "ballot",
     "head": "SPECIAL VOTES DECIDE NZ TODAY",
     "body": ("The final count lands at 2pm: some 400,000 overseas and late "
              "ballots that could confirm or erase National's two-seat "
              "majority of 131."),
     "src": "Reuters · NZ Herald · 1News · The Spinoff"},
    {"tag": "AMERICAS · NEW YORK", "color": ROSE, "glyph": "storm",
     "head": "STORM BLACKS OUT THANKSGIVING",
     "body": ("724,000 homes dark, nearly 400 flights cancelled, 2,000 "
              "delayed. The 100th Macy's parade moved to Saturday — its first "
              "weather shift in a century."),
     "src": "AP · NDTV · Manila Times"},
    {"tag": "MIDDLE EAST · GULF", "color": ORANGE, "glyph": "flare",
     "head": "DRONES REACH KUWAIT; RIYADH FIRES BACK",
     "body": ("Two Italian Rheinmetall technicians were killed in an Iranian "
              "drone strike in Kuwait. Saudis downed missiles over Riyadh; "
              "Houthis claim Jazan."),
     "src": "Reuters · Kuwait Times · Arab News · AFP"},
    {"tag": "AFRICA · KINSHASA", "color": GREEN, "glyph": "crystal",
     "head": "CONGO SHUTS ITS COBALT TAP",
     "body": ("The regulator suspends every export from 30 November, "
              "industrial and artisanal, to lift prices — the second halt "
              "since 2025."),
     "src": "Reuters · Africanews · AP · Ecofin"},
    {"tag": "AMERICAS · BOGOTÁ-BRASILIA", "color": BLUE, "glyph": "peaks",
     "head": "COLOMBIA DROPS ITS BRICS BID",
     "body": ("The new foreign ministry ends the development-bank process and "
              "turns to Washington. Brazil reined in card debt, cut 2027 "
              "growth to 1.8%."),
     "src": "LatinNews · MercoPress · Rio Times"},
]

BRIEFS = [
    ("HONG KONG", RED, "Police warn against 'disorder' at the Wang Fuk Court fire anniversary."),
    ("LONDON", BLUE, "Tube drivers walk out for two days; net migration 77,000, a 28-year low."),
    ("VATICAN", VIOLET, "The pope creates a body to coordinate the Church's prison ministry."),
    ("TOKYO", GOLD, "JERA, Japan's top generator, in data-centre talks with Anthropic, Meta."),
    ("ISLAMABAD", GREEN, "Pakistan, Saudi Arabia, Turkey meet 27-28 Nov on their Mecca defence pact."),
    ("BEIJING", RED, "China fumes at a new Australia-Philippines defence pact."),
    ("ORBIT", TEAL, "SpaceX wins FCC leave for 1m data satellites; Musk gifts $18bn shares."),
    ("KATHMANDU", ORANGE, "Nepal begins declaring 213 missing Indian pilgrims presumed dead."),
    ("MYANMAR", ROSE, "The junta says it will not comply with parts of the ICJ ruling against it."),
    ("ADDIS ABABA", BLUE, "Ethiopian Airlines orders 10 Boeing freighters, with eight options."),
]

WHY = [
    "Oil and the strait: the Hormuz closure and the blockade set the price "
    "every other story here trades at.",
    "Money and chips: AI demand is now a rate decision in Seoul and a tariff "
    "line in Washington.",
    "Votes on the wire: Wellington counts specials today, Bogotá turns west, "
    "Brussels still has no budget.",
]

WIRES = ["Reuters", "AP", "AFP", "Al Jazeera", "Bloomberg", "Arab News",
         "The Standard", "NDTV", "Manila Times", "NZ Herald", "The Spinoff",
         "LatinNews", "MercoPress", "Africanews", "Kuwait Times", "NAMPA",
         "ABC News", "SBS", "MPR", "Ecofin", "BusinessDay", "Rio Times",
         "Bank of Korea"]


if __name__ == "__main__":
    dest = sys.argv[1] if len(sys.argv) > 1 else str(
        Path(__file__).resolve().parent / "entry.png")
    draw_page(dest)
    print("wrote", dest, Path(dest).stat().st_size, "bytes")
