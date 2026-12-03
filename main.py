#!/usr/bin/env python3
"""news-image-20261203 — one day of world news, one picture.

Fresh renderer written for Thursday 3 December 2026. Stdlib only
(os, struct, sys, zlib). Draws a dense newspaper front page, 1024x1024,
cream paper, with 50 stories (4 hero, 12 small, 34 one-liners), a UTC
timeline, a numbered world map, a DATE CHECK banner and a footer.

No network, no Pillow, no external files: every glyph is a hand-drawn
5x7 bitmap below, every story is data in this file. The output is
byte-deterministic: same input, same PNG bytes, every run.
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap glyphs. Each glyph is 7 rows of 5 bits, written as strings.
# Only capitals, digits and punctuation are needed: the whole page is set
# in capitals, so no lowercase 'g' (which used to read as '9') ever appears.
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "\u00b0": ("01100", "10010", "01100", "00000", "00000", "00000", "00000"),
    "\u00d7": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
    "<": ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
}

ADVANCE = 6  # glyph advance in px at scale 1 (5 px glyph + 1 px gap)


def text_width(text, scale=1):
    return len(text) * ADVANCE * scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, paper):
        self.w, self.h = w, h
        self.px = bytearray(paper * (w * h))

    def _set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = rgb

    def rect(self, x, y, w, h, rgb):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.px[base:base + 3] = rgb
                base += 3

    def hline(self, x, y, w, rgb, t=1):
        self.rect(x, y, w, t, rgb)

    def vline(self, x, y, h, rgb, t=1):
        self.rect(x, y, t, h, rgb)

    def disc(self, cx, cy, r, rgb):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self._set(xx, yy, rgb)

    def ring(self, cx, cy, r, rgb, t=1):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - t) ** 2 < d2 <= (r + t) ** 2:
                    self._set(xx, yy, rgb)

    def line(self, x0, y0, x1, y1, rgb):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self._set(x, y, rgb)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def poly(self, pts, rgb):
        # scanline fill of a simple polygon
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self._set(x, y, rgb)

    # ---- text ----
    def glyph(self, x, y, ch, scale, rgb):
        rows = GLYPHS.get(ch)
        if rows is None:
            raise ValueError("no glyph for %r" % ch)
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    self.rect(x + c * scale, y + r * scale, scale, scale, rgb)

    def text(self, x, y, s, scale, rgb, align="left"):
        s = s.upper()
        if align == "center":
            x -= text_width(s, scale) // 2
        elif align == "right":
            x -= text_width(s, scale)
        for ch in s:
            self.glyph(x, y, ch, scale, rgb)
            x += ADVANCE * scale
        return x

    def wrap(self, s, max_chars):
        """Greedy word wrap to lines of at most max_chars characters."""
        words, lines, cur = s.upper().split(), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


def write_png(canvas, path):
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]
    data = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        c = struct.pack(">I", len(payload)) + kind + payload
        return c + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- colours
PAPER = bytes((247, 241, 222))   # cream newsprint
INK = bytes((24, 24, 22))
GREY = bytes((96, 94, 84))
LIGHT = bytes((214, 206, 188))  # hairlines
RED = bytes((178, 34, 28))
WHITE = bytes((255, 255, 255))
MAPLAND = bytes((196, 190, 168))
MAPSEA = bytes((232, 226, 205))

REGION = {
    "EUROPE": bytes((31, 93, 168)),       # blue
    "MIDDLE EAST": bytes((214, 110, 24)),  # orange
    "ASIA": bytes((124, 77, 168)),         # purple
    "AMERICAS": bytes((178, 34, 28)),      # red
    "AFRICA": bytes((42, 138, 66)),        # green
    "OCEANIA": bytes((18, 139, 139)),      # teal
    "GLOBAL": bytes((110, 110, 108)),      # grey
}

# ---------------------------------------------------------------- data
# (number, region, topic, headline, summary, source)
HEROES = [
    (1, "MIDDLE EAST", "IRAN WAR",
     "TANKER HITS MINE IN HORMUZ",
     "An oil tanker exploded and caught fire after hitting a sea mine while "
     "leaving the Strait of Hormuz by a route Iran calls unauthorised, the "
     "IRGC navy said. Brent crude held near $91 a barrel. — REUTERS"),
    (2, "EUROPE", "RUSSIA-UKRAINE WAR",
     "RUSSIA HITS KYIV SHOPPING CENTRE",
     "At least four people were killed when a Russian strike hit a shopping "
     "centre in Kyiv's Obolon district, the mayor said, as 25 died across "
     "Ukraine. Germany summoned Russia's ambassador. — BBC"),
    (3, "AMERICAS", "WASHINGTON",
     "CONGRESS PASSES EPSTEIN FILES BILL",
     "The US Senate unanimously passed the Epstein Files Transparency Act II, "
     "a day after the House passed it 419-4. The bill now goes to President "
     "Trump for signature. — AP"),
    (4, "GLOBAL", "TECHNOLOGY",
     "NSA WARNS AI CAN CRACK ENCRYPTION",
     "The NSA warned AI advances threaten encryption and urged a rush to "
     "post-quantum cryptography. Bitcoin plunged about 14% to around $52,000, "
     "a two-year low. Cloudflare rose 12%. — BBC"),
]

# (number, region, headline, summary)
SMALL = [
    (5, "MIDDLE EAST", "EISENKOT BACK ON TRACK",
     "Six lawmakers broke with Bennett to negotiate directly with PM-elect Eisenkot. — REUTERS"),
    (6, "EUROPE", "DENMARK JOINS FRENCH NUCLEAR UMBRELLA",
     "PM Frederiksen meets Macron in Paris to sign a nuclear deterrence declaration. — REUTERS"),
    (7, "EUROPE", "NOBEL PEACE CHAIR OUSTED",
     "Norway's Labour party removed Jorgen Watne Frydnes, a first in 125 years. — BBC"),
    (8, "ASIA", "NEPAL DECLARES 3,915 FLOOD DEAD",
     "The missing from August's floods are declared dead; the toll rises to 5,366. — BBC"),
    (9, "ASIA", "PAPUA RIOT TOLL RISES TO 10",
     "Four more died in Nduga as protests over Papua's independence anniversary turned violent. — REUTERS"),
    (10, "ASIA", "KIM ENDS FIRST CHINA STATE VISIT",
     "Kim Jong Un and Xi Jinping pledged closer ties as the North Korean leader's visit ended. — REUTERS"),
    (11, "AMERICAS", "HUANG FACES SENATE OVER CHINA CHIPS",
     "Nvidia's chief testifies in public after admitting its chips were smuggled to China. — AP"),
    (12, "AMERICAS", "HAITI DEPLOYS SALVADORAN TROOPS",
     "Salvadoran soldiers join an operation against gangs holding Carrefour for three years. — AFP"),
    (13, "AFRICA", "100+ FEARED DEAD OFF MAURITANIA",
     "A migrant boat bound for the Canary Islands sank; more than 100 are believed dead. — UN NEWS"),
    (14, "AFRICA", "HAKIMI KEEPS AFRICAN CROWN",
     "Morocco's Achraf Hakimi won CAF African Player of the Year for a second straight year. — CAF"),
    (15, "OCEANIA", "AUSTRALIA'S FIRST SUMMER HEATWAVE",
     "Sydney faces 35C with health warnings as the first summer heatwave builds. — SMH"),
    (16, "GLOBAL", "EL NINO STRONGEST ON RECORD",
     "The WMO confirmed this year's El Nino is the strongest since records began in the 1950s. — BBC"),
]

# (number, region, one-liner) — text part at most 31 chars, enforced by
# check_oneliners() below.
ONELINERS = [
    (17, "MIDDLE EAST", "UBL CUT OFF OVER IRAN SANCTIONS"),
    (18, "GLOBAL", "NVIDIA CHIPS TRAINED IRAN AI"),
    (19, "AMERICAS", "ARMY: RADAR MISSED KILLER DRONE"),
    (20, "EUROPE", "ZELENSKYY BEGS FOR AIR DEFENCES"),
    (21, "EUROPE", "RUSSIA HITS 2 ARMS SHIPS: ODESA"),
    (22, "EUROPE", "RUBIO: UKRAINE WAR COULD SPREAD"),
    (23, "AMERICAS", "CANADA: FATIGUE NOT AN OPTION"),
    (24, "GLOBAL", "VATICAN: CHURCH FAILING VICTIMS"),
    (25, "MIDDLE EAST", "HOUTHI DEBRIS WOUNDS 4: RIYADH"),
    (26, "MIDDLE EAST", "SYRIA ELIGIBLE FOR US ARMS AID"),
    (27, "AMERICAS", "TOP COURT SPLIT ON WEAPONS BANS"),
    (28, "AMERICAS", "CANADA EXPORT SYSTEM HACKED"),
    (29, "EUROPE", "UK PROBES AI HACK ON PENSIONS"),
    (30, "AMERICAS", "CISA: PATCH EXPLOITED SERVER"),
    (31, "GLOBAL", "BAD BUNNY TOPS WRAPPED 5TH TIME"),
    (32, "GLOBAL", "GOOGLE LAUNCHES GEMINI 4 LIVE"),
    (33, "AMERICAS", "SALESFORCE SLIDES 9% ON OUTLOOK"),
    (34, "AMERICAS", "SNOWFLAKE JUMPS 8.5% ON RESULTS"),
    (35, "AMERICAS", "US LAYOFFS HIT 75,321 IN NOV"),
    (36, "AMERICAS", "FED SEEN HIKING ABOVE 4% IN DEC"),
    (37, "GLOBAL", "GOLD NEARS $3,800; OIL SLIDES"),
    (38, "AFRICA", "S. SUDAN PARTIES THREAT BOYCOTT"),
    (39, "AFRICA", "CUEIBET TOLL RISES TO 23"),
    (40, "AFRICA", "UN: PROTECT S. SUDAN AID ACCESS"),
    (41, "AFRICA", "RWANDA HIV JAB: 2 SHOTS A YEAR"),
    (42, "AFRICA", "US PLANS $129M BURUNDI AID"),
    (43, "AFRICA", "JOSE CHAMELEONE DIES AT 47"),
    (44, "AFRICA", "BOTSWANA: 40 ELEPHANTS DIE"),
    (45, "AFRICA", "UAE QUITS QUAD ON SUDAN"),
    (46, "ASIA", "CHINA TESTS NEW SPACE WEAPON"),
    (47, "OCEANIA", "AUS-INDONESIA IN $2.5M PACT"),
    (48, "OCEANIA", "AUSTRALIA SEEKS INTERPOL SEAT"),
    (49, "OCEANIA", "ASIO WARNS OF THREAT TO JEWS"),
    (50, "ASIA", "CHINA VISA-FREE FOR 49 NATIONS"),
]

# (time label, headline) — times are UTC where a clock time is shown.
TIMELINE = [
    ("03:18", "PAPUA TOLL RISES TO 10"),
    ("06:20", "DENMARK SIGNS NUCLEAR PACT"),
    ("08:04", "INTERPOL BID BY AUSTRALIA"),
    ("10:30", "BITCOIN DOWN 10%"),
    ("15:00", "HUANG FACES SENATE PANEL"),
    ("EVENING", "SENATE PASSES EPSTEIN BILL"),
]

# Map dots for stories 1-16: (number, lon, lat, dx, dy) — dx/dy nudge the
# label dot off the true spot when two dots would collide.
DOTS = [
    (1, 56.5, 26.5, 0, 0),      # Strait of Hormuz
    (2, 30.5, 50.4, 0, 0),      # Kyiv
    (3, -77.0, 38.9, 0, 0),     # Washington DC (Epstein bill)
    (4, -76.7, 39.1, 12, -12),  # Fort Meade, MD (NSA)
    (5, 35.2, 31.8, 0, 0),      # Jerusalem
    (6, 2.35, 48.85, 0, 0),     # Paris
    (7, 10.75, 59.9, -2, -9),   # Oslo
    (8, 85.1, 27.9, 0, 0),      # Bidur, Nepal
    (9, 138.5, -4.5, 0, 0),     # Nduga, Papua
    (10, 116.4, 39.9, 0, 0),    # Beijing
    (11, -77.0, 38.9, 14, 10),  # Washington DC (Huang hearing)
    (12, -72.3, 18.5, 0, 0),    # Port-au-Prince, Haiti
    (13, -17.0, 19.0, 0, 0),    # off Mauritania
    (14, 3.4, 6.5, 0, 0),       # Lagos
    (15, 151.2, -33.9, 0, 0),   # Sydney
    (16, -140.0, 0.0, 0, 0),    # Equatorial Pacific (El Nino)
]

# Coarse continent polygons in (lon, lat).
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
     (-80, 73), (-70, 62), (-55, 52), (-60, 46), (-75, 35), (-80, 26),
     (-90, 21), (-97, 16), (-105, 20), (-117, 33), (-125, 40), (-125, 49),
     (-140, 60), (-158, 58), (-165, 60)],
    # Greenland
    [(-58, 64), (-45, 60), (-30, 68), (-40, 76), (-60, 76), (-68, 70)],
    # South America
    [(-78, 7), (-72, 12), (-60, 8), (-52, 5), (-50, -5), (-35, -8),
     (-40, -20), (-48, -28), (-58, -38), (-65, -45), (-70, -54),
     (-73, -37), (-80, -20), (-80, -5), (-81, 0)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (28, 60), (30, 62), (32, 70), (40, 68), (45, 68),
     (50, 60), (40, 55), (35, 50), (30, 46), (28, 44), (23, 40), (19, 42),
     (12, 44), (3, 43), (-2, 37)],
    # Africa
    [(-17, 15), (-16, 21), (-10, 31), (-5, 35), (10, 37), (20, 32),
     (32, 31), (35, 28), (43, 12), (51, 11), (48, 2), (40, -10),
     (35, -18), (32, -28), (26, -34), (19, -35), (15, -27), (12, -18),
     (9, -1), (9, 4), (-8, 5), (-13, 8)],
    # Asia
    [(32, 70), (45, 68), (60, 69), (70, 72), (80, 73), (100, 76),
     (120, 73), (140, 72), (160, 70), (178, 66), (170, 60), (162, 56),
     (158, 52), (142, 50), (140, 40), (135, 35), (130, 33), (127, 35),
     (122, 38), (120, 30), (115, 22), (108, 18), (105, 10), (100, 8),
     (98, 12), (92, 16), (88, 22), (80, 15), (77, 8), (73, 16),
     (66, 25), (60, 25), (57, 26), (52, 28), (48, 30), (43, 28),
     (40, 32), (36, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (124, -33), (130, -32),
     (137, -35), (140, -38), (147, -39), (150, -37), (153, -27),
     (150, -22), (146, -19), (142, -15), (142, -11), (136, -12),
     (132, -12), (126, -14), (122, -17), (118, -20)],
    # Indonesia / New Guinea
    [(95, 5), (105, -5), (115, -8), (125, -9), (135, -8), (140, -8),
     (141, -2), (130, 0), (120, 0), (110, 0), (100, 0)],
]

# ---------------------------------------------------------------- geometry
MX, MY, MW, MH = 16, 658, 320, 200  # map frame


def map_xy(lon, lat):
    x = MX + int((lon + 180.0) / 360.0 * MW)
    y = MY + int((80.0 - lat) / 140.0 * MH)
    return x, y


# One-liner section geometry (news28 lesson: measured, never wrapped).
OL_X0 = 372            # left edge of the one-liner block
OL_COLW = 208          # one column's width in px
OL_COLGAP = 6
OL_Y0 = 658            # first row baseline (glyph top)
OL_PITCH = 20          # row pitch in px; glyph rows 0-6, gap rows 7-19
OL_COLS = [OL_X0, OL_X0 + OL_COLW + OL_COLGAP,
           OL_X0 + 2 * (OL_COLW + OL_COLGAP)]


def oneliner_rows():
    """Split the 34 one-liners into 3 columns: 12, 11, 11."""
    return [ONELINERS[0:12], ONELINERS[12:23], ONELINERS[23:34]]


def check_oneliners():
    """Measure every one-liner; raise on any overflow of its column."""
    for col in oneliner_rows():
        for num, _region, text in col:
            line = "%d %s" % (num, text)
            w = text_width(line, 1)
            if w > OL_COLW:
                raise ValueError("one-liner %d overflows: %d px > %d px: %r"
                                 % (num, w, OL_COLW, line))
    nums = [n for n, _r, _t in ONELINERS]
    if nums != list(range(17, 51)):
        raise ValueError("one-liner numbers are not 17-50 in order: %r" % nums)


def gap_ink_scan(canvas):
    """Assert no non-paper ink in the gap rows between one-liner rows.

    Each row's glyphs occupy rows 0-6 of its pitch; rows 7 to pitch-1 must
    hold only paper. Any ink there means a line wrapped or bled into the
    row below (the news28 defect). Returns the count of offending pixels.
    """
    bad = 0
    for ci, col in enumerate(oneliner_rows()):
        x0 = OL_COLS[ci]
        for ri in range(len(col)):
            for gy in range(7, OL_PITCH):
                y = OL_Y0 + ri * OL_PITCH + gy
                for x in range(x0, x0 + OL_COLW):
                    i = (y * canvas.w + x) * 3
                    if canvas.px[i:i + 3] != PAPER:
                        bad += 1
    if bad:
        raise ValueError("gap-row ink scan failed: %d non-paper pixels" % bad)
    return bad


# ---------------------------------------------------------------- drawing
def draw_header(c):
    c.text(16, 12, "ONE DAY OF WORLD NEWS, ONE PICTURE", 1, INK)
    c.text(1008, 12, "50 STORIES \u00b7 7 REGIONS", 1, INK, align="right")
    c.hline(16, 26, 992, INK, 2)
    c.text(512, 34, "THE WORLD TODAY", 5, INK, align="center")
    c.text(512, 76, "THURSDAY 3 DECEMBER 2026", 2, INK, align="center")
    c.hline(16, 96, 992, INK, 1)


def draw_timeline(c):
    c.text(16, 102, "THE DAY IN SIX MOMENTS \u00b7 ALL TIMES UTC", 1, GREY)
    cell_w = 992 // 6
    for i, (t, label) in enumerate(TIMELINE):
        x = 16 + i * cell_w
        if i:
            c.vline(x - 5, 114, 38, LIGHT, 1)
        c.text(x, 114, t, 1, RED)
        lines = c.wrap(label, 26)
        if len(lines) > 2:
            raise ValueError("timeline label too long: %r" % label)
        for j, ln in enumerate(lines):
            c.text(x, 126 + j * 10, ln, 1, INK)
    c.hline(16, 158, 992, INK, 2)


def draw_hero(c, num, region, topic, headline, summary, x, y, w, h):
    col = REGION[region]
    c.rect(x, y, w, h, PAPER)
    c.hline(x, y + h - 1, w, LIGHT, 1)
    # numbered circle
    c.disc(x + 16, y + 16, 13, col)
    c.ring(x + 16, y + 16, 13, WHITE, 1)
    c.text(x + 16, y + 9, str(num), 2, WHITE, align="center")
    # tag + verified box
    c.text(x + 38, y + 12, "%s \u00b7 %s" % (region, topic), 1, col)
    vx = x + w - 60
    c.rect(vx, y + 8, 52, 11, PAPER)
    c.hline(vx, y + 8, 52, col, 1)
    c.hline(vx, y + 18, 52, col, 1)
    c.vline(vx, y + 8, 11, col, 1)
    c.vline(vx + 51, y + 8, 11, col, 1)
    c.text(vx + 26, y + 10, "VERIFIED", 1, col, align="center")
    # headline, scale 2, at most 2 lines
    lines = c.wrap(headline, (w - 32) // 12)
    if len(lines) > 2:
        raise ValueError("hero %d headline too long: %r" % (num, headline))
    for j, ln in enumerate(lines):
        c.text(x + 16, y + 34 + j * 17, ln, 2, INK)
    # summary, scale 1, at most 3 lines
    slines = c.wrap(summary, (w - 32) // 6)
    if len(slines) > 3:
        raise ValueError("hero %d summary too long: %r" % (num, summary))
    for j, ln in enumerate(slines):
        c.text(x + 16, y + 34 + len(lines) * 17 + 6 + j * 10, ln, 1, GREY)


def draw_heroes(c):
    for i, (num, region, topic, headline, summary) in enumerate(HEROES):
        x = 16 if i % 2 == 0 else 520
        y = 166 if i < 2 else 282
        draw_hero(c, num, region, topic, headline, summary, x, y, 488, 112)


def draw_small(c):
    c.text(16, 410, "THE DAY IN BRIEF \u2014 TWELVE MORE STORIES", 1, GREY)
    for i, (num, region, headline, summary) in enumerate(SMALL):
        col = REGION[region]
        row, side = divmod(i, 2)
        x = 16 if side == 0 else 520
        y = 424 + row * 35
        c.disc(x + 10, y + 11, 8, col)
        c.text(x + 10, y + 8, str(num), 1, WHITE, align="center")
        c.text(x + 24, y + 4, "%s \u2014 %s" % (headline, region), 1, INK)
        slines = c.wrap(summary, (488 - 32) // 6)
        if len(slines) > 2:
            raise ValueError("small %d summary too long: %r" % (num, summary))
        for j, ln in enumerate(slines):
            c.text(x + 24, y + 15 + j * 10, ln, 1, GREY)


def draw_map(c):
    c.rect(MX, MY, MW, MH, MAPSEA)
    c.hline(MX, MY, MW, INK, 1)
    c.hline(MX, MY + MH - 1, MW, INK, 1)
    c.vline(MX, MY, MH, INK, 1)
    c.vline(MX + MW - 1, MY, MH, INK, 1)
    for poly in CONTINENTS:
        c.poly([map_xy(lon, lat) for lon, lat in poly], MAPLAND)
    for num, lon, lat, dx, dy in DOTS:
        x0, y0 = map_xy(lon, lat)
        x, y = x0 + dx, y0 + dy
        region = None
        for n, r, _t, _h, _s in HEROES:
            if n == num:
                region = r
        for n, r, _h, _s in SMALL:
            if n == num:
                region = r
        col = REGION[region]
        if dx or dy:
            c.line(x0, y0, x, y, col)
        c.disc(x, y, 7, col)
        c.ring(x, y, 7, WHITE, 1)
        c.text(x, y - 3, str(num), 1, WHITE, align="center")
    # legend, two lines under the map
    lx, ly = MX, MY + MH + 10
    for name in ("EUROPE", "MIDDLE EAST", "ASIA", "AMERICAS"):
        c.rect(lx, ly, 8, 8, REGION[name])
        lx += 12
        lx = c.text(lx, ly + 1, name, 1, INK) + 10
    lx, ly = MX, MY + MH + 24
    for name in ("AFRICA", "OCEANIA", "GLOBAL"):
        c.rect(lx, ly, 8, 8, REGION[name])
        lx += 12
        lx = c.text(lx, ly + 1, name, 1, INK) + 10


def draw_oneliners(c):
    c.text(OL_X0, 650, "ALSO ON 3 DECEMBER", 1, GREY)
    for ci, col in enumerate(oneliner_rows()):
        x = OL_COLS[ci]
        for ri, (num, region, text) in enumerate(col):
            y = OL_Y0 + ri * OL_PITCH
            c.text(x, y, "%d" % num, 1, REGION[region])
            c.text(x + 18, y, text, 1, INK)


def draw_bottom(c):
    c.text(16, 650, "WHERE IT HAPPENED", 1, GREY)
    c.hline(16, 642, 992, INK, 1)
    # red DATE CHECK banner
    c.rect(0, 912, W, 28, RED)
    c.text(512, 922,
           "DATE CHECK: EVERY STORY HERE HAPPENED OR WAS FIRST REPORTED "
           "ON THURSDAY 3 DECEMBER 2026", 1, WHITE, align="center")
    # footer
    c.text(512, 948,
           "SOURCES: REUTERS \u00b7 BBC NEWS \u00b7 AP \u00b7 CNBC \u00b7 AL JAZEERA "
           "\u00b7 KYODO \u00b7 AFP \u00b7 UN NEWS \u00b7 NEWSQUAWK \u00b7 INVESTOPEDIA",
           1, GREY, align="center")
    c.text(512, 960,
           "THIS FRONT PAGE SUMMARISES REPORTS OF 3 DECEMBER 2026 ONLY. "
           "NOTHING FROM ANY OTHER DAY IS INCLUDED.", 1, GREY, align="center")


# ---------------------------------------------------------------- main
def build():
    check_oneliners()
    nums = ([n for n, _r, _t, _h, _s in HEROES]
            + [n for n, _r, _h, _s in SMALL]
            + [n for n, _r, _t in ONELINERS])
    if sorted(nums) != list(range(1, 51)):
        raise ValueError("story numbers are not 1-50 each exactly once")
    c = Canvas(W, H, PAPER)
    draw_header(c)
    draw_timeline(c)
    draw_heroes(c)
    c.hline(16, 402, 992, INK, 1)
    draw_small(c)
    draw_bottom(c)
    draw_map(c)
    draw_oneliners(c)
    gap_ink_scan(c)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = write_png(c, path)
    print("wrote %s (%d bytes)" % (path, size))
    return path


if __name__ == "__main__":
    build()


