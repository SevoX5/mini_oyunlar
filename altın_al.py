# -*- coding: utf-8 -*-
"""
NEW GAME!  -  Piksel sanat platform oyunu (Python + Pygame)

Sahne sağa doğru sonsuza kadar devam eder. Boşluklara düşersen bir can kaybedersin,
canların biterse GAME OVER olur ve ENTER ile devam edersin.
Her şey kodla çizilir, dış dosya (resim/ses) gerekmez.

Oyun TAM EKRAN açılır. Sağ üstteki X ile kapatılır, dişli düğmesi (veya ESC) ile
AYARLAR ekranı açılır. Ayarlardan tüm yön/zıplama/atılma tuşlarını değiştirebilirsin.

Varsayılan kontroller:
    ← → / A D      : yürü
    ↑ / W / BOŞLUK : zıpla (havada bir kez daha zıplayabilirsin)
    SHIFT / X      : atılma (şimşek enerjisi harcar)
    ENTER          : GAME OVER sonrası yeniden başla
    ESC            : ayarlar        F11 : tam ekran aç/kapat

Kurulum:  pip install pygame
"""
import math
import random
import array
import sys

import pygame

# ----------------------------------------------------------------------------
# AYARLAR
# ----------------------------------------------------------------------------
W, H = 464, 261          # oyunun "piksel" çözünürlüğü
FPS = 60
GROUND_Y = 227

pygame.mixer.pre_init(22050, -16, 1, 512)
pygame.init()
FS = {"on": True}


def apply_display():
    flags = pygame.SCALED | (pygame.FULLSCREEN if FS["on"] else 0)
    return pygame.display.set_mode((W, H), flags)


try:
    apply_display()
except pygame.error:
    FS["on"] = False
    apply_display()
pygame.display.set_caption("NEW GAME!")
pygame.mouse.set_visible(True)
clock = pygame.time.Clock()
canvas = pygame.Surface((W, H))


def toggle_fullscreen():
    FS["on"] = not FS["on"]
    try:
        apply_display()
    except pygame.error:
        FS["on"] = not FS["on"]
        apply_display()


# ----------------------------------------------------------------------------
# SES (kod ile üretilen basit 8-bit sesler)
# ----------------------------------------------------------------------------
class _NoSound:
    def play(self):
        pass


def make_tone(f0, f1, dur, vol=0.18):
    try:
        rate = 22050
        n = int(rate * dur)
        buf = array.array("h")
        phase = 0.0
        for i in range(n):
            k = i / n
            phase += (f0 + (f1 - f0) * k) / rate
            s = 1 if (phase % 1.0) < 0.5 else -1
            buf.append(int(s * vol * 32767 * (1 - k)))
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return _NoSound()


SND_JUMP = make_tone(300, 620, 0.14)
SND_COIN = make_tone(900, 1400, 0.12)
SND_DASH = make_tone(520, 180, 0.14, 0.14)
SND_HEART = make_tone(500, 1100, 0.30)
SND_FALL = make_tone(420, 90, 0.35, 0.16)
SND_OVER = make_tone(300, 60, 0.7, 0.16)

# ----------------------------------------------------------------------------
# RENKLER
# ----------------------------------------------------------------------------
OUT = (58, 40, 44)
GRASS = (94, 168, 56)
GRASS_L = (150, 214, 84)
GRASS_D = (52, 112, 48)
DIRT = (150, 96, 62)
DIRT_D = (112, 68, 50)
DIRT_L = (178, 120, 78)
BRICK = (188, 112, 74)
BRICK_L = (214, 140, 92)
BRICK_D = (150, 86, 62)
MORTAR = (112, 66, 54)


def lerp(c1, c2, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(c1, c2))


# ----------------------------------------------------------------------------
# PİKSEL FONT (5x7)
# ----------------------------------------------------------------------------
FONT = {
    "N": ["X...X", "XX..X", "XX..X", "X.X.X", "X..XX", "X..XX", "X...X"],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
    "W": ["X...X", "X...X", "X...X", "X.X.X", "X.X.X", "XX.XX", "X...X"],
    "G": [".XXXX", "X....", "X....", "X..XX", "X...X", "X...X", ".XXXX"],
    "A": [".XXX.", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "O": [".XXX.", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "V": ["X...X", "X...X", "X...X", "X...X", ".X.X.", ".X.X.", "..X.."],
    "R": ["XXXX.", "X...X", "X...X", "XXXX.", "X.X..", "X..X.", "X...X"],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
    "D": ["XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "K": ["X...X", "X..X.", "X.X..", "XX...", "X.X..", "X..X.", "X...X"],
    "!": ["X", "X", "X", "X", "X", ".", "X"],
    "0": [".XXX.", "X...X", "X..XX", "X.X.X", "XX..X", "X...X", ".XXX."],
    "1": ["..X..", ".XX..", "..X..", "..X..", "..X..", "..X..", ".XXX."],
    "2": [".XXX.", "X...X", "....X", "...X.", "..X..", ".X...", "XXXXX"],
    "3": ["XXXX.", "....X", "....X", ".XXX.", "....X", "....X", "XXXX."],
    "4": ["...X.", "..XX.", ".X.X.", "X..X.", "XXXXX", "...X.", "...X."],
    "5": ["XXXXX", "X....", "XXXX.", "....X", "....X", "X...X", ".XXX."],
    "6": [".XXX.", "X....", "X....", "XXXX.", "X...X", "X...X", ".XXX."],
    "7": ["XXXXX", "....X", "...X.", "..X..", ".X...", ".X...", ".X..."],
    "8": [".XXX.", "X...X", "X...X", ".XXX.", "X...X", "X...X", ".XXX."],
    "9": [".XXX.", "X...X", "X...X", ".XXXX", "....X", "....X", ".XXX."],
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "C": [".XXXX", "X....", "X....", "X....", "X....", "X....", ".XXXX"],
    "F": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "X...."],
    "H": ["X...X", "X...X", "X...X", "XXXXX", "X...X", "X...X", "X...X"],
    "I": ["XXX", ".X.", ".X.", ".X.", ".X.", ".X.", "XXX"],
    "J": ["....X", "....X", "....X", "....X", "....X", "X...X", ".XXX."],
    "L": ["X....", "X....", "X....", "X....", "X....", "X....", "XXXXX"],
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "Q": [".XXX.", "X...X", "X...X", "X...X", "X.X.X", "X..X.", ".XX.X"],
    "U": ["X...X", "X...X", "X...X", "X...X", "X...X", "X...X", ".XXX."],
    "X": ["X...X", "X...X", ".X.X.", "..X..", ".X.X.", "X...X", "X...X"],
    "Y": ["X...X", "X...X", ".X.X.", "..X..", "..X..", "..X..", "..X.."],
    "Z": ["XXXXX", "....X", "...X.", "..X..", ".X...", "X....", "XXXXX"],
    "?": [".XXX.", "X...X", "....X", "...X.", "..X..", ".....", "..X.."],
    ":": [".", ".", "X", ".", ".", "X", "."],
    "-": [".....", ".....", ".....", "XXXXX", ".....", ".....", "....."],
    ".": [".", ".", ".", ".", ".", ".", "X"],
}

_text_cache = {}


def text_surf(text, scale, ctop, cbot=None, outline=None, shadow=0):
    key = (text, scale, ctop, cbot, outline, shadow)
    if key in _text_cache:
        return _text_cache[key]
    cbot = cbot or ctop
    glyphs = []
    x = 0
    for ch in text.upper():
        if ch == " ":
            x += 3
            continue
        g = FONT.get(ch, FONT["?"])
        glyphs.append((x, g))
        x += len(g[0]) + 1
    tw = max(x - 1, 1)
    pad = 2
    surf = pygame.Surface((tw * scale + pad * 2, 7 * scale + pad * 2 + shadow),
                          pygame.SRCALPHA)
    offs = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    if outline:
        for gx, g in glyphs:
            for ry, row in enumerate(g):
                for rx, c in enumerate(row):
                    if c != "X":
                        continue
                    px = (gx + rx) * scale + pad
                    py = ry * scale + pad
                    for dx, dy in offs:
                        surf.fill(outline, (px + dx, py + dy, scale, scale))
                        if shadow:
                            surf.fill(outline, (px + dx, py + dy + shadow, scale, scale))
    for gx, g in glyphs:
        for ry, row in enumerate(g):
            col = lerp(ctop, cbot, ry / 6)
            for rx, c in enumerate(row):
                if c == "X":
                    surf.fill(col, ((gx + rx) * scale + pad, ry * scale + pad, scale, scale))
    _text_cache[key] = surf
    return surf


# ----------------------------------------------------------------------------
# BİTMAP YARDIMCISI
# ----------------------------------------------------------------------------
def bitmap(rows, pal, scale=1, outline=None):
    pad = 1 if outline else 0
    w = max(len(r) for r in rows)
    h = len(rows)
    s = pygame.Surface((w * scale + 2 * pad, h * scale + 2 * pad), pygame.SRCALPHA)
    if outline:
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in pal:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            s.fill(outline, (x * scale + pad + dx, y * scale + pad + dy, scale, scale))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                s.fill(pal[ch], (x * scale + pad, y * scale + pad, scale, scale))
    return s


# ----------------------------------------------------------------------------
# İKONLAR: kalp, şimşek
# ----------------------------------------------------------------------------
HEART_ROWS = [
    ".XX.XX.",
    "XwXXXXX",
    "XXXXXXX",
    ".XXXXX.",
    "..XXX..",
    "...X...",
]
HEART_FULL = bitmap(HEART_ROWS, {"X": (236, 42, 56), "w": (255, 160, 160)}, 2, (92, 20, 44))
HEART_EMPTY = bitmap(HEART_ROWS, {"X": (130, 176, 228), "w": (180, 212, 245)}, 2, (40, 62, 112))

BOLT_ROWS = [
    "...XXX",
    "..XXX.",
    ".XXX..",
    "XXXXXX",
    "..XXX.",
    ".XXX..",
    ".XX...",
    "X.....",
]
BOLT_ON = bitmap(BOLT_ROWS, {"X": (255, 222, 40)}, 2, (96, 62, 20))
BOLT_OFF = bitmap(BOLT_ROWS, {"X": (118, 150, 202)}, 2, (50, 72, 124))


# ----------------------------------------------------------------------------
# GÖKYÜZÜ (halftone / dither geçişli)
# ----------------------------------------------------------------------------
def make_sky():
    surf = pygame.Surface((W, H))
    top, bot = (66, 142, 228), (138, 202, 244)
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    levels = 7
    cols = [lerp(top, bot, i / (levels - 1)) for i in range(levels)]
    for y in range(H):
        t = y / (H - 1) * (levels - 1)
        i = int(t)
        f = t - i
        for x in range(W):
            thr = (bayer[y & 3][x & 3] + 0.5) / 16
            idx = i + 1 if (f > thr and i + 1 < levels) else i
            surf.set_at((x, y), cols[idx])
    return surf


# ----------------------------------------------------------------------------
# PLATFORM ÇİZİMİ
# ----------------------------------------------------------------------------
def grass_top(surf, x, y, w, rng, rounded=False):
    if rounded:
        pygame.draw.rect(surf, OUT, (x - 1, y - 1, w + 2, 11),
                         border_top_left_radius=9, border_top_right_radius=9)
        pygame.draw.rect(surf, GRASS, (x, y, w, 9),
                         border_top_left_radius=8, border_top_right_radius=8)
    else:
        surf.fill(OUT, (x, y - 1, w, 1))
        surf.fill(GRASS, (x, y, w, 9))
    surf.fill(GRASS_L, (x + 3, y + 1, max(w - 6, 1), 2))
    for _ in range(max(w // 4, 1)):
        px = rng.randint(x + 2, max(x + 2, x + w - 4))
        py = rng.randint(y + 3, y + 7)
        surf.fill(GRASS_D, (px, py, 2, 1))
    surf.fill(GRASS_D, (x, y + 8, w, 1))
    for bx in range(x + 1, x + w - 1, 3):
        l = rng.randint(1, 4)
        surf.fill(GRASS, (bx, y + 9, 2, l))
        surf.fill(GRASS_D, (bx, y + 9 + l - 1, 2, 1))


def floating(surf, x, y, w, h, rng):
    pygame.draw.rect(surf, OUT, (x - 1, y - 1, w + 2, h + 2), border_radius=10)
    pygame.draw.rect(surf, DIRT, (x, y, w, h), border_radius=9)
    for yy in range(y + h - 7, y + h - 2):
        for xx in range(x + 10, x + w - 10):
            if (xx + yy) & 1:
                surf.set_at((xx, yy), DIRT_D)
    for _ in range(w // 6):
        px = rng.randint(x + 8, x + w - 8)
        py = rng.randint(y + 11, y + h - 6)
        surf.fill(DIRT_L if rng.random() < 0.5 else DIRT_D, (px, py, 2, 1))
    grass_top(surf, x, y, w, rng, True)


def brick_block(surf, x, y, w, h, rng):
    surf.fill(MORTAR, (x, y + 9, w, h - 9))
    old = surf.get_clip()
    surf.set_clip(pygame.Rect(x, y, w, h))
    bw, bh = 26, 11
    row = 0
    yy = y + 9
    while yy < y + h:
        xx = x - (bw // 2 if row % 2 else 0)
        while xx < x + w:
            surf.fill(BRICK, (xx + 1, yy + 1, bw - 1, bh - 1))
            surf.fill(BRICK_L, (xx + 1, yy + 1, bw - 1, 1))
            surf.fill(BRICK_D, (xx + 1, yy + bh - 1, bw - 1, 1))
            for _ in range(3):
                surf.fill(BRICK_L, (xx + rng.randint(3, bw - 4), yy + rng.randint(3, bh - 3), 1, 1))
            xx += bw
        yy += bh
        row += 1
    surf.set_clip(old)
    grass_top(surf, x, y, w, rng)
    surf.fill(OUT, (x, y, 1, h))
    surf.fill(OUT, (x + w - 1, y, 1, h))


def make_block_surf(w, h, rng):
    s = pygame.Surface((w, h + 2), pygame.SRCALPHA)
    brick_block(s, 0, 1, w, h, rng)
    return s


def make_float_surf(w, h, rng):
    s = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    floating(s, 1, 1, w, h, rng)
    return s


# ----------------------------------------------------------------------------
# DÜNYA (sonsuz, kaydırmalı)
# ----------------------------------------------------------------------------
COIN_POS = [(174, 101, 0.0), (231, 110, 1.3), (288, 101, 2.6), (171, 192, 3.9),
            (113, 201, 5.2), (228, 201, 0.7), (285, 192, 2.0), (342, 201, 3.3)]
SPARKLES = [(155, 87, 0.0), (242, 92, 1.5), (132, 187, 3.0), (240, 182, 4.5), (354, 185, 6.0)]


class World:
    def __init__(self):
        self.rng = random.Random()
        self.solids = []
        self.oneways = []
        self.sprites = []      # (surface, x, y)
        self.coins = []        # [x, y, faz, canlı]
        self.hearts = []       # [x, y, canlı, bekleme]
        self.flies = []        # [x, y, faz]
        self.sparks = []       # [x, y, faz]
        self.gen_x = 0
        self.build_start()

    # -- yapı taşları
    def add_block(self, x, y, w, h):
        self.sprites.append((make_block_surf(w, h, self.rng), x, y - 1))
        self.solids.append(pygame.Rect(x, y, w, h))

    def add_float(self, x, y, w, h=24):
        self.sprites.append((make_float_surf(w, h, self.rng), x - 1, y - 1))
        self.solids.append(pygame.Rect(x, y, w, h))

    def add_coin(self, x, y):
        self.coins.append([x, y, self.rng.uniform(0, 6.28), True])

    # -- başlangıç sahnesi (görseldeki sahne)
    def build_start(self):
        self.add_float(-10, 60, 102)
        self.add_float(372, 60, 102)
        self.add_float(139, 131, 184)
        self.add_block(0, GROUND_Y, 520, H - GROUND_Y)
        self.add_block(0, 181, 78, 46)
        self.add_block(383, 181, 81, 46)
        for x, y, ph in COIN_POS:
            self.coins.append([x, y, ph, True])
        for x, y, ph in SPARKLES:
            self.sparks.append([x, y, ph])
        self.flies.append([357, 145, 0.0])
        self.hearts.append([423, 162, True, 0])
        self.gen_x = 520

    # -- sonsuz üretim
    def generate_until(self, limit):
        while self.gen_x < limit:
            self.gen_chunk()

    def gen_chunk(self):
        r = self.rng
        x = self.gen_x
        if r.random() < 0.6:                       # boşluk
            gap = r.randint(36, 62)
            for i in range(3):
                self.add_coin(x + gap * (i + 1) // 4,
                              170 - int(26 * math.sin(math.pi * (i + 1) / 4)))
            x += gap
        gw = r.randint(220, 360)
        self.add_block(x, GROUND_Y, gw, H - GROUND_Y)

        block_span = None
        if r.random() < 0.5:                       # yükseltilmiş blok
            bw = r.randint(60, 100)
            bx = x + r.randint(40, gw - bw - 40)
            block_span = (bx - 30, bx + bw + 30)
            top = r.choice([181, 181, 163])
            self.add_block(bx, top, bw, GROUND_Y - top)
            for i in range(3):
                self.add_coin(bx + bw * (i + 1) // 4, top - 24)

        pw = r.randint(80, 150)
        px = x + r.randint(10, max(11, gw - pw))
        if block_span is not None:                 # blokla çakışmasın
            for _ in range(8):
                if px + pw < block_span[0] or px > block_span[1]:
                    break
                px = x + r.randint(10, max(11, gw - pw))
            else:
                px = None
        if px is not None and r.random() < 0.75:   # yüzen platform
            py = r.choice([131, 131, 118])
            self.add_float(px, py, pw)
            n = max(3, pw // 30)
            for i in range(n):
                self.add_coin(px + pw * (i + 1) // (n + 1), py - 24)
            if r.random() < 0.4:                   # üst platform
                uw = r.randint(70, 110)
                ux = px + pw + r.randint(8, 22)
                uy = py - r.choice([55, 62])
                self.add_float(ux, uy, uw)
                n2 = max(2, uw // 32)
                for i in range(n2):
                    self.add_coin(ux + uw * (i + 1) // (n2 + 1), uy - 24)
                if r.random() < 0.3:
                    self.hearts.append([ux + uw // 2, uy - 30, True, 0])
            elif r.random() < 0.15:
                self.hearts.append([px + pw // 2, py - 32, True, 0])

        for _ in range(r.randint(1, 3)):
            self.sparks.append([x + r.randint(0, gw), r.randint(50, 200), r.uniform(0, 6)])
        if r.random() < 0.5:
            self.flies.append([x + r.randint(0, gw), r.randint(100, 180), r.uniform(0, 6)])
        self.gen_x = x + gw

    def cull(self, cam):
        lim = cam - 300
        self.solids = [s for s in self.solids if s.right > lim]
        self.oneways = [s for s in self.oneways if s.right > lim]
        self.sprites = [s for s in self.sprites if s[1] + s[0].get_width() > lim]
        self.coins = [c for c in self.coins if c[0] > lim]
        self.hearts = [c for c in self.hearts if c[0] > lim]
        self.flies = [c for c in self.flies if c[0] > lim - 40]
        self.sparks = [c for c in self.sparks if c[0] > lim]


# ----------------------------------------------------------------------------
# KARAKTER (12x24 piksel, 2x büyütülmüş) - 4 kareli yürüme animasyonu
# ----------------------------------------------------------------------------
PLAYER_PAL = {
    "o": (60, 30, 38), "h": (224, 84, 46), "H": (160, 48, 36),
    "s": (246, 194, 154), "S": (214, 146, 114), "e": (46, 24, 34),
    "j": (156, 48, 58), "J": (112, 32, 48), "p": (126, 74, 78),
    "P": (88, 46, 58), "b": (74, 42, 48),
}
UPPER = [
    "...oooooo...",
    "..ohhhhhho..",
    ".ohhhhhhhho.",
    ".ohhHhhsssso",
    ".ohHhsssesso",
    ".ohHhsssssso",
    "..ohhsssSso.",
    "...oohsSSo..",
    "...ojjjjjjo.",
    "..ojjjjjjjjo",
    "..ojjJjjjjjo",
    "..ojjJjjjjjo",
    "..osjJjjjjso",
    "..ooJJjjjjoo",
    "...opppppppo",
]


def make_legs(sb, sf):
    """sb: arka bacak, sf: ön bacak - alt uçtaki yatay kayma (piksel)."""
    rows = []
    for r in range(9):
        row = ["."] * 12

        def put(x, g):
            for i, ch in enumerate(g):
                xi = x + i
                if 0 <= xi < 12 and ch != ".":
                    row[xi] = ch

        bx = 3 + int(round(sb * r / 8))
        fx = 6 + int(round(sf * r / 8))
        if r < 5:
            gb, gf = "oPPo", "oppo"
        elif r < 7:
            gb = gf = "obbo"
        elif r == 7:
            gb = gf = "obbbo"
        else:
            gb = gf = "ooooo"
        put(bx, gb)
        put(fx, gf)
        rows.append("".join(row))
    return rows


_FRAMES = {"idle": (0, 0), "A": (-3, 3), "P": (-1, 1), "B": (3, -3), "jump": (-2, 3)}
SPR = {}
for _name, (_sb, _sf) in _FRAMES.items():
    _r = bitmap(UPPER + make_legs(_sb, _sf), PLAYER_PAL, 2)
    SPR[_name] = (_r, pygame.transform.flip(_r, True, False))
WALK_CYCLE = ["A", "P", "B", "P"]


class Player:
    w, h = 14, 46

    def __init__(self):
        self.x = 23.0
        self.y = 181.0 - self.h - 20
        self.vx = 0.0
        self.vy = 0.0
        self.grounded = False
        self.stand = None
        self.air = True
        self.coyote = 0
        self.air_time = 0
        self.face = 1
        self.walk_t = 0
        self.dash = 0
        self.energy = 3.0
        self.moving = False
        self.invul = 0
        self.safe = (23.0, 181.0 - self.h)

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def jump(self):
        if self.coyote > 0:
            self.vy = -8.0
            self.air = True
            self.coyote = 0
            self.grounded = False
            SND_JUMP.play()
        elif self.air:
            self.vy = -7.4
            self.air = False
            SND_JUMP.play()

    def cut_jump(self):
        if self.vy < -3:
            self.vy = -3

    def do_dash(self, particles):
        if self.energy >= 1 and self.dash == 0:
            self.energy -= 1
            self.dash = 9
            SND_DASH.play()
            for _ in range(8):
                particles.append([self.x + 7, self.y + 24 + random.randint(-14, 14),
                                  -self.face * random.uniform(0.5, 1.8), random.uniform(-0.3, 0.3),
                                  18, (255, 255, 255)])

    def respawn(self):
        self.x, self.y = self.safe
        self.vx = self.vy = 0.0
        self.dash = 0
        self.invul = 120

    def update(self, ax, world):
        if ax:
            self.face = ax
        self.moving = bool(ax)
        self.vx = ax * 2
        if self.dash > 0:
            self.vx = self.face * 6
            self.vy = 0
            self.dash -= 1
        self.energy = min(3.0, self.energy + 1 / 180)
        if self.invul > 0:
            self.invul -= 1

        # ---- yatay hareket (tam sayı adımlar)
        self.x += self.vx
        if self.x < 0:
            self.x = 0.0
        r = self.rect
        for sr in world.solids:
            if r.colliderect(sr):
                if self.vx > 0:
                    self.x = float(sr.left - self.w)
                elif self.vx < 0:
                    self.x = float(sr.right)
                r = self.rect

        # ---- dikey hareket
        prev_bottom = self.y + self.h
        if self.dash == 0:
            self.vy = min(self.vy + 0.42, 9.0)
        self.y += self.vy
        r = self.rect
        for sr in world.solids:
            if r.colliderect(sr):
                if self.vy >= 0:
                    self.y = float(sr.top - self.h)
                else:
                    self.y = float(sr.bottom)
                self.vy = 0
                r = self.rect
        if self.vy >= 0:
            for pr in world.oneways:
                if r.colliderect(pr) and prev_bottom <= pr.top + 1:
                    self.y = float(pr.top - self.h)
                    self.vy = 0
                    r = self.rect

        # ---- "yerde mi?" kontrolü: 1 piksel aşağıya bakarak (titremeyi önler)
        self.grounded = False
        self.stand = None
        if self.vy >= 0:
            probe = self.rect.move(0, 1)
            for sr in world.solids:
                if probe.colliderect(sr):
                    self.grounded, self.stand = True, sr
                    break
            if not self.grounded:
                for pr in world.oneways:
                    if probe.colliderect(pr) and self.rect.bottom <= pr.top:
                        self.grounded, self.stand = True, pr
                        break
        if self.grounded:
            self.y = float(int(self.y))
            self.vy = 0
            self.air = True
            self.coyote = 6
            self.air_time = 0
            if self.stand.width >= 40:
                sx = min(max(self.x, self.stand.left + 8), self.stand.right - 8 - self.w)
                self.safe = (float(int(sx)), float(self.stand.top - self.h))
        else:
            self.coyote = max(0, self.coyote - 1)
            self.air_time += 1

        if self.moving and self.grounded:
            self.walk_t += 1
        elif not self.moving:
            self.walk_t = 0

    def draw(self, surf, cam):
        if self.invul > 0 and (self.invul // 5) % 2 == 0:
            return
        bob = 0
        if self.air_time > 4:
            name = "jump"
        elif self.moving and self.grounded:
            name = WALK_CYCLE[(self.walk_t // 6) % 4]
            if name == "P":
                bob = 1
        else:
            name = "idle"
        spr = SPR[name][0 if self.face > 0 else 1]
        surf.blit(spr, (int(self.x) + 7 - 12 - cam, int(self.y) + self.h - 48 - bob))


# ----------------------------------------------------------------------------
# DİĞER ÖĞELER
# ----------------------------------------------------------------------------
def draw_coin(surf, cx, cy, t, ph, r=10):
    c = math.cos(t * 3.2 + ph)
    w = max(4, int(abs(c) * 2 * r))
    rect = pygame.Rect(0, 0, w, 2 * r)
    rect.center = (cx, cy)
    pygame.draw.ellipse(surf, (196, 98, 20), rect)
    mid = rect.inflate(-4, -4)
    if mid.w > 1:
        pygame.draw.ellipse(surf, (252, 190, 40), mid)
    inn = rect.inflate(-8, -8)
    if inn.w > 4:
        pygame.draw.ellipse(surf, (255, 214, 74), inn)
    if w > 14:
        surf.fill((255, 244, 160), (cx - w // 2 + 5, cy - r + 5, 2, 3))


def draw_sparkle(surf, x, y, t, ph):
    k = 0.55 + 0.45 * abs(math.sin(t * 2.5 + ph))
    r = int(7 * k)
    s = max(1, int(r * 0.28))
    pts = [(x, y - r), (x + s, y - s), (x + r, y), (x + s, y + s),
           (x, y + r), (x - s, y + s), (x - r, y), (x - s, y - s)]
    pygame.draw.polygon(surf, (224, 122, 34), pts)


def draw_butterfly(surf, cx, cy, t):
    f = 0.35 + 0.65 * abs(math.sin(t * 9))
    wing, out, spot = (250, 214, 40), (120, 76, 20), (214, 150, 24)
    for side in (-1, 1):
        for top, ww, hh in ((cy - 11, 13, 12), (cy - 1, 10, 9)):
            w = int(ww * f) + 2
            x0 = cx + 1 if side == 1 else cx - 1 - w
            rect = pygame.Rect(x0, top, w, hh)
            pygame.draw.ellipse(surf, wing, rect)
            pygame.draw.ellipse(surf, out, rect, 1)
            if w > 7:
                surf.fill(spot, (rect.centerx - 1, rect.centery - 1, 2, 2))
    surf.fill((80, 50, 20), (cx - 1, cy - 7, 3, 15))
    pygame.draw.line(surf, (80, 50, 20), (cx, cy - 7), (cx - 3, cy - 12))
    pygame.draw.line(surf, (80, 50, 20), (cx + 1, cy - 7), (cx + 4, cy - 12))


def draw_arrows(surf, x, y, t):
    offset = int(t * 4) % 4
    pts0 = [(0, 0), (5, 0), (11, 6), (5, 12), (0, 12), (6, 6)]
    for i in range(4):
        white = ((i - offset) % 4) < 2
        col = (240, 246, 255) if white else (252, 206, 52)
        pts = [(x + i * 12 + px, y + py) for px, py in pts0]
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.polygon(surf, OUT, pts, 1)


def draw_winged_heart(surf, cx, cy, t):
    f = 0.75 + 0.25 * math.sin(t * 6)
    wing = [(5, 0), (11, -5), (18, -8), (22, -6), (19, -2), (23, 0), (19, 3), (21, 5), (14, 6), (7, 4)]
    for side in (-1, 1):
        pts = [(cx + side * px, cy - 2 + int(py * f)) for px, py in wing]
        pygame.draw.polygon(surf, (252, 250, 238), pts)
        pygame.draw.polygon(surf, (130, 96, 52), pts, 1)
    surf.blit(HEART_FULL, HEART_FULL.get_rect(center=(cx, cy)))


def draw_notes(surf, t, ox):
    c = (34, 34, 70)
    x = 86 - ox
    y = 148 + int(2 * math.sin(t * 3))
    pygame.draw.ellipse(surf, c, (x - 12, y + 8, 6, 5))
    pygame.draw.line(surf, c, (x - 7, y + 10), (x - 7, y - 1))
    pygame.draw.line(surf, c, (x - 7, y - 1), (x - 3, y + 3))
    y2 = y + 6 + int(2 * math.sin(t * 3 + 1))
    pygame.draw.ellipse(surf, c, (x + 2, y2 + 8, 6, 5))
    pygame.draw.ellipse(surf, c, (x + 11, y2 + 6, 6, 5))
    pygame.draw.line(surf, c, (x + 7, y2 + 10), (x + 7, y2))
    pygame.draw.line(surf, c, (x + 16, y2 + 8), (x + 16, y2 - 2))
    pygame.draw.polygon(surf, c, [(x + 7, y2), (x + 16, y2 - 2), (x + 16, y2 + 1), (x + 7, y2 + 3)])


def make_bubble():
    s = pygame.Surface((38, 30), pygame.SRCALPHA)
    pygame.draw.rect(s, OUT, (0, 0, 38, 22), border_radius=7)
    pygame.draw.rect(s, (255, 255, 255), (1, 1, 36, 20), border_radius=6)
    pygame.draw.polygon(s, OUT, [(7, 20), (16, 20), (6, 29)])
    pygame.draw.polygon(s, (255, 255, 255), [(8, 19), (14, 19), (8, 25)])
    t = text_surf("GO!", 2, (50, 40, 70))
    s.blit(t, (19 - t.get_width() // 2, 11 - t.get_height() // 2))
    return s


HEART_X = [358 + i * 22 for i in range(5)]


# ----------------------------------------------------------------------------
# AYARLAR EKRANI (tuş atama, tam ekran) + SAĞ ÜST DÜĞMELER
# ----------------------------------------------------------------------------
DEFAULT_BINDS = {
    "left": [pygame.K_LEFT, pygame.K_a, None],
    "right": [pygame.K_RIGHT, pygame.K_d, None],
    "jump": [pygame.K_UP, pygame.K_w, pygame.K_SPACE],
    "dash": [pygame.K_LSHIFT, pygame.K_x, pygame.K_RSHIFT],
}
ACTIONS = [("left", "SOL"), ("right", "SAG"), ("jump", "ZIPLA"), ("dash", "ATILMA")]

SLOT_X = [150, 226, 302]
CLOSE_RECT = pygame.Rect(W - 18, 3, 15, 15)
GEAR_RECT = pygame.Rect(W - 36, 3, 15, 15)
FS_RECT = pygame.Rect(150, 168, 146, 20)
BTN_DEF = pygame.Rect(24, 204, 130, 22)
BTN_OK = pygame.Rect(310, 204, 130, 22)
DIM2 = pygame.Surface((W, H), pygame.SRCALPHA)
DIM2.fill((8, 12, 30, 225))


def slot_rect(r, c):
    return pygame.Rect(SLOT_X[c], 62 + r * 26, 70, 20)


def key_label(k):
    if k is None:
        return "-"
    return pygame.key.name(k).upper() or "?"


def draw_box(surf, rect, label, hot=False, active=False, selected=False):
    col = (214, 128, 30) if active else ((74, 106, 178) if hot else (44, 58, 104))
    pygame.draw.rect(surf, OUT, rect.inflate(2, 2), border_radius=5)
    pygame.draw.rect(surf, col, rect, border_radius=4)
    surf.fill(lerp(col, (255, 255, 255), 0.35), (rect.x + 3, rect.y + 1, rect.w - 6, 1))
    if selected:
        pygame.draw.rect(surf, (255, 255, 255), rect.inflate(4, 4), 1, border_radius=6)
    t = text_surf(label, 1, (255, 255, 255), (210, 224, 255))
    surf.blit(t, t.get_rect(center=rect.center))


def draw_corner_buttons(surf, mouse):
    # dişli (ayarlar)
    hot = GEAR_RECT.collidepoint(mouse)
    pygame.draw.rect(surf, OUT, GEAR_RECT.inflate(2, 2), border_radius=4)
    pygame.draw.rect(surf, (110, 128, 170) if hot else (80, 96, 140), GEAR_RECT, border_radius=3)
    cx, cy = GEAR_RECT.center
    for i in range(8):
        a = i * math.pi / 4
        surf.fill((235, 240, 250), (cx + int(round(5 * math.cos(a))) - 1,
                                    cy + int(round(5 * math.sin(a))) - 1, 2, 2))
    pygame.draw.circle(surf, (235, 240, 250), (cx, cy), 3)
    surf.fill((80, 96, 140), (cx, cy, 1, 1))
    # kapatma (X)
    hot = CLOSE_RECT.collidepoint(mouse)
    pygame.draw.rect(surf, OUT, CLOSE_RECT.inflate(2, 2), border_radius=4)
    pygame.draw.rect(surf, (240, 80, 92) if hot else (200, 52, 64), CLOSE_RECT, border_radius=3)
    r = CLOSE_RECT
    pygame.draw.line(surf, (255, 255, 255), (r.x + 4, r.y + 4), (r.right - 5, r.bottom - 5), 2)
    pygame.draw.line(surf, (255, 255, 255), (r.right - 5, r.y + 4), (r.x + 4, r.bottom - 5), 2)


class Settings:
    def __init__(self):
        self.binds = {k: list(v) for k, v in DEFAULT_BINDS.items()}
        self.open = False
        self.sel = [0, 0]
        self.listening = None   # (satır, sütun)

    # -- tuşlar
    def down(self, keys, act):
        return any(k is not None and keys[k] for k in self.binds[act])

    def has(self, act, key):
        return key in self.binds[act]

    def assign(self, r, c, key):
        for a in self.binds:
            for i, k in enumerate(self.binds[a]):
                if k == key:
                    self.binds[a][i] = None
        self.binds[ACTIONS[r][0]][c] = key

    def reset(self):
        self.binds = {k: list(v) for k, v in DEFAULT_BINDS.items()}

    def toggle(self):
        self.open = not self.open
        self.listening = None

    # -- fare
    def hit(self, pos):
        for r in range(4):
            for c in range(3):
                if slot_rect(r, c).collidepoint(pos):
                    return ("slot", r, c)
        if FS_RECT.collidepoint(pos):
            return ("fs",)
        if BTN_DEF.collidepoint(pos):
            return ("def",)
        if BTN_OK.collidepoint(pos):
            return ("ok",)
        return None

    def activate(self, item):
        if item is None:
            self.listening = None
        elif item[0] == "slot":
            self.sel = [item[1], item[2]]
            self.listening = (item[1], item[2])
        elif item[0] == "fs":
            self.listening = None
            toggle_fullscreen()
        elif item[0] == "def":
            self.listening = None
            self.reset()
        elif item[0] == "ok":
            self.listening = None
            self.open = False

    def click(self, pos):
        self.activate(self.hit(pos))

    # -- klavye (ayarlar açıkken)
    @staticmethod
    def max_col(r):
        return 2 if r < 4 else (1 if r == 5 else 0)

    def key(self, e):
        k = e.key
        if self.listening is not None:
            r, c = self.listening
            if k == pygame.K_ESCAPE:
                self.listening = None
            elif k in (pygame.K_BACKSPACE, pygame.K_DELETE):
                self.binds[ACTIONS[r][0]][c] = None
                self.listening = None
            else:
                self.assign(r, c, k)
                self.listening = None
            return
        r, c = self.sel
        if k == pygame.K_ESCAPE:
            self.open = False
        elif k == pygame.K_UP:
            r = max(0, r - 1)
        elif k == pygame.K_DOWN:
            r = min(5, r + 1)
        elif k == pygame.K_LEFT:
            c = max(0, c - 1)
        elif k == pygame.K_RIGHT:
            c = min(self.max_col(r), c + 1)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if r < 4:
                self.activate(("slot", r, c))
            elif r == 4:
                self.activate(("fs",))
            else:
                self.activate(("def",) if c == 0 else ("ok",))
        self.sel = [r, min(c, self.max_col(r))]

    # -- çizim
    def draw(self, surf, mouse):
        surf.blit(DIM2, (0, 0))
        t = text_surf("AYARLAR", 3, (255, 224, 72), (238, 118, 20), (66, 28, 24), 2)
        surf.blit(t, t.get_rect(center=(W // 2, 26)))
        sub = text_surf("TUSA TIKLA VE YENI TUSA BAS", 1, (170, 195, 240))
        surf.blit(sub, sub.get_rect(center=(W // 2, 48)))
        sr, sc = self.sel
        for r, (act, label) in enumerate(ACTIONS):
            y = 62 + r * 26
            lt = text_surf(label, 2, (255, 255, 255), (200, 220, 255), OUT)
            surf.blit(lt, (24, y + 1))
            for c in range(3):
                rect = slot_rect(r, c)
                lis = self.listening == (r, c)
                draw_box(surf, rect, "TUSA BAS" if lis else key_label(self.binds[act][c]),
                         rect.collidepoint(mouse), lis, [sr, sc] == [r, c])
        lt = text_surf("TAM EKRAN", 2, (255, 255, 255), (200, 220, 255), OUT)
        surf.blit(lt, (24, 169))
        draw_box(surf, FS_RECT, "ACIK" if FS["on"] else "KAPALI",
                 FS_RECT.collidepoint(mouse), False, sr == 4)
        draw_box(surf, BTN_DEF, "VARSAYILAN", BTN_DEF.collidepoint(mouse), False, [sr, sc] == [5, 0])
        draw_box(surf, BTN_OK, "DEVAM", BTN_OK.collidepoint(mouse), False, [sr, sc] == [5, 1])
        hint = text_surf("ESC DEVAM   F11 TAM EKRAN   BACKSPACE TUSU SIL", 1, (150, 175, 220))
        surf.blit(hint, hint.get_rect(center=(W // 2, 244)))


HEART_X = [358 + i * 22 for i in range(5)]


# ----------------------------------------------------------------------------
# ANA OYUN
# ----------------------------------------------------------------------------
def quit_game():
    pygame.quit()
    sys.exit()


def main():
    sky = make_sky()
    bubble = make_bubble()
    title = text_surf("NEW GAME!", 3, (255, 224, 72), (238, 118, 20), (66, 28, 24), 2)
    over_title = text_surf("GAME OVER", 3, (255, 120, 110), (220, 40, 50), (60, 14, 24), 2)
    dim = pygame.Surface((W, H), pygame.SRCALPHA)
    dim.fill((10, 16, 40, 150))
    cfg = Settings()

    def new_game():
        return World(), Player()

    world, player = new_game()
    score = 0
    hearts = 3
    state = "play"
    bubble_timer = 360
    particles = []
    frame = 0

    while True:
        t = pygame.time.get_ticks() / 1000.0
        mouse = pygame.mouse.get_pos()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                quit_game()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if CLOSE_RECT.collidepoint(e.pos):
                    quit_game()
                elif GEAR_RECT.collidepoint(e.pos):
                    cfg.toggle()
                elif cfg.open:
                    cfg.click(e.pos)
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_F11:
                    toggle_fullscreen()
                    continue
                if cfg.open:
                    cfg.key(e)
                    continue
                if e.key == pygame.K_ESCAPE:
                    cfg.open = True
                    cfg.listening = None
                    continue
                if state == "over":
                    if e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                        world, player = new_game()
                        score, hearts, state = 0, 3, "play"
                        bubble_timer = 360
                        particles = []
                    continue
                if cfg.has("jump", e.key):
                    player.jump()
                    bubble_timer = 0
                if cfg.has("dash", e.key):
                    player.do_dash(particles)
            elif e.type == pygame.KEYUP and state == "play" and not cfg.open:
                if cfg.has("jump", e.key):
                    player.cut_jump()

        frame += 1
        cam = max(0, int(player.x) - 170)
        world.generate_until(cam + W + 500)
        if frame % 120 == 0:
            world.cull(cam)

        if state == "play" and not cfg.open:
            keys = pygame.key.get_pressed()
            ax = (1 if cfg.down(keys, "right") else 0) - (1 if cfg.down(keys, "left") else 0)
            player.update(ax, world)
            if bubble_timer > 0:
                bubble_timer -= 1
            prect = player.rect

            # boşluğa düşme
            if player.y > H + 30:
                hearts -= 1
                if hearts <= 0:
                    hearts = 0
                    state = "over"
                    SND_OVER.play()
                else:
                    SND_FALL.play()
                    player.respawn()

            # jeton toplama
            for c in world.coins:
                if c[3] and prect.colliderect(pygame.Rect(c[0] - 8, c[1] - 8, 16, 16)):
                    c[3] = False
                    score += 1
                    SND_COIN.play()
                    for _ in range(10):
                        particles.append([c[0], c[1], random.uniform(-1.6, 1.6), random.uniform(-2.2, 0.4),
                                          22, (255, 220, 70)])
            # kanatlı kalp
            for hh in world.hearts:
                hy = hh[1] + int(3 * math.sin(t * 2.5))
                if hh[2]:
                    if hearts < 5 and prect.colliderect(pygame.Rect(hh[0] - 10, hy - 9, 20, 18)):
                        hearts += 1
                        hh[2] = False
                        hh[3] = 900
                        SND_HEART.play()
                        for _ in range(12):
                            particles.append([hh[0], hy, random.uniform(-1.8, 1.8), random.uniform(-2, 1),
                                              26, (255, 90, 110)])
                else:
                    hh[3] -= 1
                    if hh[3] <= 0:
                        hh[2] = True

            for p in particles:
                p[0] += p[2]
                p[1] += p[3]
                p[3] += 0.08
                p[4] -= 1
            particles = [p for p in particles if p[4] > 0]

        # ---------------- ÇİZİM ----------------
        canvas.blit(sky, (0, 0))
        for surf, sx, sy in world.sprites:
            if sx - cam < W and sx - cam + surf.get_width() > 0:
                canvas.blit(surf, (sx - cam, sy))
        for sx, sy, ph in world.sparks:
            if -10 < sx - cam < W + 10:
                draw_sparkle(canvas, sx - cam, sy, t, ph)
        draw_notes(canvas, t, cam)
        for c in world.coins:
            if c[3] and -12 < c[0] - cam < W + 12:
                draw_coin(canvas, c[0] - cam, c[1], t, c[2])
        for fx, fy, ph in world.flies:
            if -20 < fx - cam < W + 20:
                draw_butterfly(canvas, int(fx - cam + 8 * math.sin(t * 0.8 + ph)),
                               int(fy + 5 * math.sin(t * 1.7 + ph)), t)
        draw_arrows(canvas, 402 - cam, 124, t)
        for hh in world.hearts:
            if hh[2] and -30 < hh[0] - cam < W + 30:
                draw_winged_heart(canvas, hh[0] - cam, hh[1] + int(3 * math.sin(t * 2.5)), t)
        player.draw(canvas, cam)
        if state == "play" and bubble_timer > 0:
            canvas.blit(bubble, (int(player.x) + 6 - cam, int(player.y) - 30))
        for p in particles:
            canvas.fill(p[5], (int(p[0]) - cam, int(p[1]), 2, 2))

        # başlık (sahne başında, kaydıkça uzaklaşır)
        tx = W // 2 - cam
        if tx > -120:
            canvas.blit(title, title.get_rect(center=(tx, 38 + int(1.5 * math.sin(t * 2)))))

        # HUD: şimşekler, kalpler, skor
        for i in range(3):
            icon = BOLT_ON if player.energy >= i + 1 else BOLT_OFF
            canvas.blit(icon, icon.get_rect(center=(14 + i * 23, 18)))
        for i in range(5):
            icon = HEART_FULL if i >= 5 - hearts else HEART_EMPTY
            canvas.blit(icon, icon.get_rect(center=(HEART_X[i], 32)))
        draw_coin(canvas, 14, 44, 0, 0, 6)
        canvas.blit(text_surf("%02d" % score, 2, (255, 255, 255), (210, 225, 255), OUT), (24, 36))

        if state == "over" and not cfg.open:
            canvas.blit(dim, (0, 0))
            canvas.blit(over_title, over_title.get_rect(center=(W // 2, 95)))
            sc = text_surf("SKOR %d" % score, 2, (255, 230, 120), (255, 190, 60), OUT)
            canvas.blit(sc, sc.get_rect(center=(W // 2, 135)))
            if int(t * 2) % 2 == 0:
                en = text_surf("ENTER DEVAM", 2, (255, 255, 255), (200, 220, 255), OUT)
                canvas.blit(en, en.get_rect(center=(W // 2, 165)))

        if cfg.open:
            cfg.draw(canvas, mouse)
        draw_corner_buttons(canvas, mouse)

        pygame.display.get_surface().blit(canvas, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()