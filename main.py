#!/usr/bin/env python3
"""Draw the world news of Saturday 28 November 2026 as one 1024x1024 PNG.

Pure standard library: a tiny canvas, a 5x7 bitmap font, simple vector
pictograms, and a hand-rolled PNG encoder (zlib + struct). Deterministic:
no randomness, no time, no network. Run with:
    MAKEFUN_OUTPUT_DIR=<dir> python3 main.py
writes <dir>/entry.png (defaults to ./out/entry.png).
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (245, 240, 225)   # warm newsprint
INK = (24, 24, 24)
RED = (166, 28, 28)
NAVY = (20, 38, 63)
WHITE = (255, 255, 255)
GREY = (110, 108, 100)
LIGHT = (232, 226, 208)
GOLD = (198, 142, 32)
TEAL = (18, 110, 105)
GREEN = (46, 110, 52)
ORANGE = (196, 96, 20)
PURPLE = (94, 64, 140)
BROWN = (120, 72, 32)

# ------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 pixels, "#" = on, "." = off.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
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
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
}


def text_width(s, scale):
    """Pixel width of string s drawn at the given scale."""
    return len(s) * 6 * scale - scale if s else 0


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.pix = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i], self.pix[i + 1], self.pix[i + 2] = c

    def rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            base = (yy * self.w + max(0, x)) * 3
            for xx in range(max(0, x), min(self.w, x + w)):
                self.pix[base], self.pix[base + 1], self.pix[base + 2] = c
                base += 3

    def hline(self, x0, x1, y, c, t=1):
        for yy in range(y, y + t):
            for x in range(x0, x1 + 1):
                self.set(x, yy, c)

    def vline(self, x, y0, y1, c, t=1):
        for xx in range(x, x + t):
            for y in range(y0, y1 + 1):
                self.set(xx, y, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.set(xx, yy, c)
                else:
                    if abs(d2 - r * r) <= r:
                        self.set(xx, yy, c)

    def ring(self, cx, cy, r, c, t=3):
        for k in range(t):
            self.circle(cx, cy, r - k, c, fill=False)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        # Filled triangle via barycentric test over its bounding box.
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_center(self, x0, x1, y, s, scale, c):
        tw = text_width(s, scale)
        self.text(x0 + (x1 - x0 - tw) // 2, y, s, scale, c)

    def wrapped(self, x, y, s, scale, max_w, c, line_h=None):
        """Word-wrap s into lines of at most max_w px; returns lines used."""
        if line_h is None:
            line_h = 7 * scale + 4
        max_chars = max(1, (max_w + scale) // (6 * scale))
        words = s.split(" ")
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines):
            self.text(x, y + i * line_h, ln, scale, c)
        return len(lines)


# ------------------------------------------------------------------ icons
def icon_explosion(cv, x, y, s, c1, c2):
    """Starburst blast over a small building."""
    cx, cy = x + s // 2, y + s // 3
    for k in range(8):
        ang = k * 3.14159 / 4
        dx = int(math.cos(ang) * s * 0.42)
        dy = int(math.sin(ang) * s * 0.42)
        cv.tri(cx, cy, cx + dx, cy + dy,
               cx + int(math.cos(ang + 0.5) * s * 0.16),
               cy + int(math.sin(ang + 0.5) * s * 0.16), c1 if k % 2 == 0 else c2)
    cv.circle(cx, cy, s // 8, c2)
    bx, by = x + s // 6, y + int(s * 0.62)
    bw, bh = int(s * 0.66), int(s * 0.30)
    cv.rect(bx, by, bw, bh, c1)
    cv.tri(bx - 6, by, bx + bw // 2, by - 14, bx + bw + 6, by, c1)
    for wx in range(3):
        cv.rect(bx + 8 + wx * (bw // 3), by + 8, 10, 10, PAPER)


def icon_drone(cv, x, y, s, c1, c2):
    cx, cy = x + s // 2, y + s // 2
    arm = s // 3
    cv.line(cx - arm, cy - arm // 2, cx + arm, cy + arm // 2, c1)
    cv.line(cx - arm, cy + arm // 2, cx + arm, cy - arm // 2, c1)
    for px, py in ((cx - arm, cy - arm // 2), (cx + arm, cy + arm // 2),
                   (cx - arm, cy + arm // 2), (cx + arm, cy - arm // 2)):
        cv.circle(px, py, s // 9, c2)
        cv.line(px - s // 7, py, px + s // 7, py, c1)
    cv.rect(cx - s // 6, cy - s // 10, s // 3, s // 5, c1)
    cv.circle(cx, cy + s // 5, s // 14, c2)


def icon_ballot(cv, x, y, s, c1, c2):
    bx, by = x + s // 6, y + int(s * 0.42)
    bw, bh = int(s * 0.66), int(s * 0.44)
    cv.rect(bx, by, bw, bh, c1)
    cv.rect(bx, by, bw, 10, c2)
    # dark slot the slip drops through, centred on the lid
    cv.rect(bx + bw // 2 - 16, by - 2, 32, 8, INK)
    cv.rect(bx + bw // 2 - 4, by - 2, 8, 6, PAPER)
    # ballot slip going in, with a thick double-stroke check mark
    cv.rect(bx + bw // 4, y + s // 8, bw // 2, int(s * 0.30), WHITE)
    cv.rect(bx + bw // 4 + 2, y + s // 8 + 2, bw // 2 - 4, int(s * 0.30) - 4, WHITE)
    # check mark: two parallel strokes so it stays legible when small
    for off in (0, 3):
        cv.line(bx + bw // 4 + 6, y + s // 5 + 8 + off,
                bx + bw // 4 + 14, y + s // 5 + 18 + off, c2)
        cv.line(bx + bw // 4 + 14, y + s // 5 + 18 + off,
                bx + bw // 4 + 30, y + s // 8 + 2 + off, c2)
    # second slip peeking out behind the first, for depth
    cv.rect(bx + bw // 4 + 8, y + s // 8 - 8, bw // 2 - 16, 10, LIGHT)


def icon_parliament(cv, x, y, s, c1, c2):
    bx, by = x + s // 8, y + int(s * 0.30)
    bw = int(s * 0.75)
    cv.tri(bx - 6, by, bx + bw // 2, by - int(s * 0.22), bx + bw + 6, by, c1)
    cv.rect(bx, by, bw, int(s * 0.42), c1)
    for k in range(4):
        colx = bx + 10 + k * (bw - 20) // 3
        cv.rect(colx, by + 6, 8, int(s * 0.42) - 12, PAPER)
    cv.rect(bx - 4, by + int(s * 0.42), bw + 8, 8, c2)


def icon_scales(cv, x, y, s, c1, c2):
    cx, cy = x + s // 2, y + s // 2
    cv.vline(cx, y + s // 8, y + int(s * 0.78), c1, 4)
    cv.line(x + s // 8, y + s // 4, x + int(s * 0.875), y + s // 4, c1)
    for sx in (x + s // 8, x + int(s * 0.875)):
        cv.line(sx, y + s // 4, sx - 16, y + int(s * 0.52), c1)
        cv.line(sx, y + s // 4, sx + 16, y + int(s * 0.52), c1)
        cv.line(sx - 16, y + int(s * 0.52), sx + 16, y + int(s * 0.52), c1)
        cv.tri(sx - 16, y + int(s * 0.52), sx + 16, y + int(s * 0.52),
               sx, y + int(s * 0.52) + 14, c2)
    cv.rect(cx - 14, y + int(s * 0.78), 28, 8, c1)


def icon_budget(cv, x, y, s, c1, c2):
    bx, by = x + s // 8, y + int(s * 0.55)
    bw = int(s * 0.75)
    heights = (int(s * 0.18), int(s * 0.28), int(s * 0.40))
    for k, hh in enumerate(heights):
        colx = bx + k * (bw // 3) + 6
        cv.rect(colx, by - hh, bw // 3 - 12, hh, c1 if k < 2 else c2)
    cv.line(bx, by - int(s * 0.42), bx + bw, by - int(s * 0.50), c2)
    cv.tri(bx + bw - 12, by - int(s * 0.50) - 8, bx + bw - 12,
           by - int(s * 0.50) + 8, bx + bw + 4, by - int(s * 0.50), c2)
    cv.rect(bx, by, bw, 5, c1)


def icon_cross(cv, x, y, s, c1, c2):
    cx, cy = x + s // 2, y + s // 2
    cv.circle(cx, cy, int(s * 0.40), c1)
    cv.rect(cx - 8, cy - int(s * 0.24), 16, int(s * 0.48), WHITE)
    cv.rect(cx - int(s * 0.24), cy - 8, int(s * 0.48), 16, WHITE)
    cv.circle(cx, cy, int(s * 0.40), c2, fill=False)


# --------------------------------------------------------------- stories
# Verified from AP / Reuters via The Hindu, Focus Taiwan, SCMP, Dawn,
# and a 28 Nov 2026 world-news roundup: all events of 28 Nov 2026.
FEATURED = {
    "tag": "AFGHANISTAN",
    "title": "BLAST BESIDE SCHOOL KILLS 7",
    "body": ("AN EXPLOSIVES DEPOT BLOWS UP NEXT TO A SCHOOL IN KUNAR. "
             "SEVEN STUDENTS ARE KILLED AND ABOUT 97 PEOPLE ARE HURT."),
    "icon": "explosion",
    "color": RED,
}

STORIES = [
    {"tag": "UKRAINE WAR", "title": "RECORD DRONE NIGHT",
     "body": ("RUSSIA SAYS IT SHOT DOWN 1,246 UKRAINIAN DRONES "
              "OVERNIGHT. KYIV PROPOSES A BLACK SEA CEASEFIRE."),
     "icon": "drone", "color": NAVY},
    {"tag": "TAIWAN", "title": "TAIWAN VOTES, NUCLEAR IS BACK",
     "body": ("KMT WINS 11 OF 22 MAYOR RACES, DPP 10. VOTERS BACK "
              "ENDING THE NUCLEAR-FREE ENERGY POLICY."),
     "icon": "ballot", "color": TEAL},
    {"tag": "AUSTRALIA", "title": "VICTORIA SWINGS RIGHT",
     "body": ("CONSERVATIVES WIN A LANDSLIDE IN VICTORIA, ENDING "
              "12 YEARS OF LABOR RULE IN THE STATE."),
     "icon": "parliament", "color": GREEN},
    {"tag": "KENYA", "title": "CULT LEADER GUILTY",
     "body": ("PAUL MACKENZIE IS CONVICTED OF THE MANSLAUGHTER OF "
              "123 FOLLOWERS HE TOLD TO FAST TO DEATH."),
     "icon": "scales", "color": BROWN},
    {"tag": "GERMANY", "title": "RECORD 556BN BUDGET",
     "body": ("THE BUNDESTAG PASSES A RECORD 556BN EURO BUDGET FOR "
              "2027, WITH 210BN EURO IN NEW BORROWING."),
     "icon": "budget", "color": GOLD},
    {"tag": "GAZA", "title": "TWO MSF STAFF KILLED",
     "body": ("AN ISRAELI STRIKE OUTSIDE A GAZA CITY CLINIC KILLS "
              "TWO MEDICAL AID WORKERS, MSF SAYS."),
     "icon": "cross", "color": RED},
]

ICONS = {
    "explosion": icon_explosion,
    "drone": icon_drone,
    "ballot": icon_ballot,
    "parliament": icon_parliament,
    "scales": icon_scales,
    "budget": icon_budget,
    "cross": icon_cross,
}


# ------------------------------------------------------------------ draw
def draw_header(cv):
    cv.rect(0, 0, W, 158, NAVY)
    cv.hline(24, W - 24, 20, GOLD, 3)
    cv.text_center(24, W - 24, 34, "THE WORLD IN ONE DAY", 2, GOLD)
    # date at scale 6 (was 7): same words, more breathing room on both
    # sides and a clear gap down to the subtitle line below it
    cv.text_center(24, W - 24, 62, "28 NOVEMBER 2026", 6, WHITE)
    cv.text_center(24, W - 24, 124, "SATURDAY  -  WORLD NEWS IN ONE IMAGE", 2, LIGHT)
    cv.hline(24, W - 24, 146, GOLD, 3)


def draw_featured(cv, x, y, w, h):
    s = FEATURED
    cv.rect(x, y, w, h, s["color"])
    # icon disc on the left
    disc_cx, disc_cy = x + 92, y + h // 2
    cv.circle(disc_cx, disc_cy, 74, WHITE)
    ICONS[s["icon"]](cv, disc_cx - 62, disc_cy - 62, 124, s["color"], GOLD)
    tx = x + 190
    cv.text(tx, y + 22, s["tag"], 2, GOLD)
    cv.text(tx, y + 52, s["title"], 3, WHITE)
    cv.wrapped(tx, y + 96, s["body"], 2, w - 190 - 28, WHITE)


def draw_panel(cv, x, y, w, h, s):
    # alternate a faint warm tint so neighbouring panels separate clearly
    bg = WHITE if (s.get("_alt") is None) else s["_alt"]
    cv.rect(x, y, w, h, bg)
    cv.rect(x, y, w, 6, s["color"])
    cv.rect(x, y, 4, h, s["color"])
    # icon area
    ix, iy, isize = x + 18, y + 34, 118
    cv.circle(ix + isize // 2, iy + isize // 2, 56, LIGHT)
    ICONS[s["icon"]](cv, ix, iy, isize, s["color"], s["color"])
    tx = x + 158
    cv.text(tx, y + 22, s["tag"], 2, s["color"])
    # title with extra line height so two-line titles never touch the body
    cv.wrapped(tx, y + 50, s["title"], 2, w - 158 - 18, INK, line_h=22)
    cv.wrapped(tx, y + 112, s["body"], 2, w - 158 - 18, (70, 68, 60))


def draw():
    cv = Canvas(W, H, PAPER)
    draw_header(cv)
    # thin red rule under the navy masthead
    cv.hline(0, W - 1, 158, RED, 4)

    mx, gap = 24, 16
    fw = W - 2 * mx
    fy, fh = 178, 176
    draw_featured(cv, mx, fy, fw, fh)

    # 2 x 3 grid of the remaining stories; alternate a faint warm tint
    # (white / very light newsprint) so adjacent panels read apart
    gw = (fw - gap) // 2
    gh = 196
    gy = fy + fh + gap
    for i, s in enumerate(STORIES):
        s["_alt"] = WHITE if i % 2 == 0 else (250, 246, 236)
        px = mx + (i % 2) * (gw + gap)
        py = gy + (i // 2) * (gh + gap)
        draw_panel(cv, px, py, gw, gh, s)

    # footer
    fy2 = gy + 3 * gh + 2 * gap + 8
    cv.hline(mx, W - mx, fy2, INK, 2)
    cv.text_center(mx, W - mx, fy2 + 10,
                   "SOURCES: AP - REUTERS - THE HINDU - FOCUS TAIWAN - SCMP",
                   2, GREY)
    return cv


# ------------------------------------------------------------------- png
def chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.pix[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    cv = draw()
    path = os.path.join(outdir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
