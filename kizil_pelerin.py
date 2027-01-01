#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PİKSEL ŞÖVALYE: KARA KALE
=========================
Pygame ile yazılmış, tamamen kodla çizilen piksel sanatlı aksiyon-macera oyunu.
Hiçbir dış dosya (resim/ses) gerekmez. Kurulum:   pip install pygame
Çalıştırma:                                      python piksel_sovalye.py

KONTROLLER
  WASD / Ok tuşları : Yürü
  J / BOŞLUK        : Kılıç
  K / E             : Ateş büyüsü (mana harcar)
  SHIFT             : Takla (kısa süre dokunulmaz)
  M                 : Büyük harita      P / ESC : Duraklat      F11 : Tam ekran

AMAÇ
  Her seferinde rastgele oluşan haritayı keşfet, canavarları yen, seviye atla,
  sandıkları aç ve haritanın kuzeydoğusundaki Kara Kale'de Kara Şövalye'yi yok et!
"""
import array
import json
import math
import os
import random
import sys

import pygame

# ----------------------------------------------------------------------------
# Ayarlar
# ----------------------------------------------------------------------------
VW, VH = 320, 180          # iç çözünürlük (piksel sanatı bu boyutta çizilir)
SCALE = 4                  # ekrana 4 kat büyütülür -> 1280x720
SW, SH = VW * SCALE, VH * SCALE
T = 16                     # kare (tile) boyutu
MW, MH = 100, 75           # harita boyutu (kare cinsinden)
FPS = 60
ATK_DUR = 0.20
DASH_DUR = 0.17
DASH_SPD = 210

C = dict(
    black=(26, 28, 44), purple=(93, 39, 93), red=(177, 62, 83), orange=(239, 125, 87),
    yellow=(255, 205, 117), lime=(167, 240, 112), green=(56, 183, 100), dgreen=(37, 113, 121),
    navy=(41, 54, 111), blue=(59, 93, 201), sky=(65, 166, 246), cyan=(115, 239, 247),
    white=(244, 244, 244), lgray=(148, 176, 194), gray=(86, 108, 134), dgray=(51, 60, 87),
    skin=(240, 190, 150), brown=(110, 70, 50), gold=(240, 180, 60),
)

GRASS, TREE, WATER, SAND, ROCK, PATH, FLOWER, WALL, FLOOR, PLANK = range(10)
SOLID = {TREE, WATER, ROCK, WALL}
BLOCK_PROJ = {TREE, ROCK, WALL}

MINI_COL = {
    GRASS: (60, 146, 76), TREE: (36, 108, 70), WATER: (52, 96, 200), SAND: (232, 200, 132),
    ROCK: (110, 120, 148), PATH: (176, 132, 88), FLOWER: (60, 146, 76), WALL: (120, 126, 160),
    FLOOR: (80, 70, 110), PLANK: (130, 88, 52),
}


def clamp(v, a, b):
    return max(a, min(b, v))


# ----------------------------------------------------------------------------
# Ayarlar (tuş atamaları, ses, tam ekran) -> piksel_ayarlar.json dosyasına kaydedilir
# ----------------------------------------------------------------------------
ACTIONS = [("up", "Yukarı"), ("down", "Aşağı"), ("left", "Sol"), ("right", "Sağ"),
           ("attack", "Kılıç"), ("magic", "Ateş büyüsü"), ("dash", "Takla")]
DEFAULT_KEYS = {
    "up": [pygame.K_w, pygame.K_UP], "down": [pygame.K_s, pygame.K_DOWN],
    "left": [pygame.K_a, pygame.K_LEFT], "right": [pygame.K_d, pygame.K_RIGHT],
    "attack": [pygame.K_j, pygame.K_SPACE], "magic": [pygame.K_k, pygame.K_e],
    "dash": [pygame.K_LSHIFT, pygame.K_RSHIFT],
}
RESERVED = {pygame.K_ESCAPE, pygame.K_F11, pygame.K_p, pygame.K_m, pygame.K_q, pygame.K_r,
            pygame.K_RETURN, pygame.K_KP_ENTER}
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "piksel_ayarlar.json")
KEYNAMES_TR = {
    "space": "BOŞLUK", "left shift": "SOL SHIFT", "right shift": "SAĞ SHIFT", "up": "YUKARI OK",
    "down": "AŞAĞI OK", "left": "SOL OK", "right": "SAĞ OK", "left ctrl": "SOL CTRL",
    "right ctrl": "SAĞ CTRL", "left alt": "SOL ALT", "right alt": "SAĞ ALT", "tab": "TAB",
    "backspace": "GERİ SİL", "return": "ENTER",
}


class Settings:
    def __init__(self):
        self.reset_keys()
        self.volume = 7
        self.fullscreen = True
        self.load()

    def reset_keys(self):
        self.keys = {a: list(v) for a, v in DEFAULT_KEYS.items()}

    def load(self):
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                d = json.load(f)
            for a, _ in ACTIONS:
                v = d.get("keys", {}).get(a)
                if isinstance(v, list) and len(v) == 2 and all(x is None or isinstance(x, int) for x in v):
                    self.keys[a] = v
            self.volume = clamp(int(d.get("volume", 7)), 0, 10)
            self.fullscreen = bool(d.get("fullscreen", True))
        except Exception:
            pass

    def save(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump({"keys": self.keys, "volume": self.volume, "fullscreen": self.fullscreen}, f)
        except Exception:
            pass

    def set_key(self, action, slot, key):
        if key is not None:   # aynı tuş başka yerdeyse oradan al
            for a in self.keys:
                for i in range(2):
                    if self.keys[a][i] == key:
                        self.keys[a][i] = None
        self.keys[action][slot] = key


SET = Settings()


def pressed(keys, action):
    for k in SET.keys[action]:
        if k is not None and keys[k]:
            return True
    return False


def key_name(k):
    if k is None:
        return "—"
    n = pygame.key.name(k) or "?"
    return KEYNAMES_TR.get(n, n.upper())


def quit_game():
    pygame.quit()
    sys.exit()


# ----------------------------------------------------------------------------
# Başlatma
# ----------------------------------------------------------------------------
try:
    pygame.mixer.init(22050, -16, 1, 512, allowedchanges=0)
except Exception:
    pass
pygame.init()
pygame.display.set_caption("Piksel Şövalye: Kara Kale")
try:
    screen = pygame.display.set_mode((SW, SH), pygame.SCALED | (pygame.FULLSCREEN if SET.fullscreen else 0))
except Exception:
    try:
        screen = pygame.display.set_mode((SW, SH), pygame.FULLSCREEN if SET.fullscreen else 0)
    except Exception:
        screen = pygame.display.set_mode((SW, SH))
pygame.mouse.set_visible(True)
canvas = pygame.Surface((VW, VH))
clock = pygame.time.Clock()
FONT_BIG = pygame.font.Font(None, 96)
FONT_MID = pygame.font.Font(None, 40)
FONT_SM = pygame.font.Font(None, 28)
FONT_XS = pygame.font.Font(None, 24)


# ----------------------------------------------------------------------------
# Ses (kodla üretilen 8-bit sesler)
# ----------------------------------------------------------------------------
def make_sound(freqs, dur, vol=0.25, slide=0.0, noise=False, shape="square"):
    if not pygame.mixer.get_init():
        return None
    rate = 22050
    buf = array.array("h")
    ph = 0.0
    for fr in freqs:
        n = int(rate * dur)
        for i in range(n):
            t = i / n
            f = max(20.0, fr + slide * t)
            ph += f / rate
            if noise:
                v = random.uniform(-1, 1)
            elif shape == "square":
                v = 1.0 if (ph % 1.0) < 0.5 else -1.0
            else:
                v = math.sin(ph * 2 * math.pi)
            env = (1 - t) ** 1.4
            buf.append(int(v * env * vol * 32767))
    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


SND = {}


def build_sounds():
    SND["sword"] = make_sound([300], 0.09, 0.18, -200, noise=True)
    SND["hit"] = make_sound([220], 0.10, 0.25, -140)
    SND["fire"] = make_sound([380], 0.16, 0.2, 500, shape="sine")
    SND["pick"] = make_sound([660], 0.10, 0.18, 400)
    SND["hurt"] = make_sound([170], 0.28, 0.28, -110)
    SND["lvl"] = make_sound([523, 659, 784, 1047], 0.09, 0.2)
    SND["die"] = make_sound([150], 0.22, 0.25, -60, noise=True)
    SND["dash"] = make_sound([200], 0.12, 0.14, 200, noise=True)
    SND["roar"] = make_sound([90], 0.55, 0.3, -40)
    SND["chest"] = make_sound([440, 554, 659], 0.08, 0.2)
    SND["win"] = make_sound([523, 659, 784, 1047, 784, 1047, 1319], 0.12, 0.22)
    SND["lose"] = make_sound([300, 240, 190, 140], 0.18, 0.25, -30)
    apply_volume()


def apply_volume():
    for snd in SND.values():
        if snd:
            snd.set_volume(SET.volume / 10.0)


def sfx(name):
    s = SND.get(name)
    if s:
        s.play()


# ----------------------------------------------------------------------------
# Piksel sprite üretimi
# ----------------------------------------------------------------------------
def add_outline(surf, color=C["black"]):
    w, h = surf.get_size()
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    sil = pygame.mask.from_surface(surf).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    for ox, oy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.blit(sil, (ox, oy))
    out.blit(surf, (1, 1))
    return out


_cache = {}


def sprite(key, maker, *args):
    if key not in _cache:
        _cache[key] = add_outline(maker(*args))
    return _cache[key]


def tinted(base, color):
    key = (id(base), color)
    if key not in _cache:
        _cache[key] = pygame.mask.from_surface(base).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    return _cache[key]


def R(s, col, rect):
    pygame.draw.rect(s, col, rect)


def make_player(d, f):
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    boot, tun, tun2 = (90, 60, 50), (52, 96, 200), (36, 66, 150)
    arm, dark = C["lgray"], C["gray"]
    lo = -1 if f == 1 else 0
    ro = -1 if f == 3 else 0
    if d == "right":
        R(s, boot, (6, 11, 2, 4 + lo))
        R(s, boot, (8, 11, 2, 4 + ro))
        R(s, tun, (5, 7, 6, 5))
        R(s, C["red"], (5, 7, 6, 1))
        R(s, C["brown"], (5, 10, 6, 1))
        R(s, C["gold"], (7, 8, 3, 3))      # kalkan
        R(s, C["yellow"], (8, 9, 1, 1))
        R(s, arm, (4, 1, 8, 6))
        R(s, C["skin"], (8, 4, 4, 3))
        R(s, C["black"], (10, 5, 1, 1))
        R(s, C["red"], (5, 0, 2, 2))
        R(s, C["white"], (5, 2, 2, 1))
    else:
        R(s, boot, (5, 11, 2, 4 + lo))
        R(s, boot, (9, 11, 2, 4 + ro))
        R(s, tun, (4, 7, 8, 5))
        R(s, tun2, (4, 11, 8, 1))
        R(s, C["red"], (4, 7, 8, 1))
        R(s, C["brown"], (4, 10, 8, 1))
        R(s, C["yellow"], (7, 10, 2, 1))
        R(s, arm, (3, 8, 1, 3))
        R(s, arm, (12, 8, 1, 3))
        R(s, arm, (4, 1, 8, 6))
        if d == "down":
            R(s, C["skin"], (5, 4, 6, 3))
            R(s, C["black"], (6, 5, 1, 1))
            R(s, C["black"], (9, 5, 1, 1))
            R(s, C["gold"], (2, 8, 3, 4))   # kalkan
            R(s, C["yellow"], (3, 9, 1, 1))
        else:
            R(s, dark, (4, 6, 8, 1))
        R(s, C["red"], (7, 0, 2, 2))
        R(s, C["white"], (5, 2, 2, 1))
    return s


def make_slime(col, hi, f):
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    rects = [(3, 9, 10, 5), (4, 8, 8, 1), (5, 7, 6, 1)] if f == 0 else [(2, 10, 12, 4), (3, 9, 10, 1), (5, 8, 6, 1)]
    for r in rects:
        R(s, col, r)
    R(s, hi, (5, 8 if f == 0 else 9, 2, 1))
    ey = 10 if f == 0 else 11
    R(s, C["black"], (5, ey, 2, 2))
    R(s, C["black"], (9, ey, 2, 2))
    return s


def make_bat(f):
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    body, wing = (110, 50, 120), (70, 36, 96)
    if f == 0:
        pygame.draw.polygon(s, wing, [(6, 7), (0, 1), (2, 8), (5, 9)])
        pygame.draw.polygon(s, wing, [(10, 7), (15, 1), (13, 8), (10, 9)])
    else:
        pygame.draw.polygon(s, wing, [(6, 8), (0, 11), (3, 14), (6, 11)])
        pygame.draw.polygon(s, wing, [(10, 8), (15, 11), (12, 14), (10, 11)])
    R(s, body, (6, 6, 4, 5))
    R(s, body, (6, 5, 1, 1))
    R(s, body, (9, 5, 1, 1))
    R(s, (255, 70, 70), (6, 7, 1, 1))
    R(s, (255, 70, 70), (9, 7, 1, 1))
    return s


def make_skeleton(f):
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    bone = (236, 236, 228)
    lo = -1 if f == 1 else 0
    R(s, bone, (5, 1, 6, 5))
    R(s, bone, (6, 6, 4, 1))
    R(s, C["black"], (6, 3, 2, 2))
    R(s, C["black"], (9, 3, 2, 2))
    R(s, bone, (7, 7, 2, 5))
    R(s, bone, (5, 8, 6, 1))
    R(s, bone, (5, 10, 6, 1))
    R(s, bone, (4, 8, 1, 3))
    R(s, bone, (11, 8, 1, 3))
    R(s, bone, (6, 12, 1, 3 + lo))
    R(s, bone, (9, 12, 1, 3))
    return s


def make_brute(f):
    s = pygame.Surface((16, 16), pygame.SRCALPHA)
    red, dred = C["red"], (120, 40, 70)
    lo = -1 if f == 1 else 0
    R(s, C["yellow"], (4, 0, 1, 3))
    R(s, C["yellow"], (11, 0, 1, 3))
    R(s, red, (5, 1, 6, 5))
    R(s, C["yellow"], (6, 3, 1, 1))
    R(s, C["yellow"], (9, 3, 1, 1))
    R(s, C["white"], (6, 6, 1, 1))
    R(s, C["white"], (9, 6, 1, 1))
    R(s, red, (3, 6, 10, 6))
    R(s, dred, (5, 8, 6, 3))
    R(s, red, (1, 7, 2, 5))
    R(s, red, (13, 7, 2, 5))
    R(s, dred, (4, 12, 3, 3 + lo))
    R(s, dred, (9, 12, 3, 3))
    return s


def make_boss(f):
    s = pygame.Surface((28, 28), pygame.SRCALPHA)
    armor, trim, cape = (41, 54, 111), (110, 130, 170), C["purple"]
    lo = 1 if f == 1 else 0
    pygame.draw.polygon(s, cape, [(5, 10), (23, 10), (27, 27), (1, 27)])
    R(s, armor, (8, 20, 5, 7 - lo))
    R(s, armor, (15, 20, 5, 7))
    R(s, armor, (7, 10, 14, 11))
    R(s, trim, (9, 12, 10, 2))
    R(s, trim, (7, 18, 14, 1))
    R(s, trim, (3, 9, 6, 5))
    R(s, trim, (19, 9, 6, 5))
    R(s, armor, (8, 1, 12, 10))
    R(s, C["black"], (10, 5, 8, 3))
    R(s, (255, 60, 60), (11, 5, 2, 2))
    R(s, (255, 60, 60), (15, 5, 2, 2))
    R(s, trim, (6, 0, 2, 6))
    R(s, trim, (20, 0, 2, 6))
    R(s, C["lgray"], (24, 3 + lo, 2, 17))
    R(s, C["white"], (24, 3 + lo, 1, 14))
    R(s, C["gold"], (22, 19 + lo, 6, 2))
    return s


def make_heart(full):
    pat = [".xx.xx.", "xxxxxxx", "xxxxxxx", ".xxxxx.", "..xxx..", "...x..."]
    s = pygame.Surface((7, 6), pygame.SRCALPHA)
    col = C["red"] if full else (70, 50, 80)
    for y, row in enumerate(pat):
        for x, ch in enumerate(row):
            if ch == "x":
                s.set_at((x, y), col)
    if full:
        s.set_at((1, 1), C["white"])
    return s


def make_coin(f):
    s = pygame.Surface((8, 8), pygame.SRCALPHA)
    w = [6, 4, 2, 4][f % 4]
    pygame.draw.ellipse(s, C["gold"], (4 - w // 2, 0, w, 8))
    if w > 2:
        R(s, C["yellow"], (4 - w // 2 + 1, 2, 1, 3))
    return s


def make_potion():
    s = pygame.Surface((8, 8), pygame.SRCALPHA)
    R(s, C["lgray"], (3, 0, 2, 2))
    R(s, C["sky"], (2, 2, 4, 1))
    R(s, C["blue"], (1, 3, 6, 4))
    R(s, C["cyan"], (2, 4, 1, 2))
    return s


def make_chest(opened):
    s = pygame.Surface((14, 12), pygame.SRCALPHA)
    R(s, C["brown"], (0, 4, 14, 8))
    R(s, (150, 100, 60), (1, 5, 12, 3))
    if opened:
        R(s, (90, 56, 40), (0, 0, 14, 4))
        R(s, C["yellow"], (3, 4, 8, 2))
    else:
        R(s, (150, 100, 60), (0, 1, 14, 4))
        R(s, C["gold"], (0, 5, 14, 1))
        R(s, C["gold"], (6, 4, 2, 4))
    return s


def make_shadow():
    s = pygame.Surface((14, 6), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (0, 0, 0, 80), (0, 0, 14, 6))
    return s


SHADOW = None


# ----------------------------------------------------------------------------
# Kare (tile) görselleri
# ----------------------------------------------------------------------------
TILES = {}


def make_tiles():
    Rn = random.Random(3)
    g1, g2, g3 = (74, 168, 84), (60, 146, 76), (110, 204, 98)
    grass = []
    for v in range(4):
        s = pygame.Surface((T, T))
        s.fill(g1)
        for _ in range(10):
            s.set_at((Rn.randrange(T), Rn.randrange(T)), g2)
        for _ in range(4):
            s.set_at((Rn.randrange(T), Rn.randrange(T)), g3)
        if v % 2 == 0:
            x, y = Rn.randrange(2, 13), Rn.randrange(3, 14)
            for ox, oy in ((0, 0), (0, -1), (1, -1), (-1, -1)):
                s.set_at((x + ox, y + oy), g3)
        grass.append(s)
    TILES["grass"] = grass

    fl = grass[1].copy()
    for (x, y), col in zip(((3, 4), (10, 9), (6, 12)), (C["white"], C["yellow"], (255, 150, 190))):
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            fl.set_at((x + ox, y + oy), col)
        fl.set_at((x, y), C["orange"])
    TILES["flower"] = fl

    tree = grass[0].copy()
    R(tree, C["brown"], (7, 10, 3, 5))
    pygame.draw.circle(tree, (30, 94, 66), (8, 7), 7)
    pygame.draw.circle(tree, (44, 128, 78), (7, 6), 5)
    pygame.draw.circle(tree, (84, 176, 94), (6, 5), 2)
    tree.set_at((10, 4), (130, 210, 110))
    tree.set_at((4, 8), (30, 94, 66))
    TILES["tree"] = tree

    water = []
    for f in range(2):
        s = pygame.Surface((T, T))
        s.fill((52, 96, 200))
        for (x, y) in ((2 + f * 5, 3), (10 - f * 4, 8), (4 + f * 3, 13)):
            R(s, (92, 146, 236), (x, y, 3, 1))
        R(s, (160, 215, 250), (7 + f * 4, 5 + f, 1, 1))
        water.append(s)
    TILES["water"] = water

    s = pygame.Surface((T, T))
    s.fill((232, 200, 132))
    for _ in range(9):
        s.set_at((Rn.randrange(T), Rn.randrange(T)), (206, 168, 104))
    for _ in range(4):
        s.set_at((Rn.randrange(T), Rn.randrange(T)), (248, 226, 170))
    TILES["sand"] = s

    s = pygame.Surface((T, T))
    s.fill((70, 76, 100))
    R(s, (118, 128, 152), (1, 1, 14, 11))
    R(s, (160, 172, 196), (2, 2, 7, 2))
    R(s, (96, 106, 130), (1, 9, 14, 3))
    R(s, (84, 92, 116), (1, 12, 14, 3))
    s.set_at((12, 4), (160, 172, 196))
    TILES["rock"] = s

    s = pygame.Surface((T, T))
    s.fill((176, 132, 88))
    for _ in range(8):
        s.set_at((Rn.randrange(T), Rn.randrange(T)), (150, 108, 70))
    for _ in range(4):
        s.set_at((Rn.randrange(T), Rn.randrange(T)), (204, 164, 116))
    TILES["path"] = s

    s = pygame.Surface((T, T))
    s.fill((130, 88, 52))
    for y in (0, 5, 10, 15):
        R(s, (92, 60, 38), (0, y, T, 1))
    for x, y in ((2, 2), (13, 2), (2, 7), (13, 7), (2, 12), (13, 12)):
        s.set_at((x, y), (60, 40, 30))
    TILES["plank"] = s

    s = pygame.Surface((T, T))
    s.fill((60, 64, 94))
    for i, y in enumerate((0, 4, 8, 12)):
        R(s, (30, 32, 56), (0, y, T, 1))
        off = 0 if i % 2 == 0 else 8
        R(s, (30, 32, 56), (off, y, 1, 4))
        R(s, (30, 32, 56), ((off + 8) % T, y, 1, 4))
    R(s, (104, 110, 146), (0, 1, T, 1))
    TILES["wall"] = s

    s = pygame.Surface((T, T))
    for yy in range(2):
        for xx in range(2):
            R(s, (44, 40, 68) if (xx + yy) % 2 == 0 else (56, 50, 84), (xx * 8, yy * 8, 8, 8))
    TILES["floor"] = s


# ----------------------------------------------------------------------------
# Harita üretimi
# ----------------------------------------------------------------------------
def value_noise(w, h, cell, rng):
    gw, gh = w // cell + 2, h // cell + 2
    grid = [[rng.random() for _ in range(gw)] for _ in range(gh)]
    out = [[0.0] * w for _ in range(h)]
    for y in range(h):
        gy = y / cell
        y0 = int(gy)
        fy = gy - y0
        fy = fy * fy * (3 - 2 * fy)
        for x in range(w):
            gx = x / cell
            x0 = int(gx)
            fx = gx - x0
            fx = fx * fx * (3 - 2 * fx)
            a = grid[y0][x0] * (1 - fx) + grid[y0][x0 + 1] * fx
            b = grid[y0 + 1][x0] * (1 - fx) + grid[y0 + 1][x0 + 1] * fx
            out[y][x] = a * (1 - fy) + b * fy
    return out


class World:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.rng = rng
        e1 = value_noise(MW, MH, 14, rng)
        e2 = value_noise(MW, MH, 6, rng)
        fo = value_noise(MW, MH, 8, rng)
        t = [[GRASS] * MW for _ in range(MH)]
        for y in range(MH):
            for x in range(MW):
                n = 0.68 * e1[y][x] + 0.32 * e2[y][x]
                edge = min(x, y, MW - 1 - x, MH - 1 - y)
                if edge < 3:
                    n -= (3 - edge) * 0.14
                if n < 0.41:
                    k = WATER
                elif n < 0.45:
                    k = SAND
                elif n > 0.64:
                    k = ROCK
                else:
                    k = GRASS
                    if fo[y][x] > 0.58 and rng.random() < 0.8:
                        k = TREE
                    elif rng.random() < 0.05:
                        k = FLOWER
                t[y][x] = k
        self.t = t
        self.var = [[rng.randrange(4) for _ in range(MW)] for _ in range(MH)]

        # Kara Kale (patron arenası)
        self.ax0, self.ax1, self.ay0, self.ay1 = MW - 22, MW - 6, 3, 14
        for y in range(self.ay0, self.ay1 + 1):
            for x in range(self.ax0, self.ax1 + 1):
                border = x in (self.ax0, self.ax1) or y in (self.ay0, self.ay1)
                t[y][x] = WALL if border else FLOOR
        cx = (self.ax0 + self.ax1) // 2
        for x in range(cx - 2, cx + 2):
            t[self.ay1][x] = FLOOR
        for px, py in ((self.ax0 + 3, self.ay0 + 3), (self.ax1 - 3, self.ay0 + 3),
                       (self.ax0 + 3, self.ay1 - 3), (self.ax1 - 3, self.ay1 - 3)):
            t[py][px] = WALL
        self.boss_pos = (cx * T + T // 2, (self.ay0 + 5) * T)

        # Başlangıç alanı
        self.start = (9, MH - 12)
        sx, sy = self.start
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                t[sy + dy][sx + dx] = GRASS if rng.random() > 0.08 else FLOWER

        # Başlangıçtan kaleye yol (engelleri temizler, sulara köprü kurar)
        self.carve(self.start, (cx, self.ay1 + 2))
        for y in range(self.ay1, self.ay1 + 3):
            for x in range(cx - 2, cx + 2):
                if t[y][x] in SOLID:
                    t[y][x] = PATH

        # Ulaşılabilir alan (flood fill)
        self.reach = [bytearray(MW) for _ in range(MH)]
        stack = [self.start]
        self.reach[sy][sx] = 1
        while stack:
            x, y = stack.pop()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < MW and 0 <= ny < MH and not self.reach[ny][nx] and t[ny][nx] not in SOLID:
                    self.reach[ny][nx] = 1
                    stack.append((nx, ny))
        bx, by = self.boss_pos
        self.ok = bool(self.reach[by // T][bx // T])

        # Kamp ve sandık yerleri
        cands = []
        for y in range(3, MH - 3):
            for x in range(3, MW - 3):
                if not self.reach[y][x] or t[y][x] not in (GRASS, FLOWER, SAND, PATH):
                    continue
                if self.ax0 - 2 <= x <= self.ax1 + 2 and self.ay0 - 2 <= y <= self.ay1 + 2:
                    continue
                if all(t[y + oy][x + ox] not in SOLID for oy in (-1, 0, 1) for ox in (-1, 0, 1)):
                    cands.append((x, y))
        rng.shuffle(cands)
        gx, gy = cx, self.ay1 + 2
        total = math.hypot(gx - sx, gy - sy)
        self.camps = []
        for (x, y) in cands:
            if math.hypot(x - sx, y - sy) < 15:
                continue
            if all(math.hypot(x - o[0], y - o[1]) > 10 for o in self.camps):
                self.camps.append((x, y))
                if len(self.camps) >= 30:
                    break
        self.camp_prog = [clamp(math.hypot(x - sx, y - sy) / total, 0, 1) for x, y in self.camps]
        self.chest_spots = []
        for (x, y) in cands:
            if math.hypot(x - sx, y - sy) < 10:
                continue
            if all(math.hypot(x - o[0], y - o[1]) > 12 for o in self.chest_spots):
                self.chest_spots.append((x, y))
                if len(self.chest_spots) >= 10:
                    break

    def carve(self, a, b):
        x, y = a
        gx, gy = b
        rng = self.rng
        t = self.t
        guard = 0
        while (x, y) != (gx, gy) and guard < 6000:
            guard += 1
            dx = (gx > x) - (gx < x)
            dy = (gy > y) - (gy < y)
            if dx and (not dy or rng.random() < 0.5):
                x += dx
            elif dy:
                y += dy
            else:
                x += dx
            if rng.random() < 0.12:
                if rng.random() < 0.5:
                    x += rng.choice((-1, 1))
                else:
                    y += rng.choice((-1, 1))
                x = clamp(x, 3, MW - 4)
                y = clamp(y, 3, MH - 4)
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    X, Y = x + ox, y + oy
                    if not (1 <= X < MW - 1 and 1 <= Y < MH - 1):
                        continue
                    if self.ax0 <= X <= self.ax1 and self.ay0 <= Y <= self.ay1:
                        continue
                    k = t[Y][X]
                    if k == WATER:
                        t[Y][X] = PLANK
                    elif k in (TREE, ROCK):
                        t[Y][X] = PATH
                    elif ox == 0 and oy == 0 and k in (GRASS, FLOWER):
                        t[Y][X] = PATH

    def collides(self, r):
        x0, x1 = r.left // T, (r.right - 1) // T
        y0, y1 = r.top // T, (r.bottom - 1) // T
        for ty in range(y0, y1 + 1):
            for tx in range(x0, x1 + 1):
                if tx < 0 or ty < 0 or tx >= MW or ty >= MH or self.t[ty][tx] in SOLID:
                    return True
        return False

    def move(self, e, dx, dy, fly=False):
        hit = False
        n = int(max(abs(dx), abs(dy))) + 1
        sx, sy = dx / n, dy / n
        for _ in range(n):
            e.x += sx
            if not fly and self.collides(e.rect()):
                e.x -= sx
                hit = True
            e.y += sy
            if not fly and self.collides(e.rect()):
                e.y -= sy
                hit = True
        if fly:
            e.x = clamp(e.x, T * 2, (MW - 2) * T - e.w)
            e.y = clamp(e.y, T * 2, (MH - 2) * T - e.h)
        return hit

    def draw(self, surf, cx, cy, tm):
        x0, y0 = max(0, cx // T), max(0, cy // T)
        x1, y1 = min(MW - 1, (cx + VW) // T), min(MH - 1, (cy + VH) // T)
        wf = int(tm * 2) % 2
        for ty in range(y0, y1 + 1):
            row = self.t[ty]
            for tx in range(x0, x1 + 1):
                k = row[tx]
                if k == GRASS:
                    img = TILES["grass"][self.var[ty][tx]]
                elif k == WATER:
                    img = TILES["water"][(wf + (tx + ty) % 2) % 2]
                elif k == TREE:
                    img = TILES["tree"]
                elif k == SAND:
                    img = TILES["sand"]
                elif k == ROCK:
                    img = TILES["rock"]
                elif k == PATH:
                    img = TILES["path"]
                elif k == FLOWER:
                    img = TILES["flower"]
                elif k == WALL:
                    img = TILES["wall"]
                elif k == FLOOR:
                    img = TILES["floor"]
                else:
                    img = TILES["plank"]
                surf.blit(img, (tx * T - cx, ty * T - cy))


# ----------------------------------------------------------------------------
# Varlıklar
# ----------------------------------------------------------------------------
class Proj:
    def __init__(self, x, y, vx, vy, dmg, friendly, kind, life=2.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.dmg, self.friendly, self.kind, self.life = dmg, friendly, kind, life
        self.alive = True
        self.t = 0.0

    def color(self):
        return {"fire": C["orange"], "bone": C["white"], "orb": (200, 60, 200)}.get(self.kind, C["white"])

    def update(self, g, dt):
        self.t += dt
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.life <= 0:
            self.alive = False
            return
        tx, ty = int(self.x) // T, int(self.y) // T
        if not (0 <= tx < MW and 0 <= ty < MH) or g.world.t[ty][tx] in BLOCK_PROJ:
            self.alive = False
            g.burst(self.x, self.y, self.color(), 5, 50, 0.25)
            return
        r = pygame.Rect(int(self.x) - 2, int(self.y) - 2, 4, 4)
        if self.kind == "fire" and random.random() < 0.8:
            g.particles.append([self.x, self.y, random.uniform(-10, 10), random.uniform(-10, 10), 0.25, 0.25,
                                random.choice((C["orange"], C["yellow"], C["red"])), 1, 0])
        if self.friendly:
            for e in g.enemies:
                if not e.dead and e.rect().colliderect(r):
                    e.hit(g, self.dmg, self.x - self.vx * 0.05, self.y - self.vy * 0.05, 90)
                    g.burst(self.x, self.y, C["orange"], 8, 70, 0.3)
                    self.alive = False
                    return
        else:
            if g.player.rect().colliderect(r):
                g.player.hurt(g, self.dmg, self.x, self.y)
                self.alive = False

    def draw(self, surf, cx, cy):
        x, y = int(self.x - cx), int(self.y - cy)
        if self.kind == "fire":
            pygame.draw.circle(surf, C["orange"], (x, y), 3)
            pygame.draw.circle(surf, C["yellow"], (x, y), 2)
            surf.set_at((x, y), C["white"])
        elif self.kind == "bone":
            a = self.t * 14
            dx, dy = math.cos(a) * 3, math.sin(a) * 3
            pygame.draw.line(surf, C["white"], (x - dx, y - dy), (x + dx, y + dy), 2)
        else:
            pygame.draw.circle(surf, C["purple"], (x, y), 4)
            pygame.draw.circle(surf, (230, 90, 230), (x, y), 3)
            pygame.draw.circle(surf, C["white"], (x, y), 1)


ENEMY = {
    "slime": dict(hp=2, spd=24, w=10, h=7, dmg=1, xp=1, aggro=80),
    "slime2": dict(hp=3, spd=30, w=10, h=7, dmg=1, xp=2, aggro=90),
    "bat": dict(hp=1, spd=56, w=8, h=6, dmg=1, xp=1, aggro=100, fly=True),
    "skeleton": dict(hp=4, spd=34, w=8, h=6, dmg=1, xp=3, aggro=110),
    "brute": dict(hp=9, spd=26, w=12, h=8, dmg=2, xp=6, aggro=100),
    "boss": dict(hp=40, spd=38, w=16, h=10, dmg=2, xp=40, aggro=150),
}


class Enemy:
    def __init__(self, kind, x, y):
        c = ENEMY[kind]
        self.kind, self.c = kind, c
        self.x, self.y, self.w, self.h = x, y, c["w"], c["h"]
        self.hp = self.maxhp = c["hp"]
        self.t = random.random() * 5
        self.hurt_t = 0.0
        self.stun = 0.0
        self.kx = self.ky = 0.0
        self.aggro = False
        self.dirx = self.diry = 0.0
        self.wt = 0.0
        self.shoot_t = random.uniform(1, 2.5)
        self.strafe = random.choice((-1, 1))
        self.state = "idle"
        self.st = 0.0
        self.cool = 1.5
        self.ldx = self.ldy = 0.0
        self.frame = 0
        self.dead = False
        self.fly = c.get("fly", False)
        self.phase2 = False

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def wander(self, dt):
        self.wt -= dt
        if self.wt <= 0:
            self.wt = random.uniform(1, 2.5)
            a = random.uniform(0, 6.283)
            self.dirx, self.diry = math.cos(a), math.sin(a)

    def update(self, g, dt):
        p = g.player
        dx, dy = p.cx - self.cx, p.cy - self.cy
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        self.t += dt
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.stun = max(0.0, self.stun - dt)
        c, k, spd = self.c, self.kind, self.c["spd"]
        if d < c["aggro"]:
            self.aggro = True
        elif d > c["aggro"] * 2.2 and k != "boss":
            self.aggro = False
        vx = vy = 0.0
        hit_wall = False
        if self.stun <= 0:
            if k.startswith("slime"):
                cyc = self.t % 1.3
                self.frame = 1 if (cyc < 0.25 or cyc > 1.1) else 0
                if self.aggro:
                    if cyc < 0.55:
                        vx, vy = ux * spd * 2.2, uy * spd * 2.2
                else:
                    self.wander(dt)
                    if cyc < 0.5:
                        vx, vy = self.dirx * spd, self.diry * spd
            elif k == "bat":
                self.frame = int(self.t * 10) % 2
                if self.aggro:
                    w = math.sin(self.t * 5)
                    vx = (ux - uy * w * 0.9) * spd
                    vy = (uy + ux * w * 0.9) * spd
                else:
                    self.wander(dt)
                    vx, vy = self.dirx * spd * 0.4, self.diry * spd * 0.4
            elif k == "skeleton":
                if self.aggro:
                    if d > 72:
                        mv = (ux, uy)
                    elif d < 44:
                        mv = (-ux, -uy)
                    else:
                        mv = (-uy * self.strafe, ux * self.strafe)
                    vx, vy = mv[0] * spd, mv[1] * spd
                    self.frame = int(self.t * 5) % 2
                    self.shoot_t -= dt
                    if self.shoot_t <= 0 and d < 125:
                        g.projs.append(Proj(self.cx, self.cy, ux * 88, uy * 88, 1, False, "bone", 2.5))
                        self.shoot_t = 2.3
                else:
                    self.wander(dt)
                    vx, vy = self.dirx * spd * 0.3, self.diry * spd * 0.3
            elif k == "brute":
                self.frame = int(self.t * 4) % 2
                if self.aggro:
                    if self.state == "lunge":
                        self.st -= dt
                        vx, vy = self.ldx * spd * 4.5, self.ldy * spd * 4.5
                        if self.st <= 0:
                            self.state, self.cool = "idle", 2.2
                    elif self.state == "wind":
                        self.st -= dt
                        if self.st <= 0:
                            self.state, self.st = "lunge", 0.35
                            self.ldx, self.ldy = ux, uy
                    else:
                        vx, vy = ux * spd, uy * spd
                        self.cool -= dt
                        if self.cool <= 0 and d < 64:
                            self.state, self.st = "wind", 0.55
                else:
                    self.wander(dt)
                    vx, vy = self.dirx * spd * 0.3, self.diry * spd * 0.3
            elif k == "boss":
                self.frame = int(self.t * 3) % 2
                if self.hp <= self.maxhp // 2 and not self.phase2:
                    self.phase2 = True
                    sfx("roar")
                    g.shake = 8
                    g.float_text(self.cx, self.y - 16, "ÖFKE!", C["red"])
                    for i in range(2):
                        ex = self.cx + (-28 if i == 0 else 28)
                        g.enemies.append(Enemy("slime2", ex, self.cy + 14))
                    g.burst(self.cx, self.cy, C["purple"], 24, 110, 0.6)
                if self.state == "idle":
                    if d < c["aggro"]:
                        self.state, self.st = "chase", 1.8
                        sfx("roar")
                elif self.state == "chase":
                    vx, vy = ux * spd * (1.25 if self.phase2 else 1), uy * spd * (1.25 if self.phase2 else 1)
                    self.st -= dt
                    if self.st <= 0:
                        self.state, self.st = "wind", 0.75
                elif self.state == "wind":
                    self.st -= dt
                    if self.st <= 0:
                        self.state, self.st = "charge", 0.6
                        self.ldx, self.ldy = ux, uy
                elif self.state == "charge":
                    self.st -= dt
                    vx, vy = self.ldx * 200, self.ldy * 200
                    if self.st <= 0:
                        self.state, self.st = "rest", 0.9
                        if self.phase2:
                            n = 10
                            for i in range(n):
                                a = i / n * 6.283 + self.t
                                g.projs.append(Proj(self.cx, self.cy, math.cos(a) * 85, math.sin(a) * 85,
                                                    1, False, "orb", 3.0))
                elif self.state == "rest":
                    self.st -= dt
                    if self.st <= 0:
                        self.state, self.st = "chase", 1.8
        self.kx *= max(0.0, 1 - 9 * dt)
        self.ky *= max(0.0, 1 - 9 * dt)
        hit_wall = g.world.move(self, (vx + self.kx) * dt, (vy + self.ky) * dt, fly=self.fly)
        if k == "boss" and self.state == "charge" and hit_wall:
            self.state, self.st = "rest", 1.2
            g.shake = 6
        if not self.dead and self.stun <= 0 and self.rect().colliderect(p.rect()):
            p.hurt(g, c["dmg"], self.cx, self.cy)

    def hit(self, g, dmg, fx, fy, kb=90):
        self.hp -= dmg
        self.hurt_t = 0.14
        if self.kind != "boss":
            self.stun = 0.2
        ang = math.atan2(self.cy - fy, self.cx - fx)
        m = 0.15 if self.kind == "boss" else (0.5 if self.kind == "brute" else 1.0)
        self.kx, self.ky = math.cos(ang) * kb * m, math.sin(ang) * kb * m
        self.aggro = True
        g.burst(self.cx, self.cy, C["white"], 6, 70, 0.3)
        g.float_text(self.cx, self.y - 4, str(dmg), C["white"])
        sfx("hit")
        if self.hp <= 0:
            self.die(g)

    def die(self, g):
        self.dead = True
        col = {"slime": C["lime"], "slime2": C["sky"], "bat": C["purple"], "skeleton": C["white"],
               "brute": C["red"], "boss": C["purple"]}[self.kind]
        g.burst(self.cx, self.cy, col, 16 if self.kind != "boss" else 60, 90, 0.6)
        sfx("die")
        g.player.kills += 1
        g.player.add_xp(g, self.c["xp"])
        r = random.random()
        if self.kind == "boss":
            g.win()
            return
        if r < 0.45:
            g.items.append(Item("coin", self.cx, self.cy))
        if random.random() < 0.18:
            g.items.append(Item("heart", self.cx + 4, self.cy))
        if random.random() < 0.12:
            g.items.append(Item("mana", self.cx - 4, self.cy))

    def sprite(self):
        k, f = self.kind, self.frame
        if k == "slime":
            base = sprite(("slime", f), make_slime, (115, 200, 80), (190, 240, 150), f)
        elif k == "slime2":
            base = sprite(("slime2", f), make_slime, (70, 150, 230), (160, 210, 255), f)
        elif k == "bat":
            base = sprite(("bat", f), make_bat, f)
        elif k == "skeleton":
            base = sprite(("skel", f), make_skeleton, f)
        elif k == "brute":
            base = sprite(("brute", f), make_brute, f)
        else:
            base = sprite(("boss", f), make_boss, f)
        if self.hurt_t > 0:
            return tinted(base, (255, 255, 255))
        if self.state in ("wind",) and int(self.t * 16) % 2 == 0:
            return tinted(base, (255, 80, 80))
        return base


class Item:
    def __init__(self, kind, x, y):
        self.kind, self.x, self.y = kind, x, y
        self.t = random.random() * 6
        self.life = 14.0
        self.vy = -40.0
        self.oy = 0.0

    def update(self, dt):
        self.t += dt
        self.life -= dt
        if self.vy != 0 or self.oy < 0:
            self.oy += self.vy * dt
            self.vy += 160 * dt
            if self.oy >= 0:
                self.oy, self.vy = 0, 0

    def draw(self, surf, cx, cy):
        if self.life < 3 and int(self.life * 8) % 2 == 0:
            return
        bob = math.sin(self.t * 4) * 1.5
        if self.kind == "coin":
            img = sprite(("coin", int(self.t * 8) % 4), make_coin, int(self.t * 8) % 4)
        elif self.kind == "heart":
            img = HEART_FULL
        else:
            img = sprite("potion", make_potion)
        surf.blit(SHADOW_S, (int(self.x - cx - 4), int(self.y - cy + 3)))
        surf.blit(img, (int(self.x - cx - img.get_width() / 2), int(self.y - cy - 5 + self.oy + bob)))


class Chest:
    def __init__(self, tx, ty):
        self.x, self.y = tx * T + 1, ty * T + 4
        self.opened = False

    def rect(self):
        return pygame.Rect(self.x, self.y, 14, 10)


class Player:
    def __init__(self, x, y):
        self.x, self.y, self.w, self.h = x, y, 8, 6
        self.facing = (0.0, 1.0)
        self.dir = "down"
        self.hp = self.maxhp = 5
        self.mana, self.maxmana = 3.0, 5
        self.level, self.xp = 1, 0
        self.inv = self.atk_t = self.atk_cd = self.fire_cd = self.dash_t = self.dash_cd = 0.0
        self.atk_dir = (0.0, 1.0)
        self.hit_set = set()
        self.kx = self.ky = 0.0
        self.anim = 0.0
        self.moving = False
        self.coins = self.kills = 0

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def dmg(self):
        return 1 + (self.level - 1) // 2

    def need(self):
        return 4 + self.level * 3

    def add_xp(self, g, n):
        self.xp += n
        while self.xp >= self.need():
            self.xp -= self.need()
            self.level += 1
            self.maxhp = min(10, self.maxhp + 1)
            self.maxmana = min(8, self.maxmana + (1 if self.level % 2 == 0 else 0))
            self.hp = self.maxhp
            self.mana = self.maxmana
            g.float_text(self.cx, self.y - 14, "SEVİYE %d!" % self.level, C["yellow"])
            g.burst(self.cx, self.cy, C["yellow"], 24, 90, 0.7)
            sfx("lvl")

    def hurt(self, g, dmg, fx, fy):
        if self.inv > 0 or g.state != "play":
            return
        self.hp -= dmg
        self.inv = 1.1
        ang = math.atan2(self.cy - fy, self.cx - fx)
        self.kx, self.ky = math.cos(ang) * 140, math.sin(ang) * 140
        g.shake = 5
        g.burst(self.cx, self.cy, C["red"], 10, 80, 0.4)
        g.float_text(self.cx, self.y - 6, "-%d" % dmg, C["red"])
        sfx("hurt")
        if self.hp <= 0:
            g.lose()

    def update(self, g, dt, keys):
        self.inv = max(0.0, self.inv - dt)
        self.atk_t = max(0.0, self.atk_t - dt)
        self.atk_cd = max(0.0, self.atk_cd - dt)
        self.fire_cd = max(0.0, self.fire_cd - dt)
        self.dash_t = max(0.0, self.dash_t - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        L, Rt = pressed(keys, "left"), pressed(keys, "right")
        U, D = pressed(keys, "up"), pressed(keys, "down")
        mx, my = int(bool(Rt)) - int(bool(L)), int(bool(D)) - int(bool(U))
        self.moving = bool(mx or my)
        ux = uy = 0.0
        if self.moving:
            n = math.hypot(mx, my)
            ux, uy = mx / n, my / n
            if self.dash_t <= 0 and self.atk_t <= 0:
                self.facing = (ux, uy)
                if mx == 0:
                    self.dir = "down" if my > 0 else "up"
                else:
                    self.dir = "right" if mx > 0 else "left"
        if pressed(keys, "attack") and self.atk_cd <= 0 and self.dash_t <= 0:
            self.atk_t, self.atk_cd = ATK_DUR, 0.34
            self.atk_dir = self.facing
            self.hit_set = set()
            sfx("sword")
        if pressed(keys, "magic") and self.fire_cd <= 0 and self.mana >= 1:
            self.mana -= 1
            self.fire_cd = 0.35
            fx, fy = self.facing
            g.projs.append(Proj(self.cx + fx * 8, self.cy + fy * 8 - 2, fx * 150, fy * 150,
                                2 + self.level // 2, True, "fire", 1.4))
            sfx("fire")
        if pressed(keys, "dash") and self.dash_cd <= 0 and self.dash_t <= 0:
            self.dash_t, self.dash_cd = DASH_DUR, 0.75
            self.inv = max(self.inv, DASH_DUR + 0.08)
            sfx("dash")
        if self.dash_t > 0:
            vx, vy = self.facing[0] * DASH_SPD, self.facing[1] * DASH_SPD
            if random.random() < 0.7:
                g.particles.append([self.cx, self.y + 5, random.uniform(-15, 15), random.uniform(-15, 5), 0.3, 0.3,
                                    C["lgray"], 2, 0])
        else:
            sp = 74 * (0.55 if self.atk_t > 0 else 1.0)
            vx, vy = ux * sp, uy * sp
        self.kx *= max(0.0, 1 - 10 * dt)
        self.ky *= max(0.0, 1 - 10 * dt)
        g.world.move(self, (vx + self.kx) * dt, (vy + self.ky) * dt)
        if self.moving or self.dash_t > 0:
            self.anim += dt * 9
        else:
            self.anim = 0
        self.mana = min(self.maxmana, self.mana + 0.22 * dt)
        # kılıç darbesi
        if self.atk_t > 0:
            ax, ay = self.atk_dir
            hb = pygame.Rect(0, 0, 22, 22)
            hb.center = (int(self.cx + ax * 13), int(self.cy + ay * 13 - 2))
            for e in g.enemies:
                if not e.dead and id(e) not in self.hit_set and e.rect().colliderect(hb):
                    self.hit_set.add(id(e))
                    e.hit(g, self.dmg(), self.cx, self.cy, 120)
            for pr in g.projs:
                if not pr.friendly and pr.kind == "bone" and hb.collidepoint(pr.x, pr.y):
                    pr.alive = False
                    g.burst(pr.x, pr.y, C["white"], 4, 40, 0.2)

    def sprite(self):
        d = "right" if self.dir == "left" else self.dir
        f = int(self.anim) % 4
        base = sprite(("pl", d, f), make_player, d, f)
        if self.dir == "left":
            key = ("pl", "left", f)
            if key not in _cache:
                _cache[key] = pygame.transform.flip(base, True, False)
            return _cache[key]
        return base


# ----------------------------------------------------------------------------
# Oyun
# ----------------------------------------------------------------------------
HEART_FULL = HEART_EMPTY = SHADOW_S = None


def text(surf, s, font, color, pos, anchor="topleft", shadow=True):
    img = font.render(s, False, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = font.render(s, False, C["black"])
        surf.blit(sh, r.move(2, 2))
    surf.blit(img, r)


class Game:
    def __init__(self):
        self.state = "title"
        self.time = 0.0
        self.tt = 0.0
        self.shake = 0.0
        self.big_map = False
        self.cam = [0.0, 0.0]
        self.ui = []
        self.back_state = "title"
        self.sel = [0, 0]
        self.rebind = None
        self.msg_until = 0.0
        self.new_game()
        self.state = "title"

    def new_game(self):
        seed = random.randrange(1 << 30)
        while True:
            self.world = World(seed)
            if self.world.ok:
                break
            seed += 1
        w = self.world
        sx, sy = w.start
        self.player = Player(sx * T + 4, sy * T + 5)
        self.enemies, self.projs, self.items, self.chests = [], [], [], []
        self.particles, self.texts = [], []
        self.time = 0.0
        self.shake = 0.0
        self.end_t = 0.0
        self.big_map = False
        self.populate()
        self.boss = Enemy("boss", w.boss_pos[0] - 8, w.boss_pos[1])
        self.enemies.append(self.boss)
        self.explored = [bytearray(MW) for _ in range(MH)]
        self.mini = pygame.Surface((MW, MH))
        self.mini.fill((8, 8, 16))
        self.last_tile = (-1, -1)
        self.cam = [self.player.cx - VW / 2, self.player.cy - VH / 2]
        self.state = "play"

    def populate(self):
        w = self.world
        rng = random.Random()
        for (tx, ty), p in zip(w.camps, w.camp_prog):
            if p < 0.3:
                pool = ["slime", "slime", "slime", "bat"]
            elif p < 0.62:
                pool = ["slime2", "bat", "skeleton", "skeleton", "slime"]
            else:
                pool = ["skeleton", "brute", "bat", "brute", "skeleton"]
            n = rng.randint(2, 4) + (1 if p > 0.6 else 0)
            for _ in range(n):
                kind = rng.choice(pool)
                c = ENEMY[kind]
                for _try in range(12):
                    x = tx * T + rng.randint(-22, 22)
                    y = ty * T + rng.randint(-22, 22)
                    r = pygame.Rect(x, y, c["w"], c["h"])
                    if c.get("fly") or not w.collides(r):
                        self.enemies.append(Enemy(kind, x, y))
                        break
        for tx, ty in w.chest_spots:
            self.chests.append(Chest(tx, ty))

    # --- yardımcılar
    def burst(self, x, y, col, n, speed, life, grav=0):
        for _ in range(n):
            a = random.uniform(0, 6.283)
            s = random.uniform(0.2, 1) * speed
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s, life * random.uniform(0.5, 1),
                                   life, col, random.choice((1, 1, 2)), grav])

    def float_text(self, x, y, s, col):
        self.texts.append([x, y, s, 1.0, col])

    def win(self):
        self.state = "win"
        self.end_t = 0.0
        sfx("win")
        self.burst(self.boss.cx, self.boss.cy, C["yellow"], 60, 120, 1.0)

    def lose(self):
        self.state = "dead"
        self.end_t = 0.0
        sfx("lose")

    # --- güncelleme
    def update(self, dt, keys):
        self.tt += dt
        if self.state == "play":
            self.update_play(dt, keys)
        elif self.state in ("win", "dead"):
            self.end_t += dt
            self.update_fx(dt)
        elif self.state == "title":
            pass

    def update_fx(self, dt):
        for p in self.particles:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[4] -= dt
        self.particles = [p for p in self.particles if p[4] > 0]
        for t in self.texts:
            t[1] -= 14 * dt
            t[3] -= dt
        self.texts = [t for t in self.texts if t[3] > 0]
        self.shake = max(0.0, self.shake - 30 * dt)

    def update_play(self, dt, keys):
        self.time += dt
        p = self.player
        p.update(self, dt, keys)
        for e in list(self.enemies):
            e.update(self, dt)
        self.enemies = [e for e in self.enemies if not e.dead]
        for pr in self.projs:
            pr.update(self, dt)
        self.projs = [x for x in self.projs if x.alive]
        for it in self.items:
            it.update(dt)
        keep = []
        pr_rect = p.rect().inflate(8, 8)
        for it in self.items:
            if it.life <= 0:
                continue
            if pr_rect.collidepoint(it.x, it.y):
                if it.kind == "coin":
                    p.coins += 1
                    self.float_text(p.cx, p.y - 8, "+1", C["yellow"])
                elif it.kind == "heart":
                    if p.hp < p.maxhp:
                        p.hp += 1
                    self.float_text(p.cx, p.y - 8, "+♥", C["red"])
                else:
                    p.mana = min(p.maxmana, p.mana + 2)
                    self.float_text(p.cx, p.y - 8, "+MANA", C["sky"])
                sfx("pick")
                continue
            keep.append(it)
        self.items = keep
        for ch in self.chests:
            if not ch.opened and ch.rect().colliderect(p.rect()):
                ch.opened = True
                sfx("chest")
                self.burst(ch.x + 7, ch.y + 4, C["yellow"], 16, 80, 0.6)
                for _ in range(random.randint(2, 4)):
                    self.items.append(Item("coin", ch.x + 7 + random.randint(-8, 8), ch.y + 6))
                self.items.append(Item(random.choice(("heart", "mana", "heart")), ch.x + 7, ch.y + 8))
                p.add_xp(self, 3)
        self.update_fx(dt)
        # keşif (sis)
        tp = (int(p.cx) // T, int(p.cy) // T)
        if tp != self.last_tile:
            self.last_tile = tp
            for dy in range(-7, 8):
                for dx in range(-9, 10):
                    X, Y = tp[0] + dx, tp[1] + dy
                    if dx * dx / 1.6 + dy * dy <= 49 and 0 <= X < MW and 0 <= Y < MH and not self.explored[Y][X]:
                        self.explored[Y][X] = 1
                        self.mini.set_at((X, Y), MINI_COL[self.world.t[Y][X]])
        # kamera
        tx = clamp(p.cx - VW / 2, 0, MW * T - VW)
        ty = clamp(p.cy - VH / 2, 0, MH * T - VH)
        k = min(1.0, 8 * dt)
        self.cam[0] += (tx - self.cam[0]) * k
        self.cam[1] += (ty - self.cam[1]) * k
        self.shake = max(0.0, self.shake - 30 * dt)

    # --- çizim
    def draw_scene(self, cam_x, cam_y):
        w = self.world
        w.draw(canvas, cam_x, cam_y, self.tt)
        # varlıkları y'ye göre sırala
        drawlist = []
        p = self.player
        drawlist.append((p.y + p.h, 0, p))
        for e in self.enemies:
            drawlist.append((e.y + e.h, 1, e))
        for ch in self.chests:
            drawlist.append((ch.y + 6, 2, ch))
        for it in self.items:
            drawlist.append((it.y, 3, it))
        drawlist.sort(key=lambda a: a[0])
        for _, kind, o in drawlist:
            if kind == 0:
                if p.inv > 0 and int(p.inv * 22) % 2 == 0 and self.state == "play":
                    continue
                self.blit_ent(p.sprite(), p, cam_x, cam_y)
            elif kind == 1:
                if -32 < o.x - cam_x < VW + 32 and -32 < o.y - cam_y < VH + 32:
                    if o.fly:
                        canvas.blit(SHADOW_S, (int(o.cx - cam_x - 7), int(o.cy - cam_y + 6)))
                        spr = o.sprite()
                        canvas.blit(spr, (int(o.cx - cam_x - spr.get_width() / 2),
                                          int(o.cy - cam_y - spr.get_height() / 2 - 4 + math.sin(o.t * 6) * 2)))
                    else:
                        self.blit_ent(o.sprite(), o, cam_x, cam_y)
            elif kind == 2:
                img = sprite(("chest", o.opened), make_chest, o.opened)
                canvas.blit(img, (o.x - cam_x - 1, o.y - cam_y - 2))
            else:
                o.draw(canvas, cam_x, cam_y)
        for pr in self.projs:
            pr.draw(canvas, cam_x, cam_y)
        for q in self.particles:
            a = q[4] / q[5]
            sz = q[7] if a > 0.4 else 1
            pygame.draw.rect(canvas, q[6], (int(q[0] - cam_x), int(q[1] - cam_y), sz, sz))
        self.draw_slash(cam_x, cam_y)

    def blit_ent(self, spr, e, cam_x, cam_y):
        cxm = e.x + e.w / 2 - cam_x
        by = e.y + e.h - cam_y
        sw = max(8, min(spr.get_width() - 4, e.w + 6))
        sh_img = SHADOW_S if sw <= 14 else pygame.transform.scale(SHADOW_S, (sw + 6, 6))
        canvas.blit(sh_img, (int(cxm - sh_img.get_width() / 2), int(by - 4)))
        canvas.blit(spr, (int(cxm - spr.get_width() / 2), int(by + 1 - spr.get_height())))

    def draw_slash(self, cam_x, cam_y):
        p = self.player
        if p.atk_t <= 0:
            return
        t = 1 - p.atk_t / ATK_DUR
        base = math.atan2(p.atk_dir[1], p.atk_dir[0])
        cx, cy = p.cx - cam_x, p.cy - cam_y - 2
        for k in range(7):
            aa = base + (-1.25 + 2.5 * max(0.0, t - k * 0.055))
            r = 16 - k * 0.4
            col = C["white"] if k < 2 else (C["cyan"] if k < 4 else C["sky"])
            canvas.fill(col, (int(cx + math.cos(aa) * r) - 1, int(cy + math.sin(aa) * r) - 1, 2, 2))
        a = base + (-1.25 + 2.5 * t)
        pygame.draw.line(canvas, C["lgray"], (cx + math.cos(a) * 4, cy + math.sin(a) * 4),
                         (cx + math.cos(a) * 14, cy + math.sin(a) * 14), 3)
        pygame.draw.line(canvas, C["white"], (cx + math.cos(a) * 5, cy + math.sin(a) * 5),
                         (cx + math.cos(a) * 15, cy + math.sin(a) * 15), 1)

    def draw_night(self):
        ph = (self.time if self.state != "title" else self.tt) / 260.0 * 2 * math.pi
        dark = (math.sin(ph - math.pi / 2) + 1) / 2
        a = int((dark ** 1.6) * 125)
        if a > 2:
            ov = pygame.Surface((VW, VH))
            ov.fill((10, 12, 52))
            ov.set_alpha(a)
            canvas.blit(ov, (0, 0))

    def draw_hud(self):
        p = self.player
        for i in range(p.maxhp):
            canvas.blit(HEART_FULL if i < p.hp else HEART_EMPTY, (3 + i * 9, 3))
        for i in range(p.maxmana):
            x, y = 5 + i * 8, 14
            col = C["sky"] if p.mana >= i + 1 else ((40, 60, 110) if p.mana < i else C["blue"])
            pygame.draw.polygon(canvas, C["black"], [(x, y - 1), (x + 4, y + 3), (x, y + 7), (x - 4, y + 3)])
            pygame.draw.polygon(canvas, col, [(x, y), (x + 3, y + 3), (x, y + 6), (x - 3, y + 3)])
        # XP çubuğu
        pygame.draw.rect(canvas, C["black"], (0, VH - 3, VW, 3))
        pygame.draw.rect(canvas, C["yellow"], (0, VH - 2, int(VW * p.xp / p.need()), 1))
        # mini harita
        if not self.big_map:
            mm = pygame.transform.scale(self.mini, (50, 38))
            mm.set_alpha(215)
            pygame.draw.rect(canvas, C["black"], (VW - 55, 14, 52, 40))
            canvas.blit(mm, (VW - 54, 15))
            px, py = VW - 54 + p.cx / T / 2, 15 + p.cy / T / 2
            if int(self.tt * 3) % 2 == 0:
                canvas.fill(C["white"], (int(px) - 1, int(py) - 1, 2, 2))
            if self.boss in self.enemies:
                bx, by = VW - 54 + self.boss.cx / T / 2, 15 + self.boss.cy / T / 2
                canvas.fill(C["red"], (int(bx) - 1, int(by) - 1, 2, 2))
        else:
            sc = 2
            big = pygame.transform.scale(self.mini, (MW * sc, MH * sc))
            ox, oy = (VW - MW * sc) // 2, (VH - MH * sc) // 2
            pygame.draw.rect(canvas, C["black"], (ox - 3, oy - 3, MW * sc + 6, MH * sc + 6))
            canvas.blit(big, (ox, oy))
            canvas.fill(C["white"] if int(self.tt * 3) % 2 == 0 else C["yellow"],
                        (ox + int(p.cx / T * sc) - 1, oy + int(p.cy / T * sc) - 1, 3, 3))
            canvas.fill(C["red"], (ox + int(self.boss.cx / T * sc) - 2, oy + int(self.boss.cy / T * sc) - 2, 4, 4))
        # patron çubuğu
        if self.boss in self.enemies:
            d = math.hypot(self.boss.cx - p.cx, self.boss.cy - p.cy)
            if d < 190 and self.boss.state != "idle" or d < 100:
                bw = 180
                x = (VW - bw) // 2
                pygame.draw.rect(canvas, C["black"], (x - 2, VH - 17, bw + 4, 8))
                pygame.draw.rect(canvas, (70, 20, 50), (x, VH - 15, bw, 4))
                pygame.draw.rect(canvas, C["red"], (x, VH - 15, int(bw * self.boss.hp / self.boss.maxhp), 4))
        # pusula oku
        if self.boss in self.enemies:
            dx, dy = self.boss.cx - p.cx, self.boss.cy - p.cy
            d = math.hypot(dx, dy)
            if d > 170:
                a = math.atan2(dy, dx)
                ox, oy = VW / 2, 14
                pts = [(ox + math.cos(a) * 7, oy + math.sin(a) * 7),
                       (ox + math.cos(a + 2.5) * 5, oy + math.sin(a + 2.5) * 5),
                       (ox + math.cos(a - 2.5) * 5, oy + math.sin(a - 2.5) * 5)]
                pygame.draw.polygon(canvas, C["yellow"], pts, 0)
                pygame.draw.polygon(canvas, C["black"], pts, 1)

    # ------------------------------------------------------------------ çizim
    def draw(self):
        sx = sy = 0
        if self.shake >= 1:
            s = int(self.shake)
            sx, sy = random.randint(-s, s), random.randint(-s, s)
        st = self.back_state if self.state == "settings" else self.state
        if st == "title":
            span_x, span_y = MW * T - VW - 200, MH * T - VH - 200
            cx = 100 + (math.sin(self.tt * 0.11) * 0.5 + 0.5) * span_x
            cy = 100 + (math.cos(self.tt * 0.09) * 0.5 + 0.5) * span_y
            self.world.draw(canvas, int(cx), int(cy), self.tt)
            self.draw_night()
            ov = pygame.Surface((VW, VH))
            ov.fill((10, 10, 30))
            ov.set_alpha(120)
            canvas.blit(ov, (0, 0))
            bob = int(math.sin(self.tt * 3) * 2)
            spr = sprite(("pl", "down", 0), make_player, "down", 0)
            big = pygame.transform.scale(spr, (spr.get_width() * 2, spr.get_height() * 2))
            canvas.blit(big, (VW // 2 - big.get_width() // 2, 62 + bob))
        else:
            cx, cy = int(self.cam[0]) + sx, int(self.cam[1]) + sy
            self.draw_scene(cx, cy)
            self.draw_night()
            self.draw_hud()
            if st in ("dead", "win", "pause") or self.state == "settings":
                ov = pygame.Surface((VW, VH))
                ov.fill((60, 0, 10) if st == "dead" else (10, 10, 30))
                if st in ("dead", "win"):
                    ov.set_alpha(min(170, int(self.end_t * 200)))
                else:
                    ov.set_alpha(150)
                canvas.blit(ov, (0, 0))
        pygame.transform.scale(canvas, (SW, SH), screen)
        self.draw_text(sx, sy)

    def draw_text(self, sx, sy):
        self.ui = []
        st = self.back_state if self.state == "settings" else self.state
        if self.state == "settings":
            self.draw_settings()
        elif st == "title":
            self.draw_title_text()
        else:
            self.draw_game_text(sx, sy)
        self.top_buttons()

    # ------------------------------------------------------------------ arayüz parçaları
    def button(self, rect, label, fn, selected=False, font=None):
        mx, my = pygame.mouse.get_pos()
        over = rect.collidepoint(mx, my)
        pygame.draw.rect(screen, (70, 80, 140) if over else (34, 38, 70), rect, border_radius=6)
        pygame.draw.rect(screen, C["yellow"] if selected else (120, 130, 190), rect, 3 if selected else 2,
                         border_radius=6)
        text(screen, label, font or FONT_SM, C["white"], rect.center, "center")
        self.ui.append((rect, fn))

    def top_buttons(self):
        mx, my = pygame.mouse.get_pos()
        xr = pygame.Rect(SW - 52, 8, 44, 36)
        over = xr.collidepoint(mx, my)
        pygame.draw.rect(screen, (225, 75, 90) if over else (170, 50, 66), xr, border_radius=6)
        pygame.draw.rect(screen, C["white"], xr, 2, border_radius=6)
        pygame.draw.line(screen, C["white"], (xr.x + 12, xr.y + 9), (xr.right - 12, xr.bottom - 9), 4)
        pygame.draw.line(screen, C["white"], (xr.x + 12, xr.bottom - 9), (xr.right - 12, xr.y + 9), 4)
        self.ui.append((xr, quit_game))
        if self.state in ("title", "play", "pause"):
            gr = pygame.Rect(SW - 104, 8, 44, 36)
            over = gr.collidepoint(mx, my)
            pygame.draw.rect(screen, (80, 90, 150) if over else (44, 50, 96), gr, border_radius=6)
            pygame.draw.rect(screen, C["white"], gr, 2, border_radius=6)
            gx, gy = gr.center
            for i in range(8):
                a = i * math.pi / 4
                pygame.draw.line(screen, C["white"], (gx + math.cos(a) * 7, gy + math.sin(a) * 7),
                                 (gx + math.cos(a) * 12, gy + math.sin(a) * 12), 4)
            pygame.draw.circle(screen, C["white"], (gx, gy), 9)
            pygame.draw.circle(screen, (44, 50, 96), (gx, gy), 4)
            self.ui.append((gr, self.open_settings))

    @staticmethod
    def dir_label(slot):
        names = [key_name(SET.keys[a][slot]) for a in ("up", "left", "down", "right") if SET.keys[a][slot] is not None]
        return " ".join(names)

    @staticmethod
    def label(act):
        return " / ".join(key_name(k) for k in SET.keys[act] if k is not None) or "—"

    def draw_title_text(self):
        text(screen, "PİKSEL ŞÖVALYE", FONT_BIG, C["yellow"], (SW // 2, 70), "midtop")
        text(screen, "KARA KALE'NİN LANETİ", FONT_MID, C["cyan"], (SW // 2, 150), "midtop")
        text(screen, "Haritayı gez, canavarları yen, Kara Şövalye'yi yok et!", FONT_SM, C["lime"],
             (SW // 2, 410), "midtop")
        lines = ["Yürü:  %s   |   %s" % (self.dir_label(0), self.dir_label(1)),
                 "Kılıç:  %s" % self.label("attack"),
                 "Ateş büyüsü (mana):  %s" % self.label("magic"),
                 "Takla (dokunulmaz):  %s" % self.label("dash"),
                 "M: Harita     P: Duraklat     F11: Tam ekran"]
        for i, ln in enumerate(lines):
            text(screen, ln, FONT_SM, C["white"], (SW // 2, 452 + i * 28), "midtop")
        for i, (lab, fn) in enumerate((("BAŞLA  [ENTER]", self.new_game), ("AYARLAR  [S]", self.open_settings),
                                       ("ÇIKIŞ  [ESC]", quit_game))):
            r = pygame.Rect(0, 0, 300, 56)
            r.center = (SW // 2 + (i - 1) * 330, 640)
            self.button(r, lab, fn, selected=(i == 0), font=FONT_MID)

    def draw_game_text(self, sx, sy):
        p = self.player
        cx, cy = int(self.cam[0]) + sx, int(self.cam[1]) + sy
        for t in self.texts:
            text(screen, t[2], FONT_XS, t[4], (int((t[0] - cx) * SCALE), int((t[1] - cy) * SCALE)), "midbottom")
        text(screen, "Sv.%d" % p.level, FONT_SM, C["yellow"], (12, 112))
        text(screen, "Altın: %d" % p.coins, FONT_SM, C["gold"], (12, 136))
        if self.boss in self.enemies:
            d = math.hypot(self.boss.cx - p.cx, self.boss.cy - p.cy)
            if (d < 190 and self.boss.state != "idle") or d < 100:
                text(screen, "KARA ŞÖVALYE", FONT_SM, C["red"], (SW // 2, SH - 96), "midtop")
            elif d > 170:
                text(screen, "Kale: %d adım" % int(d / T), FONT_XS, C["yellow"], (SW // 2, 98), "midtop")
        if self.time < 12 and self.state == "play":
            text(screen, "Kuzeydoğudaki Kara Kale'ye ulaş!  (M: harita)", FONT_XS, C["white"],
                 (SW // 2, SH - 30), "midbottom")
        if self.state == "pause":
            text(screen, "DURAKLATILDI", FONT_BIG, C["white"], (SW // 2, 150), "midtop")
            for i, (lab, fn) in enumerate((("DEVAM  [P]", self.resume), ("AYARLAR  [S]", self.open_settings),
                                           ("BAŞLIK EKRANI  [Q]", self.to_title))):
                r = pygame.Rect(0, 0, 400, 58)
                r.center = (SW // 2, 320 + i * 80)
                self.button(r, lab, fn, selected=(i == 0), font=FONT_MID)
        if self.state in ("dead", "win") and self.end_t > 0.8:
            mm, ss = int(self.time) // 60, int(self.time) % 60
            if self.state == "dead":
                text(screen, "YENİLDİN", FONT_BIG, C["red"], (SW // 2, 170), "midtop")
            else:
                text(screen, "ZAFER!", FONT_BIG, C["yellow"], (SW // 2, 150), "midtop")
                text(screen, "Kara Şövalye yok edildi, diyar kurtuldu!", FONT_MID, C["lime"], (SW // 2, 240), "midtop")
            text(screen, "Süre %02d:%02d   Öldürülen %d   Altın %d   Seviye %d" % (mm, ss, p.kills, p.coins, p.level),
                 FONT_MID, C["white"], (SW // 2, 310), "midtop")
            for i, (lab, fn) in enumerate((("YENİ OYUN  [R]", self.new_game), ("ÇIKIŞ  [ESC]", quit_game))):
                r = pygame.Rect(0, 0, 360, 58)
                r.center = (SW // 2, 430 + i * 80)
                self.button(r, lab, fn, selected=(i == 0), font=FONT_MID)

    # ------------------------------------------------------------------ ayarlar menüsü
    def resume(self):
        self.state = "play"

    def to_title(self):
        self.state = "title"

    def open_settings(self):
        if self.state == "settings":
            return
        self.back_state = "pause" if self.state == "play" else self.state
        self.state = "settings"
        self.sel = [0, 0]
        self.rebind = None

    def close_settings(self):
        SET.save()
        self.rebind = None
        self.state = self.back_state

    def toggle_fullscreen(self):
        try:
            pygame.display.toggle_fullscreen()
        except Exception:
            pass
        SET.fullscreen = not SET.fullscreen
        SET.save()

    def change_volume(self, d):
        SET.volume = clamp(SET.volume + d, 0, 10)
        apply_volume()
        sfx("pick")
        SET.save()

    def set_volume_from_mouse(self):
        mx = pygame.mouse.get_pos()[0]
        SET.volume = clamp(int(round((mx - 612) / 312 * 10)), 0, 10)
        apply_volume()
        sfx("pick")
        SET.save()

    def activate(self, row, col=0):
        self.sel = [row, col if row < 7 else 0]
        if row < 7:
            self.rebind = (row, col)
        elif row == 8:
            self.toggle_fullscreen()
        elif row == 9:
            SET.reset_keys()
            SET.save()
        elif row == 10:
            self.close_settings()

    def draw_settings(self):
        panel = pygame.Rect(180, 20, SW - 360, 650)
        bg = pygame.Surface(panel.size)
        bg.fill((16, 18, 40))
        bg.set_alpha(238)
        screen.blit(bg, panel)
        pygame.draw.rect(screen, C["lgray"], panel, 3, border_radius=8)
        text(screen, "AYARLAR", FONT_MID, C["yellow"], (SW // 2, 34), "midtop")
        text(screen, "TUŞ 1", FONT_XS, C["cyan"], (660, 90), "midtop")
        text(screen, "TUŞ 2", FONT_XS, C["cyan"], (880, 90), "midtop")
        Y0, STEP = 116, 46
        for row in range(11):
            y = Y0 + row * STEP
            if self.sel[0] == row:
                pygame.draw.rect(screen, (30, 36, 84), (200, y - 4, SW - 400, 46), border_radius=6)
        for i, (act, lab) in enumerate(ACTIONS):
            y = Y0 + i * STEP
            text(screen, lab, FONT_SM, C["white"], (230, y + 19), "midleft")
            for col in (0, 1):
                r = pygame.Rect(560 + col * 220, y, 200, 38)
                if self.rebind == (i, col):
                    nm = "TUŞA BAS..." if int(self.tt * 3) % 2 == 0 else ""
                else:
                    nm = key_name(SET.keys[act][col])
                self.button(r, nm, (lambda i=i, c=col: self.activate(i, c)),
                            selected=(self.sel == [i, col] and self.rebind is None) or self.rebind == (i, col))
        # ses
        y = Y0 + 7 * STEP
        text(screen, "Ses seviyesi", FONT_SM, C["white"], (230, y + 19), "midleft")
        self.button(pygame.Rect(560, y, 44, 38), "-", lambda: self.change_volume(-1), font=FONT_MID)
        self.button(pygame.Rect(936, y, 44, 38), "+", lambda: self.change_volume(1), font=FONT_MID)
        for j in range(10):
            on = j < SET.volume
            pygame.draw.rect(screen, C["lime"] if on else (50, 56, 90), (612 + j * 31, y + 4, 27, 30))
            pygame.draw.rect(screen, C["black"], (612 + j * 31, y + 4, 27, 30), 2)
        self.ui.append((pygame.Rect(612, y, 312, 38), self.set_volume_from_mouse))
        # tam ekran
        y = Y0 + 8 * STEP
        text(screen, "Tam ekran  [F11]", FONT_SM, C["white"], (230, y + 19), "midleft")
        self.button(pygame.Rect(560, y, 200, 38), "AÇIK" if SET.fullscreen else "KAPALI",
                    lambda: self.activate(8), selected=self.sel[0] == 8)
        # varsayılan
        y = Y0 + 9 * STEP
        self.button(pygame.Rect(560, y, 420, 38), "Varsayılan tuşlara dön", lambda: self.activate(9),
                    selected=self.sel[0] == 9)
        y = Y0 + 10 * STEP
        self.button(pygame.Rect(560, y, 200, 38), "GERİ  [ESC]", lambda: self.activate(10),
                    selected=self.sel[0] == 10)
        text(screen, "Yön tuşları: gezin    ENTER: değiştir    DEL: temizle    ESC: geri", FONT_XS,
             C["lgray"], (SW // 2, 622), "midtop")
        if self.tt < self.msg_until:
            text(screen, "Bu tuş sisteme ayrılmış, başka bir tuş seç.", FONT_XS, C["orange"],
                 (SW // 2, 644), "midtop")
        else:
            text(screen, "Aynı tuş başka yerde kullanılıyorsa oradan kaldırılır.", FONT_XS, C["lgray"],
                 (SW // 2, 644), "midtop")

    # ------------------------------------------------------------------ olaylar
    def event(self, ev):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.rebind = None
            for rect, fn in reversed(self.ui):
                if rect.collidepoint(ev.pos):
                    fn()
                    break
            return
        if ev.type != pygame.KEYDOWN:
            return
        k = ev.key
        if self.state == "settings":
            self.settings_key(k)
            return
        if k == pygame.K_F11:
            self.toggle_fullscreen()
        if self.state == "title":
            if k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.new_game()
            elif k == pygame.K_s:
                self.open_settings()
            elif k == pygame.K_ESCAPE:
                quit_game()
        elif self.state == "play":
            if k in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "pause"
            elif k == pygame.K_m:
                self.big_map = not self.big_map
        elif self.state == "pause":
            if k in (pygame.K_p, pygame.K_ESCAPE):
                self.state = "play"
            elif k == pygame.K_q:
                self.state = "title"
            elif k == pygame.K_s:
                self.open_settings()
        elif self.state in ("dead", "win"):
            if k == pygame.K_r and self.end_t > 0.8:
                self.new_game()
            elif k == pygame.K_ESCAPE:
                quit_game()

    def settings_key(self, k):
        if self.rebind:
            row, col = self.rebind
            if k == pygame.K_ESCAPE:
                self.rebind = None
            elif k in (pygame.K_BACKSPACE, pygame.K_DELETE):
                SET.set_key(ACTIONS[row][0], col, None)
                SET.save()
                self.rebind = None
            elif k in RESERVED:
                self.msg_until = self.tt + 2.5
            else:
                SET.set_key(ACTIONS[row][0], col, k)
                SET.save()
                self.rebind = None
                sfx("pick")
            return
        row, col = self.sel
        if k == pygame.K_F11:
            self.toggle_fullscreen()
        elif k == pygame.K_ESCAPE:
            self.close_settings()
        elif k == pygame.K_UP:
            self.sel[0] = (row - 1) % 11
            if self.sel[0] >= 7:
                self.sel[1] = 0
        elif k == pygame.K_DOWN:
            self.sel[0] = (row + 1) % 11
            if self.sel[0] >= 7:
                self.sel[1] = 0
        elif k == pygame.K_LEFT:
            if row < 7:
                self.sel[1] = 0
            elif row == 7:
                self.change_volume(-1)
            elif row == 8:
                self.toggle_fullscreen()
        elif k == pygame.K_RIGHT:
            if row < 7:
                self.sel[1] = 1
            elif row == 7:
                self.change_volume(1)
            elif row == 8:
                self.toggle_fullscreen()
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if row != 7:
                self.activate(row, col)
        elif k in (pygame.K_DELETE, pygame.K_BACKSPACE) and row < 7:
            SET.set_key(ACTIONS[row][0], col, None)
            SET.save()


def init_assets():
    global HEART_FULL, HEART_EMPTY, SHADOW_S
    make_tiles()
    build_sounds()
    HEART_FULL = make_heart(True)
    HEART_EMPTY = make_heart(False)
    SHADOW_S = make_shadow()


def main():
    init_assets()
    game = Game()
    while True:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            game.event(ev)
        game.update(dt, pygame.key.get_pressed())
        game.draw()
        pygame.display.flip()


if __name__ == "__main__":
    main()