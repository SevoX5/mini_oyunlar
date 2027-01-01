#!/usr/bin/env python3
"""
GÖLGE KULE - pygame ile piksel sanatı platform oyunu
Kırmızı atkılı ninja ile kuleyi tırman: Sonbahar -> Kış -> Yaz bölgelerini geç,
düşmanlarla savaş ve çıkış kapısına ulaş.

Kontroller
  Sol/Sağ veya A/D   : yürü
  Boşluk             : zıpla (Yukarı/W de zıplatır, merdiven yanında tırmanır)
  Yukarı/Aşağı       : merdiven tırman
  X / J / Z / Ctrl   : KILIÇ saldırısı
  C / K / V          : shuriken fırlat
  M                  : sesi aç/kapat
  R                  : yeniden başla
  Esc veya sağ üstteki ≡ : AYARLAR (tuşları değiştir)
  Sağ üstteki X      : oyunu kapat

Çalıştırma:   pip install pygame      sonra      python golge_kule.py
"""
import array
import math
import os
import random
import sys

import pygame

# ----------------------------------------------------------------- sabitler
TS = 16                      # karo boyutu
VW, VH = 480, 270            # iç çözünürlük (main içinde ekrana göre ayarlanır)
FPS = 60
DT = 1.0 / FPS

SPEED = 78.0
JUMP_V = -205.0
GRAV = 640.0
MAX_FALL = 280.0
CLIMB = 52.0

W = 40                       # harita genişliği (karo)
ROOMS = 9                    # oda sayısı (3 bölge x 3 oda)
H = 1 + 6 * ROOMS + 1

SCARF, SCARF_SH = (216, 50, 58), (150, 28, 46)
HOOD, HOOD_HI, HOOD_SH = (60, 66, 142), (96, 108, 192), (38, 40, 98)
BODY, BODY_HI, BODY_SH = (46, 52, 114), (74, 84, 152), (32, 34, 84)
BELT, BOOT, FACE, EYE = (210, 160, 70), (24, 24, 52), (16, 18, 42), (236, 246, 255)


def clamp(v, a, b):
    return max(a, min(b, v))


def lighten(c, d):
    return tuple(clamp(v + d, 0, 255) for v in c)


def vary(c, rnd, a=8):
    d = rnd.randint(-a, a)
    return tuple(clamp(v + d, 0, 255) for v in c)


# ----------------------------------------------------------------- temalar
THEMES = [
    dict(  # 0 - SONBAHAR (sıcak turuncu tonlar, düşen yapraklar)
        name="SONBAHAR", sky=((34, 16, 40), (176, 96, 58)), orb=(244, 196, 126), orb_halo=(240, 150, 80),
        brick=(150, 88, 50), mortar=(74, 42, 30), cap=(180, 114, 62),
        back=(64, 40, 40), back_m=(36, 22, 28), far=(84, 46, 60), near=(44, 26, 42), lit=(255, 190, 90),
        flame=((214, 90, 24), (240, 130, 36), (255, 224, 120), (255, 244, 190)), glow=(78, 46, 14),
        spike=((120, 128, 150), (170, 180, 200), (225, 232, 245)), part="leaf",
        guard=((104, 160, 76), (64, 110, 54)), bat=(96, 56, 132, 62, 34, 90), guard_hp=2, bat_hp=1,
        arch=(126, 80, 56), slip=False),
    dict(  # 1 - KIŞ (soğuk mavi tonlar, kar, kaygan buz)
        name="KIŞ", sky=((6, 12, 38), (70, 104, 170)), orb=(232, 240, 255), orb_halo=(150, 190, 255),
        brick=(98, 114, 154), mortar=(46, 54, 86), cap=(176, 204, 236),
        back=(38, 48, 76), back_m=(22, 28, 50), far=(38, 56, 104), near=(22, 32, 66), lit=(190, 225, 255),
        flame=((50, 120, 236), (90, 170, 250), (190, 232, 255), (240, 250, 255)), glow=(18, 46, 92),
        spike=((110, 150, 190), (170, 215, 245), (236, 250, 255)), part="snow",
        guard=((120, 190, 232), (70, 126, 190)), bat=(190, 214, 255, 120, 150, 210), guard_hp=4, bat_hp=2,
        arch=(120, 140, 180), slip=True),
    dict(  # 2 - YAZ (sıcak kırmızı/turuncu, kor parçacıkları)
        name="YAZ", sky=((52, 10, 20), (240, 120, 40)), orb=(255, 216, 120), orb_halo=(255, 130, 50),
        brick=(204, 130, 72), mortar=(112, 64, 40), cap=(236, 174, 98),
        back=(96, 48, 44), back_m=(58, 28, 30), far=(126, 42, 50), near=(72, 24, 34), lit=(255, 210, 90),
        flame=((255, 70, 20), (255, 130, 30), (255, 214, 70), (255, 250, 190)), glow=(104, 42, 10),
        spike=((150, 60, 40), (240, 110, 50), (255, 190, 90)), part="ember",
        guard=((214, 84, 62), (150, 50, 40)), bat=(255, 140, 50, 190, 70, 30), guard_hp=4, bat_hp=2,
        arch=(190, 112, 70), slip=False),
]


def zone_of_row(ty):
    i = clamp((ty - 1) // 6, 0, ROOMS - 1)
    return (ROOMS - 1 - i) // 3


# ----------------------------------------------------------------- harita
# spikes: 2 genişliğinde diken çifti | mounds: 1-2-1 tümsek | ledges: 4 genişliğinde alçak duvar
PLAN = {
    8: dict(spikes=[14], mounds=[], ledges=[], guards=[24], bats=[]),
    7: dict(spikes=[24], mounds=[12], ledges=[], guards=[18], bats=[]),
    6: dict(spikes=[12, 26], mounds=[], ledges=[], guards=[], bats=[19]),
    5: dict(spikes=[22], mounds=[], ledges=[10], guards=[15, 29], bats=[]),
    4: dict(spikes=[], mounds=[10, 26], ledges=[], guards=[], bats=[18, 22]),
    3: dict(spikes=[10, 18, 27], mounds=[], ledges=[], guards=[14], bats=[23]),
    2: dict(spikes=[12, 23], mounds=[], ledges=[], guards=[17, 29], bats=[26]),
    1: dict(spikes=[22, 29], mounds=[11], ledges=[], guards=[16, 26], bats=[20]),
    0: dict(spikes=[14, 24], mounds=[], ledges=[], guards=[8], bats=[19, 30]),
}


class Level:
    def __init__(self):
        self.grid = [['#'] * W for _ in range(H)]
        self.torches, self.arches = [], []
        self.guards, self.bats, self.gems = [], [], []
        self.start = self.goal = None
        self.build()

    # '#': tuğla  w: arka duvar  .: gökyüzü penceresi  H: merdiven  ^: diken
    def tile(self, tx, ty):
        if tx < 0 or tx >= W or ty < 0 or ty >= H:
            return '#'
        return self.grid[ty][tx]

    def solid(self, tx, ty):
        return self.tile(tx, ty) == '#'

    def ground_cell(self, tx, ty):
        t = self.tile(tx, ty)
        return t == '#' or (t == 'H' and self.tile(tx, ty - 1) != 'H')

    def build(self):
        g = self.grid
        lx = [36 if i % 2 == 0 else 3 for i in range(ROOMS - 1)]
        for i in range(ROOMS):
            top = 1 + 6 * i
            for r in range(top, top + 5):
                for x in range(1, W - 1):
                    g[r][x] = 'w'
        for i in range(ROOMS - 1):
            f = 6 + 6 * i
            for r in range(f, f + 6):
                g[r][lx[i]] = 'H'
        for i in range(ROOMS):
            top = 1 + 6 * i
            ground = top + 4
            plan = PLAN[i]
            if i % 2 == 0:
                for r in range(top, top + 3):
                    for x in range(16, 23):
                        g[r][x] = '.'

            def gem(x, dy):
                self.gems.append((x * TS + 8, (ground - dy) * TS + 8))
            for x in plan['spikes']:
                g[ground][x] = g[ground][x + 1] = '^'
                gem(x, 2); gem(x + 1, 2)
            for x in plan['mounds']:
                g[ground][x] = g[ground][x + 1] = g[ground][x + 2] = '#'
                g[ground - 1][x + 1] = '#'
                gem(x + 1, 3)
            for x in plan['ledges']:
                for k in range(4):
                    g[ground][x + k] = '#'
                gem(x + 1, 2); gem(x + 2, 2)
            for x in plan['guards']:
                self.guards.append((x * TS + 8, (ground + 1) * TS))
            for x in plan['bats']:
                self.bats.append((x * TS + 8, (top + 2) * TS + 8))
            for x in (12, 26, 33):
                self.torches.append((x * TS + 8, (top + 1) * TS + 8))
            for x in ([28] if i % 2 == 0 else [8, 28]):
                self.arches.append((x, top + 2))
        self.start = (36 * TS + 8, (1 + 6 * (ROOMS - 1) + 5) * TS)
        self.goal = (3 * TS + 8, (1 + 4 + 1) * TS)


# ----------------------------------------------------------------- görseller
def make_brick(base, mortar, seed, cap=None):
    rnd = random.Random(seed)
    s = pygame.Surface((TS, TS))
    s.fill(mortar)
    for row in range(4):
        y = row * 4
        off = 0 if row % 2 == 0 else 4
        for bx in range(-1, 3):
            x = bx * 8 + off
            col = vary(base, rnd)
            pygame.draw.rect(s, col, (x, y, 7, 3))
            pygame.draw.line(s, lighten(col, 18), (x, y), (x + 6, y))
            pygame.draw.line(s, lighten(col, -22), (x, y + 2), (x + 6, y + 2))
    if cap:
        s.fill(cap, (0, 0, TS, 3))
        s.fill(lighten(cap, 34), (0, 0, TS, 1))
        s.fill(lighten(cap, -50), (0, 3, TS, 1))
        for vx in (3 + seed % 3, 11 + seed % 3):
            s.fill(lighten(cap, -40), (vx, 1, 1, 2))
    return s


def make_ladder():
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    wood, dark, hi = (150, 98, 54), (84, 52, 30), (190, 130, 76)
    for x in (3, 11):
        s.fill(dark, (x, 0, 3, TS))
        s.fill(wood, (x, 0, 2, TS))
        s.fill(hi, (x, 0, 1, TS))
    for y in (1, 5, 9, 13):
        s.fill(dark, (5, y + 1, 6, 2))
        s.fill(wood, (5, y, 6, 2))
    return s


def make_spikes(cols):
    d, m, l = cols
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    for k in range(3):
        x0 = k * 5
        pygame.draw.polygon(s, m, [(x0, 15), (x0 + 2, 6), (x0 + 5, 15)])
        pygame.draw.polygon(s, l, [(x0, 15), (x0 + 2, 6), (x0 + 2, 15)])
        s.set_at((x0 + 2, 6), (255, 255, 255))
    s.fill(d, (0, 15, TS, 1))
    return s


def make_glow(radius, power, tint):
    s = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        k = (1 - r / radius) ** 1.6
        c = (int(tint[0] * power * k), int(tint[1] * power * k), int(tint[2] * power * k))
        pygame.draw.circle(s, c, (radius, radius), r)
    return s


def draw_arch(surf, tx, ty, frame):
    x, y = tx * TS, ty * TS
    dark = (22, 14, 24)
    pygame.draw.rect(surf, frame, (x - 2, y + 16, 36, 32))
    pygame.draw.circle(surf, frame, (x + 16, y + 16), 18)
    pygame.draw.rect(surf, dark, (x, y + 16, 32, 32))
    pygame.draw.circle(surf, dark, (x + 16, y + 16), 16)
    for k in range(10):
        a = math.pi * (k / 9.0)
        px = x + 16 - int(math.cos(a) * 17)
        py = y + 16 - int(math.sin(a) * 17)
        surf.fill(lighten(frame, 40), (px, py, 1, 1))
    surf.fill(lighten(dark, 8), (x + 2, y + 18, 28, 30))
    surf.fill(dark, (x + 4, y + 20, 24, 28))
    surf.fill(lighten(frame, -30), (x - 2, y + 46, 36, 2))


def render_static(lv):
    """Tüm sabit harita tek yüzeye çizilir (hızlı)."""
    surf = pygame.Surface((W * TS, H * TS), pygame.SRCALPHA)
    tiles = []
    for z, th in enumerate(THEMES):
        tiles.append(dict(
            solid=[make_brick(th['brick'], th['mortar'], s) for s in range(4)],
            caps=[make_brick(th['brick'], th['mortar'], s, cap=th['cap']) for s in range(4)],
            back=[make_brick(th['back'], th['back_m'], 10 + s) for s in range(4)],
            spikes=make_spikes(th['spike'])))
    ladder = make_ladder()
    for ty in range(H):
        z = zone_of_row(ty)
        tl = tiles[z]
        for tx in range(W):
            c = lv.grid[ty][tx]
            p = (tx * TS, ty * TS)
            v = (tx * 7 + ty * 13) % 4
            if c == '#':
                surf.blit(tl['caps'][v] if lv.tile(tx, ty - 1) != '#' else tl['solid'][v], p)
            elif c in 'w^H':
                surf.blit(tl['back'][v], p)
                if lv.tile(tx - 1, ty) == '#':
                    surf.fill((26, 16, 26), (p[0], p[1], 2, TS))
                if lv.tile(tx + 1, ty) == '#':
                    surf.fill((26, 16, 26), (p[0] + TS - 2, p[1], 2, TS))
                if lv.tile(tx, ty - 1) == '#':
                    surf.fill((26, 16, 26), (p[0], p[1], TS, 2))
                if c == '^':
                    surf.blit(tl['spikes'], p)
                elif c == 'H':
                    surf.blit(ladder, p)
    for tx, ty in lv.arches:
        draw_arch(surf, tx, ty, THEMES[zone_of_row(ty)]['arch'])
    for ty in range(H):
        for tx in range(W):
            if lv.grid[ty][tx] != '.':
                continue
            p = (tx * TS, ty * TS)
            stone, edge = (128, 112, 118), (60, 46, 58)
            if lv.tile(tx - 1, ty) != '.':
                surf.fill(edge, (p[0], p[1], 1, TS)); surf.fill(stone, (p[0] + 1, p[1], 2, TS))
            if lv.tile(tx + 1, ty) != '.':
                surf.fill(edge, (p[0] + TS - 1, p[1], 1, TS)); surf.fill(stone, (p[0] + TS - 3, p[1], 2, TS))
            if lv.tile(tx, ty - 1) != '.':
                surf.fill(edge, (p[0], p[1], TS, 1)); surf.fill(stone, (p[0], p[1] + 1, TS, 2))
            if lv.tile(tx, ty + 1) != '.':
                surf.fill(edge, (p[0], p[1] + TS - 1, TS, 1)); surf.fill(stone, (p[0], p[1] + TS - 3, TS, 2))
    for cx, cy, z in lv.torches:
        surf.fill((74, 54, 48), (cx - 1, cy + 2, 2, 5))
        surf.fill((104, 84, 76), (cx - 3, cy, 6, 2))
        surf.fill((60, 44, 40), (cx - 3, cy + 1, 1, 1))
    return surf


def make_background(th):
    """Bir bölge için: gökyüzü, ay/güneş, uzak ve yakın kale silüeti."""
    sky = pygame.Surface((VW, VH))
    a, b = th['sky']
    for y in range(VH):
        k = y / VH
        c = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
        pygame.draw.line(sky, c, (0, y), (VW, y))
    rnd = random.Random(7)
    for _ in range(VW // 4):
        x, y = rnd.randrange(VW), rnd.randrange(int(VH * 0.7))
        sky.set_at((x, y), rnd.choice([(150, 160, 210), (210, 214, 240), (120, 126, 176)]))

    moon = pygame.Surface((90, 90), pygame.SRCALPHA)
    for r, al in ((44, 18), (38, 30), (32, 48), (27, 76)):
        pygame.draw.circle(moon, th['orb_halo'] + (al,), (45, 45), r)
    pygame.draw.circle(moon, th['orb'], (45, 45), 22)
    pygame.draw.circle(moon, lighten(th['orb'], -26), (38, 38), 4)
    pygame.draw.circle(moon, lighten(th['orb'], -26), (51, 49), 5)
    pygame.draw.circle(moon, lighten(th['orb'], -16), (50, 35), 2)

    hc = max(330, VH + 100)
    w = VW + 90

    def castle(color, seed, hmin, hmax, base_h, windows):
        s = pygame.Surface((w, hc), pygame.SRCALPHA)
        r = random.Random(seed)
        pygame.draw.rect(s, color, (0, hc - base_h, w, base_h))
        for x in range(0, w, 8):
            pygame.draw.rect(s, color, (x, hc - base_h - 5, 5, 5))
        x = r.randint(10, 30)
        while x < w:
            tw, th_ = r.randint(16, 26), r.randint(hmin, hmax)
            top = hc - th_
            pygame.draw.rect(s, color, (x - tw // 2, top, tw, th_))
            pygame.draw.polygon(s, color, [(x - tw // 2 - 2, top), (x, top - tw - 10), (x + tw // 2 + 2, top)])
            for _ in range(r.randint(1, windows)):
                wx = x - tw // 2 + 3 + r.randrange(max(1, tw - 8))
                wy = top + 10 + r.randrange(max(1, th_ - 40))
                s.fill(th_c['lit'], (wx, wy, 2, 3))
            x += r.randint(36, 66)
        return s
    th_c = th
    far = castle(th['far'], 1, 150, 300, 100, 2)
    near = castle(th['near'], 2, 90, 200, 60, 1)
    return sky, moon, far, near


# ----------------------------------------------------------------- ses
RATE = 22050


def _wave(kind, ph):
    f = ph % 1.0
    if kind == 'sq':
        return 1.0 if f < 0.5 else -1.0
    if kind == 'sq25':
        return 1.0 if f < 0.25 else -1.0
    if kind == 'tri':
        return 4 * abs(f - 0.5) - 1
    if kind == 'saw':
        return 2 * f - 1
    return math.sin(ph * math.tau)


def synth(dur, f0, f1=None, kind='sq', vol=0.3, decay=4.0):
    n = int(RATE * dur)
    f1 = f0 if f1 is None else f1
    out, ph = [], 0.0
    for i in range(n):
        k = i / n
        ph += (f0 + (f1 - f0) * k) / RATE
        out.append(_wave(kind, ph) * math.exp(-decay * k) * min(1.0, i / 90.0) * vol)
    return out


def noise(dur, vol=0.3, decay=5.0, smooth=0.5):
    n = int(RATE * dur)
    out, prev = [], 0.0
    for i in range(n):
        prev = prev * smooth + random.uniform(-1, 1) * (1 - smooth)
        out.append(prev * vol * math.exp(-decay * i / n))
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def to_sound(samples, vol=1.0):
    arr = array.array('h', [int(clamp(s, -1, 1) * 32000) for s in samples])
    snd = pygame.mixer.Sound(buffer=arr.tobytes())
    snd.set_volume(vol)
    return snd


def make_music(root, scale, bpm, seed, lead_kind, bass_kind, bars, density, lead_decay, lead_vol, mul=1.0):
    step = 60.0 / bpm / 2
    total = int(RATE * step * 8 * len(bars))
    buf = [0.0] * total
    rnd = random.Random(seed)

    def add(s0, dur, freq, vol, kind, decay):
        i0, n, inc, ph = int(s0 * step * RATE), int(dur * step * RATE), freq / RATE, 0.0
        for j in range(n):
            idx = i0 + j
            if idx >= total:
                break
            ph += inc
            buf[idx] += _wave(kind, ph) * math.exp(-decay * j / n) * min(1.0, j / 60.0) * vol
    for b, ch in enumerate(bars):
        rf = root * 2 ** (ch / 12.0)
        for st in range(8):
            s = b * 8 + st
            if st % 4 == 0:
                add(s, 3.6, rf / 2, 0.20, bass_kind, 1.4)
            elif bass_kind == 'sq' and st % 2 == 0:
                add(s, 1.0, rf / 2, 0.12, 'sq25', 3.0)
            if st % 2 == 1:
                add(s, 1.0, rf * 2 ** (rnd.choice([0, 3, 7, 12]) / 12.0), 0.05, 'tri', 5.0)
            if rnd.random() < density:
                deg = rnd.choice(scale) + rnd.choice([0, 0, 12])
                add(s, rnd.choice([1, 1, 2]), rf * 2 ** (deg / 12.0) * mul, lead_vol, lead_kind, lead_decay)
    return buf


# ----------------------------------------------------------------- ayarlar (tuş atama)
ACTIONS = [("left", "SOLA GİT"), ("right", "SAĞA GİT"), ("up", "YUKARI / MERDİVEN"),
           ("down", "AŞAĞI / MERDİVEN"), ("jump", "ZIPLA"), ("sword", "KILIÇ"), ("shoot", "SHURIKEN")]
DEFAULT_KEYS = {
    "left": [pygame.K_LEFT, pygame.K_a], "right": [pygame.K_RIGHT, pygame.K_d],
    "up": [pygame.K_UP, pygame.K_w], "down": [pygame.K_DOWN, pygame.K_s],
    "jump": [pygame.K_SPACE, None], "sword": [pygame.K_x, pygame.K_j], "shoot": [pygame.K_c, pygame.K_k],
}
RESERVED = (pygame.K_r, pygame.K_m, pygame.K_ESCAPE)
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "golge_kule_ayarlar.json")
KEY_NAMES = {"left": "SOL OK", "right": "SAĞ OK", "up": "YUKARI OK", "down": "AŞAĞI OK", "space": "BOŞLUK",
             "return": "ENTER", "left shift": "SOL SHIFT", "right shift": "SAĞ SHIFT",
             "left ctrl": "SOL CTRL", "right ctrl": "SAĞ CTRL", "tab": "TAB"}


def key_label(k):
    if k is None:
        return "-"
    n = pygame.key.name(k)
    return KEY_NAMES.get(n, n.upper())


class Settings:
    def __init__(self):
        self.keys = {a: list(v) for a, v in DEFAULT_KEYS.items()}
        self.load()

    def reset(self):
        self.keys = {a: list(v) for a, v in DEFAULT_KEYS.items()}
        self.save()

    def load(self):
        try:
            import json
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                data = json.load(f)
            for a, _ in ACTIONS:
                if a in data:
                    ks = []
                    for nme in data[a][:2]:
                        try:
                            ks.append(pygame.key.key_code(nme) if nme else None)
                        except (ValueError, TypeError):
                            ks.append(None)
                    while len(ks) < 2:
                        ks.append(None)
                    self.keys[a] = ks
        except Exception:
            pass

    def save(self):
        try:
            import json
            data = {a: [pygame.key.name(k) if k is not None else "" for k in v] for a, v in self.keys.items()}
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def assign(self, action, slot, key):
        for a in self.keys:                          # aynı tuş başka yerde varsa oradan al
            self.keys[a] = [None if k == key else k for k in self.keys[a]]
        self.keys[action][slot] = key
        self.save()

    def clear(self, action, slot):
        self.keys[action][slot] = None
        self.save()

    def held(self, pressed, action):
        return any(k is not None and pressed[k] for k in self.keys[action])


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sfx, self.tracks = {}, []
        self.zone = None
        self.chan = 0
        try:
            try:
                pygame.mixer.init(frequency=RATE, size=-16, channels=1, buffer=512, allowedchanges=0)
            except TypeError:
                pygame.mixer.init(RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)
            self.mch = [pygame.mixer.Channel(0), pygame.mixer.Channel(1)]
            self.build()
            self.ok = True
        except Exception as e:                         # ses cihazı yoksa sessiz devam et
            print("Ses başlatılamadı:", e)

    def build(self):
        S = self.sfx
        S['jump'] = to_sound(synth(0.14, 330, 720, 'sq', 0.22, 3), 0.6)
        S['land'] = to_sound(noise(0.06, 0.4, 6, 0.8), 0.5)
        S['slash'] = to_sound(mix(noise(0.17, 0.35, 4, 0.35), synth(0.17, 700, 220, 'saw', 0.10, 4)), 0.7)
        S['throw'] = to_sound(mix(noise(0.09, 0.3, 4, 0.3), synth(0.09, 900, 1500, 'sq25', 0.08, 3)), 0.5)
        S['hit'] = to_sound(mix(noise(0.12, 0.5, 6, 0.4), synth(0.1, 180, 80, 'sq', 0.3, 4)), 0.8)
        S['kill'] = to_sound(mix(synth(0.32, 420, 60, 'sq', 0.28, 3), noise(0.2, 0.3, 5, 0.5)), 0.8)
        S['hurt'] = to_sound(synth(0.3, 280, 70, 'saw', 0.32, 3), 0.8)
        S['gem'] = to_sound(synth(0.07, 1047, 1047, 'sq25', 0.2, 2) + synth(0.16, 1568, 1568, 'sq25', 0.2, 4), 0.55)
        S['die'] = to_sound(synth(0.8, 380, 40, 'saw', 0.32, 2), 0.9)
        S['win'] = to_sound(sum([synth(0.13, f, f, 'sq25', 0.22, 2) for f in (523, 659, 784)], [])
                            + synth(0.6, 1047, 1047, 'sq25', 0.22, 3), 0.8)
        S['zone'] = to_sound(sum([synth(0.28, f, f, 'sin', 0.3, 3) for f in (659, 880, 1319)], []), 0.7)
        # müzikler (bölgeye göre)
        self.tracks = [
            to_sound(make_music(220.0, [0, 2, 3, 5, 7, 8, 10], 104, 11, 'sq25', 'tri', [0, -4, -2, -5], 0.55, 4.0, 0.10), 0.5),
            to_sound(make_music(293.7, [0, 2, 3, 7, 10], 72, 22, 'sin', 'tri', [0, -2, -4, -7], 0.45, 2.2, 0.20, 2.0), 0.55),
            to_sound(make_music(164.8, [0, 1, 4, 5, 7, 8, 10], 138, 33, 'sq25', 'sq', [0, 1, 0, -2], 0.7, 5.0, 0.10), 0.45),
        ]

    def play(self, name):
        if self.ok and not self.muted:
            self.sfx[name].play()

    def music(self, zone):
        if not self.ok or zone == self.zone:
            return
        self.zone = zone
        old = self.mch[self.chan]
        old.fadeout(900)
        self.chan = 1 - self.chan
        ch = self.mch[self.chan]
        ch.set_volume(0.0 if self.muted else 1.0)
        ch.play(self.tracks[zone], loops=-1, fade_ms=900)

    def toggle(self):
        self.muted = not self.muted
        if self.ok:
            for ch in self.mch:
                ch.set_volume(0.0 if self.muted else 1.0)


# ----------------------------------------------------------------- fizik
def move_x(b, dx, lv):
    b.x += dx
    y0, y1 = int(b.y // TS), int((b.y + b.h - 0.01) // TS)
    if dx > 0:
        tx = int((b.x + b.w - 0.001) // TS)
        for ty in range(y0, y1 + 1):
            if lv.solid(tx, ty):
                b.x = tx * TS - b.w - 0.01
                return True
    elif dx < 0:
        tx = int(b.x // TS)
        for ty in range(y0, y1 + 1):
            if lv.solid(tx, ty):
                b.x = (tx + 1) * TS + 0.01
                return True
    return False


def move_y(b, dy, lv, oneway=True):
    prev_bottom = b.y + b.h
    b.y += dy
    x0, x1 = int((b.x + 0.01) // TS), int((b.x + b.w - 0.01) // TS)
    if dy >= 0:
        r = int((b.y + b.h) // TS)
        for tx in range(x0, x1 + 1):
            t = lv.tile(tx, r)
            if t == '#' or (oneway and t == 'H' and lv.tile(tx, r - 1) != 'H' and prev_bottom <= r * TS + 0.05):
                b.y = r * TS - b.h
                return 'down'
    else:
        r = int(b.y // TS)
        for tx in range(x0, x1 + 1):
            if lv.solid(tx, r):
                b.y = (r + 1) * TS
                return 'up'
    return None


def overlap(a, b):
    return a.x < b.x + b.w and a.x + a.w > b.x and a.y < b.y + b.h and a.y + a.h > b.y


# ----------------------------------------------------------------- varlıklar
class Player:
    w, h = 8, 14

    def __init__(self, lv, cx, bottom):
        self.lv = lv
        self.x, self.y = cx - self.w / 2, bottom - self.h
        self.vx = self.vy = 0.0
        self.face = 1
        self.on_ground = False
        self.climbing = False
        self.anim_climb = False
        self.hp, self.max_hp = 5, 5
        self.invuln = self.stun = self.coyote = self.jbuf = 0.0
        self.shoot_cd = self.throw_t = 0.0
        self.attack_t = self.attack_cd = 0.0
        self.hit_ids = set()
        self.t = 0.0
        self.gems = 0

    @property
    def cx(self):
        return self.x + self.w / 2

    def hurt(self, game, from_x):
        if self.invuln > 0 or self.hp <= 0:
            return
        self.hp -= 1
        self.invuln, self.stun = 1.3, 0.28
        self.climbing = False
        self.attack_t = 0
        self.vy = -120
        self.vx = 95 if self.cx >= from_x else -95
        game.shake = 0.18
        game.burst(self.cx, self.y + 7, (230, 60, 70), 10)
        game.audio.play('hurt' if self.hp > 0 else 'die')

    def update(self, inp, game):
        lv = self.lv
        self.t += DT
        for a in ('invuln', 'stun', 'shoot_cd', 'throw_t', 'attack_cd'):
            setattr(self, a, max(0.0, getattr(self, a) - DT))
        bottom = self.y + self.h
        tx = int(self.cx // TS)
        zone = zone_of_row(int((bottom - 1) // TS))
        ladder_here = lv.tile(tx, int((bottom - 2) // TS)) == 'H'
        move = (1 if inp['right'] else 0) - (1 if inp['left'] else 0)
        if self.stun > 0:
            move = 0
        if inp['space_edge'] or (inp['up_edge'] and not ladder_here):
            self.jbuf = 0.11
        self.jbuf = max(0.0, self.jbuf - DT)

        # --- kılıç saldırısı
        if inp['sword_edge'] and self.attack_cd <= 0 and self.stun <= 0 and not self.climbing:
            self.attack_t, self.attack_cd = 0.2, 0.27
            self.hit_ids = set()
            game.audio.play('slash')
        if self.attack_t > 0:
            self.attack_t = max(0.0, self.attack_t - DT)
            if 1 - self.attack_t / 0.2 > 0.12:
                rx = self.cx - 2 if self.face > 0 else self.cx - 22
                rect = pygame.Rect(rx, self.y - 3, 24, 19)
                for e in game.enemies:
                    if id(e) not in self.hit_ids and not e.dead and rect.colliderect(pygame.Rect(e.x, e.y, e.w, e.h)):
                        self.hit_ids.add(id(e))
                        e.damage(game, 2, self.face)
                        game.hitstop = 0.05
                        game.shake = max(game.shake, 0.08)
        # --- shuriken
        if inp['shoot_edge'] and self.shoot_cd <= 0 and self.stun <= 0:
            self.shoot_cd, self.throw_t = 0.3, 0.14
            game.shurikens.append(Shuriken(self.cx + self.face * 6, self.y + 6.5, self.face))
            game.audio.play('throw')

        # --- merdivene tutun
        if not self.climbing and self.stun <= 0:
            if inp['up'] and ladder_here:
                self.climbing = True
            elif (inp['down'] and self.on_ground and lv.tile(tx, int((bottom + 1) // TS)) == 'H'
                  and not ladder_here):
                self.climbing = True
                self.y += 3
            if self.climbing:
                self.vx = self.vy = 0.0
                self.attack_t = 0

        if self.climbing:
            dy = ((1 if inp['down'] else 0) - (1 if inp['up'] else 0)) * CLIMB
            self.x = int(self.cx // TS) * TS + (TS - self.w) / 2
            r = move_y(self, dy * DT, lv, oneway=False)
            if r == 'down':
                self.climbing = False
                self.on_ground = True
            if inp['space_edge']:
                self.climbing = False
                self.vy = -150
                self.vx = move * SPEED
            if self.climbing:
                tx2 = int(self.cx // TS)
                if lv.tile(tx2, int((self.y + self.h - 2) // TS)) != 'H':
                    if dy < 0:
                        rr = int((self.y + self.h - 2) // TS)
                        self.y = (rr + 1) * TS - self.h
                        self.on_ground = True
                    self.climbing = False
                    self.vy = 0
            self.anim_climb = dy != 0
        else:
            target = move * SPEED
            slip = THEMES[zone]['slip'] and self.on_ground
            if self.stun > 0:
                self.vx -= clamp(self.vx, -1, 1) * 260 * DT
            else:
                acc = (330 if slip else 1000) if self.on_ground else 560
                if abs(target) > 0:
                    self.vx += clamp(target - self.vx, -acc * DT, acc * DT)
                    self.face = 1 if move > 0 else -1
                else:
                    fr = (130 if slip else 1200) if self.on_ground else 300
                    self.vx -= clamp(self.vx, -fr * DT, fr * DT)
            held = inp['space'] or inp['up']
            g = GRAV * (1.0 if (self.vy > 0 or held) else 2.3)
            self.vy = min(MAX_FALL, self.vy + g * DT)
            self.coyote = 0.09 if self.on_ground else max(0.0, self.coyote - DT)
            if self.jbuf > 0 and self.coyote > 0 and self.stun <= 0:
                self.vy = JUMP_V
                self.jbuf = self.coyote = 0.0
                self.on_ground = False
                game.dust(self.cx, self.y + self.h, 4)
                game.audio.play('jump')
            if move_x(self, self.vx * DT, lv):
                self.vx = 0
            was_vy = self.vy
            r = move_y(self, self.vy * DT, lv)
            self.on_ground = False
            if r == 'down':
                if was_vy > 150:
                    game.dust(self.cx, self.y + self.h, 5)
                    game.audio.play('land')
                self.on_ground = True
                self.vy = 0
            elif r == 'up':
                self.vy = 0

        # --- dikenler
        x0, x1 = int(self.x // TS), int((self.x + self.w) // TS)
        y0, y1 = int(self.y // TS), int((self.y + self.h) // TS)
        me = pygame.Rect(self.x, self.y, self.w, self.h)
        for ty in range(y0, y1 + 1):
            for tx2 in range(x0, x1 + 1):
                if lv.tile(tx2, ty) == '^' and me.colliderect(pygame.Rect(tx2 * TS + 2, ty * TS + 9, 12, 7)):
                    self.hurt(game, tx2 * TS + 8)
                    self.vy = -150

    def sprite(self):
        s = pygame.Surface((24, 16), pygame.SRCALPHA)
        ox, t = 4, self.t

        def R(x, y, w, h, c):
            s.fill(c, (x + ox, y, w, h))

        moving = self.on_ground and abs(self.vx) > 8 and not self.climbing
        frame = int(t * 11) % 4
        bob = 0
        if not self.climbing:
            if moving:
                bob = 1 if frame in (1, 3) else 0
            elif self.on_ground and int(t * 2.4) % 2:
                bob = 1
        hy = bob
        arm_b = [1, 0, -1, 0][frame] if moving else 0
        R(4, 9 + hy + arm_b, 2, 3, BODY_SH)
        if self.climbing:
            up = int(t * 8) % 2 if self.anim_climb else 0
            R(5, 13 - up, 3, 3, BODY_SH); R(5, 15 - up, 3, 1, BOOT)
            R(9, 12 + up, 3, 3, BODY_SH); R(9, 14 + up, 3, 1, BOOT)
        elif not self.on_ground:
            if self.vy < 0:
                R(6, 13, 3, 2, BODY_SH); R(5, 14, 4, 1, BOOT)
                R(9, 12, 3, 2, BODY_SH); R(9, 13, 4, 1, BOOT)
            else:
                R(5, 13, 2, 3, BODY_SH); R(5, 15, 3, 1, BOOT)
                R(10, 13, 2, 3, BODY_SH); R(10, 15, 3, 1, BOOT)
        elif moving:
            sft = [-2, 0, 2, 0][frame]
            ha = 2 if frame == 1 else 3
            hb = 2 if frame == 3 else 3
            R(6 + sft, 16 - ha, 2, ha, BODY_SH); R(6 + sft, 15, 3, 1, BOOT)
            R(9 - sft, 16 - hb, 2, hb, BODY_SH); R(9 - sft, 15, 3, 1, BOOT)
        else:
            R(6, 13, 2, 3, BODY_SH); R(6, 15, 3, 1, BOOT)
            R(9, 13, 2, 3, BODY_SH); R(9, 15, 3, 1, BOOT)
        R(5, 9 + hy, 7, 4, BODY); R(5, 9 + hy, 7, 1, BODY_HI)
        R(5, 12 + hy, 7, 1, BELT); R(8, 12 + hy, 1, 1, lighten(BELT, 40))
        R(5, 1 + hy, 7, 6, HOOD); R(6, 1 + hy, 5, 1, HOOD_HI); R(5, 6 + hy, 7, 1, HOOD_SH)
        s.set_at((5 + ox, 1 + hy), (0, 0, 0, 0)); s.set_at((11 + ox, 1 + hy), (0, 0, 0, 0))
        if self.climbing:
            R(6, 3 + hy, 5, 2, HOOD_SH)
        else:
            R(8, 3 + hy, 4, 2, FACE)
            R(9, 3 + hy, 1, 1, EYE); R(11, 3 + hy, 1, 1, EYE)
        R(5, 7 + hy, 7, 1, SCARF); R(5, 8 + hy, 6, 1, SCARF_SH)
        if self.attack_t > 0:                                   # kılıç sallama
            prog = 1 - self.attack_t / 0.2
            ang = -1.25 + 2.5 * prog
            hx, hyy = 11 + ox, 9 + hy
            ex, ey = hx + int(math.cos(ang) * 9), hyy + int(math.sin(ang) * 9)
            R(9, 8 + hy, 3, 2, BODY_HI)
            pygame.draw.line(s, (232, 240, 252), (hx, hyy), (ex, ey))
            pygame.draw.line(s, (150, 160, 190), (hx, hyy + 1), (ex, ey + 1))
            pygame.draw.line(s, (120, 80, 50), (hx - 1, hyy), (hx + 1, hyy))
        elif self.throw_t > 0:
            R(10, 8 + hy, 6, 2, BODY_HI); R(15, 8 + hy, 1, 2, (70, 70, 84))
        else:
            arm_f = [-1, 0, 1, 0][frame] if moving else 0
            if self.climbing:
                arm_f = -3 + (int(t * 8) % 2)
            R(9, 9 + hy + arm_f, 3, 2, BODY_HI); R(10, 11 + hy + arm_f, 2, 1, (70, 70, 84))
            # sırtta kılıç sapı
            R(3, 6 + hy, 1, 4, (120, 80, 50))
        fast = abs(self.vx) > 8
        for k in range(1, 8):
            wave = math.sin(t * 14 - k * 0.8) * (1.4 if fast or not self.on_ground else 0.7)
            droop = 0.05 * k if fast else 0.35 * k
            lift = -self.vy / 260.0 * k * 0.55
            y = int(round(7 + hy + wave + droop + lift))
            R(4 - k + 1, y, 1, 2, SCARF if k < 5 else SCARF_SH)
        if self.face < 0:
            s = pygame.transform.flip(s, True, False)
        return s

    def draw(self, surf, cam):
        if self.invuln > 0 and int(self.invuln * 14) % 2:
            return
        surf.blit(self.sprite(), (int(self.x - 8 - cam[0]), int(self.y - 2 - cam[1])))

    def draw_slash(self, surf, cam):
        if self.attack_t <= 0:
            return
        prog = 1 - self.attack_t / 0.2
        cxs, cys = self.cx - cam[0], self.y + 7 - cam[1]
        sweep = min(1.0, prog * 1.5)
        a0, a1 = -1.2, -1.2 + 2.4 * sweep
        fade = 1 - prog * 0.8
        for rad, col in ((17, (235, 246, 255)), (14, (150, 190, 255)), (11, (90, 120, 200))):
            pts = []
            for k in range(9):
                a = a0 + (a1 - a0) * k / 8
                pts.append((cxs + self.face * math.cos(a) * rad, cys + math.sin(a) * rad * 0.95))
            c = tuple(int(v * fade) for v in col)
            if len(pts) > 1:
                pygame.draw.lines(surf, c, False, [(int(x), int(y)) for x, y in pts], 2)


class Shuriken:
    def __init__(self, x, y, d):
        self.x, self.y, self.vx = x, y, d * 175.0
        self.life, self.rot, self.dead = 1.1, 0.0, False

    def update(self, game):
        self.life -= DT
        self.rot += 0.5
        self.x += self.vx * DT
        if self.life <= 0 or game.lv.tile(int(self.x // TS), int(self.y // TS)) == '#':
            self.dead = True
            game.burst(self.x, self.y, (200, 210, 230), 4)
            return
        r = pygame.Rect(self.x - 3, self.y - 3, 6, 6)
        for e in game.enemies:
            if not e.dead and r.colliderect(pygame.Rect(e.x, e.y, e.w, e.h)):
                e.damage(game, 1, 1 if self.vx > 0 else -1)
                self.dead = True
                return

    def draw(self, surf, cam):
        s = pygame.Surface((9, 9), pygame.SRCALPHA)
        pts = []
        for k in range(8):
            a = self.rot + k * math.pi / 4
            rr = 4 if k % 2 == 0 else 1.6
            pts.append((4.5 + math.cos(a) * rr, 4.5 + math.sin(a) * rr))
        pygame.draw.polygon(s, (206, 216, 236), pts)
        s.set_at((4, 4), (50, 56, 80))
        surf.blit(s, (int(self.x - 4 - cam[0]), int(self.y - 4 - cam[1])))


class Guard:
    w, h = 10, 14

    def __init__(self, lv, cx, bottom, zone):
        self.lv, self.zone = lv, zone
        self.th = THEMES[zone]
        self.x, self.y = cx - self.w / 2, bottom - self.h
        self.vy = 0.0
        self.dir = -1
        self.hp = self.th['guard_hp']
        self.flash = 0.0
        self.dead = False
        self.t = random.random() * 5
        self.moving = False

    def damage(self, game, dmg=1, kdir=0):
        self.hp -= dmg
        self.flash = 0.14
        if kdir:
            move_x(self, kdir * 5, self.lv)
        sk = self.th['guard'][0]
        game.burst(self.x + 5, self.y + 6, sk, 7)
        if self.hp <= 0:
            self.dead = True
            game.burst(self.x + 5, self.y + 7, sk, 18)
            game.gems_drop.append((self.x + 5, self.y + 6))
            game.audio.play('kill')
        else:
            game.audio.play('hit')

    def update(self, game):
        lv, p = self.lv, game.player
        self.t += DT
        self.flash = max(0.0, self.flash - DT)
        chase = abs(p.cx - (self.x + 5)) < 60 and abs(p.y - self.y) < 18 and p.hp > 0
        if chase:
            self.dir = 1 if p.cx > self.x + 5 else -1
        spd = (46 if self.zone == 2 else 38) if chase else 22
        ax = int((self.x + 5 + self.dir * 8) // TS)
        body_row = int((self.y + self.h - 2) // TS)
        blocked = (lv.solid(ax, body_row) or lv.tile(ax, body_row) == '^'
                   or not lv.ground_cell(ax, int((self.y + self.h + 2) // TS)))
        self.moving = False
        if blocked:
            if not chase:
                self.dir *= -1
        else:
            move_x(self, self.dir * spd * DT, lv)
            self.moving = True
        self.vy = min(MAX_FALL, self.vy + GRAV * DT)
        if move_y(self, self.vy * DT, lv):
            self.vy = 0
        if overlap(self, p):
            p.hurt(game, self.x + 5)

    def draw(self, surf, cam):
        s = pygame.Surface((16, 16), pygame.SRCALPHA)
        skin, skin_d = self.th['guard']
        leather, leather_d = (126, 80, 50), (84, 52, 34)
        if self.zone == 1:
            leather, leather_d = (70, 90, 140), (44, 58, 100)
        elif self.zone == 2:
            leather, leather_d = (90, 40, 40), (60, 26, 30)
        fr = int(self.t * 7) % 2 if self.moving else 0
        s.fill(skin_d, (4, 13 - fr, 3, 3 + fr)); s.fill(skin_d, (9, 12 + fr, 3, 4 - fr))
        s.fill((50, 34, 28), (3, 15, 4, 1)); s.fill((50, 34, 28), (9, 15, 4, 1))
        s.fill(leather, (3, 8, 9, 5)); s.fill(leather_d, (3, 12, 9, 1)); s.fill((190, 150, 80), (3, 10, 9, 1))
        s.fill(skin, (4, 2, 8, 6)); s.fill(lighten(skin, 20), (5, 2, 6, 1))
        s.fill(skin, (2, 3, 2, 2)); s.fill(skin, (12, 3, 2, 2))
        s.fill((255, 60, 40), (9, 4, 2, 2)); s.fill((255, 60, 40), (6, 4, 2, 2))
        s.fill((40, 30, 24), (7, 7, 4, 1))
        if self.zone == 2:                                   # boynuzlar
            s.fill((60, 30, 24), (4, 1, 1, 2)); s.fill((60, 30, 24), (11, 1, 1, 2))
        s.fill((120, 82, 44), (12, 5, 2, 8)); s.fill((100, 66, 36), (11, 4, 4, 3))
        if self.dir < 0:
            s = pygame.transform.flip(s, True, False)
        if self.flash > 0:
            s.fill((130, 130, 130, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(s, (int(self.x - 3 - cam[0]), int(self.y - 2 - cam[1])))


class Bat:
    w, h = 10, 8

    def __init__(self, lv, cx, cy, zone):
        self.lv, self.zone = lv, zone
        self.th = THEMES[zone]
        self.ox, self.oy = cx, cy
        self.x, self.y = cx - 5, cy - 4
        self.hp = self.th['bat_hp']
        self.flash = 0.0
        self.dead = False
        self.t = random.random() * 6

    def damage(self, game, dmg=1, kdir=0):
        self.hp -= dmg
        self.flash = 0.14
        if kdir and not self.lv.solid(int((self.x + 5 + kdir * 8) // TS), int((self.y + 4) // TS)):
            self.x += kdir * 8
        w = self.th['bat']
        game.burst(self.x + 5, self.y + 4, w[:3], 10)
        if self.hp <= 0:
            self.dead = True
            game.gems_drop.append((self.x + 5, self.y + 4))
            game.audio.play('kill')
        else:
            game.audio.play('hit')

    def update(self, game):
        lv, p = self.lv, game.player
        self.t += DT
        self.flash = max(0.0, self.flash - DT)
        near = abs(p.cx - (self.x + 5)) < 64 and abs(p.y + 7 - (self.y + 4)) < 44 and p.hp > 0
        if near:
            tx, ty, spd = p.cx, p.y + 6, 42
        else:
            tx = self.ox + math.sin(self.t * 1.3) * 34
            ty = self.oy + math.sin(self.t * 2.7) * 6
            spd = 50
        dx, dy = tx - (self.x + 5), ty - (self.y + 4)
        d = math.hypot(dx, dy) or 1
        step = min(spd * DT, d)
        nx, ny = self.x + dx / d * step, self.y + dy / d * step
        if not lv.solid(int((nx + 5) // TS), int((self.y + 4) // TS)):
            self.x = nx
        if not lv.solid(int((self.x + 5) // TS), int((ny + 4) // TS)):
            self.y = ny
        if overlap(self, p):
            p.hurt(game, self.x + 5)

    def draw(self, surf, cam):
        s = pygame.Surface((16, 12), pygame.SRCALPHA)
        up = int(self.t * 9) % 2
        c = self.th['bat']
        wing, wing_d = c[:3], c[3:]
        if up:
            pygame.draw.polygon(s, wing, [(6, 6), (0, 1), (2, 7), (4, 8)])
            pygame.draw.polygon(s, wing, [(9, 6), (15, 1), (13, 7), (11, 8)])
        else:
            pygame.draw.polygon(s, wing, [(6, 5), (0, 8), (3, 11), (5, 8)])
            pygame.draw.polygon(s, wing, [(9, 5), (15, 8), (12, 11), (10, 8)])
        s.fill(wing_d, (6, 3, 4, 6)); s.fill(wing, (6, 4, 4, 3))
        s.fill(wing_d, (6, 2, 1, 2)); s.fill(wing_d, (9, 2, 1, 2))
        s.fill((255, 80, 80), (6, 5, 1, 1)); s.fill((255, 80, 80), (9, 5, 1, 1))
        if self.flash > 0:
            s.fill((130, 130, 130, 0), special_flags=pygame.BLEND_RGB_ADD)
        surf.blit(s, (int(self.x - 3 - cam[0]), int(self.y - 2 - cam[1])))


class Heart:
    """Öldürülen düşmandan düşen can: alınca +1 can verir."""
    w, h = 8, 7
    ART = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]

    def __init__(self, cx, cy):
        self.x, self.y = cx - 4, cy - 4
        self.vy = -90.0
        self.t = random.random() * 6
        self.life = 25.0
        self.taken = False

    def update(self, game):
        self.t += DT
        self.life -= DT
        self.vy = min(MAX_FALL, self.vy + GRAV * 0.6 * DT)
        if move_y(self, self.vy * DT, game.lv):
            self.vy = 0
        p = game.player
        if p.hp < p.max_hp and abs(self.x + 4 - p.cx) < 9 and abs(self.y + 3 - (p.y + 7)) < 11:
            p.hp += 1
            self.taken = True
            game.burst(self.x + 4, self.y + 3, (255, 110, 130), 10)
            game.audio.play('gem')

    def draw(self, surf, cam):
        if self.life < 4 and int(self.life * 8) % 2:
            return
        bob = int(math.sin(self.t * 4) * 1.5)
        x, y = int(self.x - cam[0]), int(self.y - cam[1]) + bob
        for j, row in enumerate(self.ART):
            for i, ch in enumerate(row):
                if ch == '1':
                    surf.set_at((x + i, y + j), (255, 130, 146) if j == 0 else (230, 40, 64))
        surf.set_at((x + 1, y + 1), (255, 220, 224))


# ----------------------------------------------------------------- oyun
class Game:
    def __init__(self, audio, settings=None):
        self.audio = audio
        self.settings = settings or Settings()
        self.menu_open = False
        self.listening = False
        self.msel = (0, 0)
        self.lv = Level()
        self.lv.torches = [(x, y, zone_of_row(y // TS)) for x, y in self.lv.torches]
        self.static = render_static(self.lv)
        self.bgs = [make_background(th) for th in THEMES]
        self.glows = [[make_glow(26, p, th['glow']) for p in (0.85, 1.0, 0.7)] for th in THEMES]
        self.font = pygame.font.Font(None, 15)
        self.big = pygame.font.Font(None, 24)
        self.mouse = (-1, -1)
        self.close_rect = pygame.Rect(VW - 15, 3, 12, 12)
        self.gear_rect = pygame.Rect(VW - 29, 3, 12, 12)
        self.reset()

    def reset(self):
        lv = self.lv
        self.player = Player(lv, *lv.start)
        self.enemies = ([Guard(lv, x, y, zone_of_row(int(y // TS) - 1)) for x, y in lv.guards]
                        + [Bat(lv, x, y, zone_of_row(int(y // TS))) for x, y in lv.bats])
        self.shurikens, self.particles = [], []
        self.gems = [[x, y, random.random() * 6, False] for x, y in lv.gems]
        self.gems_drop = []
        self.hearts = []
        self.state = 'play'
        self.timer = self.t = self.shake = self.hitstop = 0.0
        self.zone = 0
        self.prev_zone, self.fade = 0, 1.0
        self.banner_t, self.banner = 3.0, THEMES[0]['name']
        self.hint_t = 8.0
        self.ambient = [self.new_amb(random.random() * VH) for _ in range(70)]
        p = self.player
        self.cam = [clamp(p.cx - VW / 2, 0, max(0, W * TS - VW)), clamp(p.y - VH * 0.6, 0, H * TS - VH)]
        self.audio.zone = None
        self.audio.music(0)

    def new_amb(self, y=None):
        kind = THEMES[getattr(self, 'zone', 0)]['part']
        x = random.uniform(-20, VW + 20)
        if y is None:
            y = -6 if kind != 'ember' else VH + 6
        if kind == 'leaf':
            return [x, y, random.uniform(8, 24), random.uniform(14, 30), random.random() * 6, 'leaf',
                    random.choice([(214, 96, 30), (236, 150, 40), (170, 60, 30), (200, 120, 40)])]
        if kind == 'snow':
            return [x, y, random.uniform(-6, 6), random.uniform(14, 34), random.random() * 6, 'snow', (240, 246, 255)]
        return [x, y, random.uniform(-8, 8), -random.uniform(10, 34), random.random() * 6, 'ember',
                random.choice([(255, 150, 40), (255, 90, 30), (255, 210, 90)])]

    def burst(self, x, y, color, n):
        for _ in range(n):
            a = random.random() * math.tau
            sp = random.uniform(20, 90)
            self.particles.append([x, y, math.cos(a) * sp, math.sin(a) * sp - 20,
                                   random.uniform(0.25, 0.55), 0.55, color])

    def dust(self, x, y, n):
        for _ in range(n):
            self.particles.append([x + random.uniform(-3, 3), y - 1, random.uniform(-25, 25),
                                   random.uniform(-14, -2), 0.3, 0.3, (190, 170, 150)])

    def update(self, inp):
        self.t += DT
        for a in self.ambient:                       # ortam parçacıkları
            a[4] += DT
            a[0] += (a[2] + math.sin(a[4] * 2) * (10 if a[5] != 'ember' else 6)) * DT
            a[1] += a[3] * DT
        for i, a in enumerate(self.ambient):
            if a[1] > VH + 8 or a[1] < -10 or a[0] < -30 or a[0] > VW + 30:
                self.ambient[i] = self.new_amb()
        if self.hitstop > 0:
            self.hitstop -= DT
            return
        if self.shake > 0:
            self.shake -= DT
        self.hint_t = max(0.0, self.hint_t - DT)
        self.banner_t = max(0.0, self.banner_t - DT)
        self.fade = min(1.0, self.fade + DT * 0.8)
        for pt in self.particles:
            pt[0] += pt[2] * DT; pt[1] += pt[3] * DT; pt[3] += 200 * DT; pt[4] -= DT
        self.particles = [p for p in self.particles if p[4] > 0]
        p = self.player
        if self.state == 'play':
            p.update(inp, self)
            for e in self.enemies:
                e.update(self)
            for s in self.shurikens:
                s.update(self)
            self.enemies = [e for e in self.enemies if not e.dead]
            self.shurikens = [s for s in self.shurikens if not s.dead]
            for x, y in self.gems_drop:
                self.hearts.append(Heart(x, y))      # öldürülen düşman can bırakır
            self.gems_drop = []
            for h in self.hearts:
                h.update(self)
            self.hearts = [h for h in self.hearts if not h.taken and h.life > 0]
            for g in self.gems:
                if not g[3] and abs(g[0] - p.cx) < 9 and abs(g[1] - (p.y + 7)) < 10:
                    g[3] = True
                    p.gems += 1
                    self.burst(g[0], g[1], (120, 220, 255), 8)
                    self.audio.play('gem')
            self.gems = [g for g in self.gems if not g[3]]
            gx, gy = self.lv.goal
            if abs(p.cx - gx) < 10 and abs((p.y + p.h) - gy) < 8:
                self.state, self.timer = 'win', 0.0
                self.audio.play('win')
            if p.hp <= 0:
                self.state, self.timer = 'dead', 0.0
                self.burst(p.cx, p.y + 7, (60, 70, 160), 24)
            z = zone_of_row(int((p.y + 7) // TS))
            if z != self.zone:
                self.prev_zone, self.zone, self.fade = self.zone, z, 0.0
                self.banner, self.banner_t = THEMES[z]['name'], 3.0
                self.audio.music(z)
                self.audio.play('zone')
        else:
            self.timer += DT
        tx = clamp(p.cx + p.face * 14 - VW / 2, 0, max(0, W * TS - VW))
        ty = clamp(p.y - VH * 0.58, 0, H * TS - VH)
        k = min(1.0, 7 * DT)
        self.cam[0] += (tx - self.cam[0]) * k
        self.cam[1] += (ty - self.cam[1]) * k

    # ------------------------------------------------------------ çizim
    def draw_bg(self, surf, zone, cam):
        sky, moon, far, near = self.bgs[zone]
        hc = far.get_height()
        surf.blit(sky, (0, 0))
        surf.blit(moon, (int(VW * 0.62), 14 - int(cam[1] * 0.03)))
        surf.blit(far, (-int(cam[0] * 0.08) - 10, VH + 70 - hc - int(cam[1] * 0.06)))
        surf.blit(near, (-int(cam[0] * 0.16) - 20, VH + 70 - hc - int(cam[1] * 0.1)))

    def draw(self, surf):
        cam = (int(self.cam[0]), int(self.cam[1]))
        if self.shake > 0:
            cam = (cam[0] + random.randint(-1, 1), cam[1] + random.randint(-1, 1))
        if self.fade < 1.0:
            self.draw_bg(surf, self.prev_zone, cam)
            tmp = pygame.Surface((VW, VH))
            self.draw_bg(tmp, self.zone, cam)
            tmp.set_alpha(int(self.fade * 255))
            surf.blit(tmp, (0, 0))
        else:
            self.draw_bg(surf, self.zone, cam)
        surf.blit(self.static, (-cam[0], -cam[1]))
        t = self.t
        for i, (cx, cy, z) in enumerate(self.lv.torches):
            sx, sy = cx - cam[0], cy - cam[1]
            if -10 < sx < VW + 10 and -10 < sy < VH + 10:
                f = int(t * 9 + i * 2) % 3
                c0, c1, c2, c3 = THEMES[z]['flame']
                surf.fill(c0, (sx - 2, sy - 3, 5, 4))
                surf.fill(c1, (sx - 1, sy - 5, 3, 3))
                surf.fill(c1, (sx - 1 + (f - 1), sy - 7, 1, 2))
                surf.fill(c2, (sx - 1, sy - 3, 3, 2))
                surf.fill(c3, (sx, sy - 4, 1, 2))
        gx, gy = self.lv.goal
        self.draw_goal(surf, gx - cam[0], gy - cam[1])
        for x, y, ph, _ in self.gems:
            by = math.sin(t * 3 + ph) * 1.5
            sx, sy = int(x - cam[0]), int(y - cam[1] + by)
            pygame.draw.polygon(surf, (70, 190, 250), [(sx, sy - 4), (sx + 3, sy), (sx, sy + 4), (sx - 3, sy)])
            pygame.draw.polygon(surf, (190, 240, 255), [(sx, sy - 4), (sx - 3, sy), (sx, sy)])
            surf.set_at((sx, sy - 2), (255, 255, 255))
        for h in self.hearts:
            h.draw(surf, cam)
        for e in self.enemies:
            e.draw(surf, cam)
        if self.state != 'dead':
            self.player.draw(surf, cam)
            self.player.draw_slash(surf, cam)
        for s in self.shurikens:
            s.draw(surf, cam)
        for x, y, vx, vy, life, ml, col in self.particles:
            c = tuple(int(v * min(1, life / ml * 1.6)) for v in col)
            surf.fill(c, (int(x - cam[0]), int(y - cam[1]), 2, 2))
        for i, (cx, cy, z) in enumerate(self.lv.torches):
            sx, sy = cx - cam[0], cy - cam[1]
            if -30 < sx < VW + 30 and -30 < sy < VH + 30:
                surf.blit(self.glows[z][int(t * 8 + i) % 3], (sx - 26, sy - 30), special_flags=pygame.BLEND_ADD)
        for x, y, vx, vy, ph, kind, col in self.ambient:     # yaprak / kar / kor
            if kind == 'leaf':
                surf.fill(col, (int(x), int(y), 2, 2)); surf.fill(lighten(col, -50), (int(x) + 1, int(y) + 1, 1, 1))
            elif kind == 'snow':
                surf.fill(col, (int(x), int(y), 1 + int(ph) % 2, 1 + int(ph) % 2))
            else:
                surf.fill(col, (int(x), int(y), 1, 2))
        self.draw_hud(surf)
        if self.state == 'dead' and self.timer > 0.6:
            self.overlay(surf, "OYUN BİTTİ", "R: TEKRAR DENE")
        elif self.state == 'win' and self.timer > 0.3:
            self.overlay(surf, "KAÇTIN!", f"ELMAS: {self.player.gems}     R: TEKRAR")
        if self.menu_open:
            self.draw_menu(surf)

    # ------------------------------------------------------------ ayar menüsü
    def menu_layout(self):
        pw = min(VW - 16, 330)
        px = (VW - pw) // 2
        step = min(15, (VH - 56) // 10)
        y0 = 40
        cells = []
        for i in range(10):
            y = y0 + i * step
            if i < 7:
                cells.append((i, 0, pygame.Rect(px + int(pw * 0.50), y, int(pw * 0.22), step - 2)))
                cells.append((i, 1, pygame.Rect(px + int(pw * 0.74), y, int(pw * 0.22), step - 2)))
            else:
                cells.append((i, 0, pygame.Rect(px + 8, y, pw - 16, step - 2)))
        return px, pw, step, y0, cells

    def open_menu(self):
        self.menu_open, self.listening, self.msel = True, False, (0, 0)

    def close_menu(self):
        self.menu_open = self.listening = False

    def menu_activate(self, row, slot):
        if row < 7:
            self.msel, self.listening = (row, slot), True
        elif row == 7:
            self.audio.toggle()
        elif row == 8:
            self.settings.reset()
        else:
            self.close_menu()

    def menu_key(self, key):
        S = self.settings
        row, slot = self.msel
        if self.listening:
            if key == pygame.K_ESCAPE:
                self.listening = False
            elif key in (pygame.K_BACKSPACE, pygame.K_DELETE):
                S.clear(ACTIONS[row][0], slot)
                self.listening = False
            elif key not in RESERVED:
                S.assign(ACTIONS[row][0], slot, key)
                self.listening = False
            return
        if key == pygame.K_ESCAPE:
            self.close_menu()
        elif key == pygame.K_UP:
            self.msel = ((row - 1) % 10, slot if row - 1 >= 0 and (row - 1) % 10 < 7 else 0)
        elif key == pygame.K_DOWN:
            self.msel = ((row + 1) % 10, slot if (row + 1) % 10 < 7 else 0)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT) and row < 7:
            self.msel = (row, 1 - slot)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.menu_activate(row, slot)

    def menu_click(self, pos):
        if self.listening:
            self.listening = False
        for row, slot, rect in self.menu_layout()[4]:
            if rect.collidepoint(pos):
                self.msel = (row, slot if row < 7 else 0)
                self.menu_activate(row, slot)
                return

    def draw_menu(self, surf):
        dark = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dark.fill((6, 4, 14, 215))
        surf.blit(dark, (0, 0))
        px, pw, step, y0, cells = self.menu_layout()
        pygame.draw.rect(surf, (24, 18, 34), (px - 4, 8, pw + 8, VH - 16))
        pygame.draw.rect(surf, (120, 92, 80), (px - 4, 8, pw + 8, VH - 16), 1)
        t = self.big.render("AYARLAR", False, (255, 230, 150))
        surf.blit(t, ((VW - t.get_width()) // 2, 12))
        sub = self.font.render("Kutuya tıkla, sonra yeni tuşa bas  (BACKSPACE: sil, ESC: iptal)", False, (170, 170, 200))
        surf.blit(sub, ((VW - sub.get_width()) // 2, 28))
        head = self.font.render("TUŞ 1", False, (200, 190, 150))
        surf.blit(head, (px + int(pw * 0.50) + 4, y0 - 1 - 0))
        # başlık satırını kaydırmamak için ilk satırın üstüne yaz
        labels = [a[1] for a in ACTIONS] + ["SES: " + ("KAPALI" if (self.audio.muted or not self.audio.ok) else "AÇIK"),
                                           "VARSAYILANA DÖN", "DEVAM ET"]
        S = self.settings
        for i in range(10):
            y = y0 + i * step
            if i < 7:
                lab = self.font.render(labels[i], False, (225, 220, 235))
                surf.blit(lab, (px + 8, y + 2))
        for row, slot, rect in cells:
            sel = self.msel == (row, slot) or (row >= 7 and self.msel[0] == row)
            hov = rect.collidepoint(self.mouse)
            bg = (70, 52, 90) if sel else ((46, 38, 62) if hov else (34, 28, 46))
            pygame.draw.rect(surf, bg, rect)
            pygame.draw.rect(surf, (230, 200, 120) if sel else (96, 80, 110), rect, 1)
            if row < 7:
                if self.listening and sel:
                    txt, col = "TUŞA BAS...", (255, 220, 100)
                else:
                    txt, col = key_label(S.keys[ACTIONS[row][0]][slot]), (190, 230, 255)
            else:
                txt, col = labels[row], (255, 236, 190) if sel else (220, 214, 230)
            r = self.font.render(txt, False, col)
            surf.blit(r, (rect.x + (rect.w - r.get_width()) // 2, rect.y + (rect.h - r.get_height()) // 2 + 1))

    def draw_goal(self, surf, sx, sy):
        p = 0.5 + 0.5 * math.sin(self.t * 3)
        frame = (96, 70, 58)
        pygame.draw.rect(surf, frame, (sx - 11, sy - 26, 22, 26))
        pygame.draw.circle(surf, frame, (sx, sy - 26), 11)
        inner = (int(120 + 60 * p), int(170 + 50 * p), 255)
        pygame.draw.rect(surf, inner, (sx - 8, sy - 26, 16, 26))
        pygame.draw.circle(surf, inner, (sx, sy - 26), 8)
        pygame.draw.rect(surf, (230, 244, 255), (sx - 4, sy - 26, 8, 26))
        pygame.draw.circle(surf, (230, 244, 255), (sx, sy - 26), 4)
        for k in range(3):
            yy = sy - ((self.t * 14 + k * 9) % 30)
            surf.fill((255, 255, 255), (int(sx - 5 + k * 5), int(yy), 1, 1))

    def draw_hud(self, surf):
        p = self.player
        pygame.draw.rect(surf, (20, 14, 24), (3, 3, 50, 13))
        pygame.draw.rect(surf, (110, 84, 72), (3, 3, 50, 13), 1)
        heart = ["0110110", "1111111", "1111111", "0111110", "0011100", "0001000"]
        for j, row in enumerate(heart):
            for i, ch in enumerate(row):
                if ch == '1':
                    surf.set_at((6 + i, 6 + j), (230, 50, 70) if j > 0 else (255, 120, 130))
        surf.fill((40, 12, 20), (16, 6, 34, 7))
        if p.hp > 0:
            wdt = int(34 * p.hp / p.max_hp)
            surf.fill((206, 34, 48), (16, 6, wdt, 7))
            surf.fill((255, 110, 120), (16, 6, wdt, 2))
        # kapatma düğmesi (sağ üst X)
        r = self.close_rect
        hover = r.collidepoint(self.mouse)
        pygame.draw.rect(surf, (200, 50, 60) if hover else (110, 34, 44), r)
        pygame.draw.rect(surf, (250, 220, 220), r, 1)
        for k in range(7):
            surf.set_at((r.x + 3 + k - 0, r.y + 3 + k - 0 if k < 6 else r.y + 9), (255, 255, 255))
            surf.set_at((r.x + 9 - k + 0, r.y + 3 + k), (255, 255, 255))
        g = self.gear_rect                                   # ayarlar düğmesi
        gh = g.collidepoint(self.mouse)
        pygame.draw.rect(surf, (70, 80, 120) if gh else (36, 40, 70), g)
        pygame.draw.rect(surf, (210, 220, 250), g, 1)
        for k in range(3):
            surf.fill((255, 255, 255), (g.x + 3, g.y + 3 + k * 3, 6, 1))
        # elmas sayacı
        txt = self.font.render(str(p.gems), False, (200, 240, 255))
        sx = g.x - 10 - txt.get_width()
        surf.blit(txt, (sx, 5))
        pygame.draw.polygon(surf, (70, 190, 250), [(sx - 6, 5), (sx - 3, 9), (sx - 6, 13), (sx - 9, 9)])
        if not self.audio.ok or self.audio.muted:
            m = self.font.render("SES KAPALI", False, (230, 150, 150))
            surf.blit(m, (sx - 12 - m.get_width(), 5))
        # bölge başlığı
        if self.banner_t > 0:
            a = clamp(min(self.banner_t, 3.0 - self.banner_t + 0.0) * 1.2, 0, 1)
            col = tuple(int(c * a) for c in (255, 236, 190))
            b = self.big.render(self.banner, False, col)
            surf.blit(b, ((VW - b.get_width()) // 2, 26))
        if self.hint_t > 0:
            a = clamp(self.hint_t, 0, 1)
            col = tuple(int(c * a) for c in (230, 230, 245))
            for i, line in enumerate(("YÜRÜ: OK TUŞLARI   ZIPLA: BOŞLUK   MERDİVEN: YUKARI/AŞAĞI",
                                      "KILIÇ: X   SHURIKEN: C   AYARLAR / TUŞLAR: ESC")):
                h = self.font.render(line, False, col)
                surf.blit(h, ((VW - h.get_width()) // 2, VH - 28 + i * 11))

    def overlay(self, surf, title, sub):
        dark = pygame.Surface((VW, VH), pygame.SRCALPHA)
        dark.fill((6, 4, 14, 170))
        surf.blit(dark, (0, 0))
        a = self.big.render(title, False, (255, 230, 150))
        b = self.font.render(sub, False, (220, 220, 240))
        surf.blit(a, ((VW - a.get_width()) // 2, VH // 2 - 20))
        surf.blit(b, ((VW - b.get_width()) // 2, VH // 2 + 8))


# ----------------------------------------------------------------- ana döngü
def configure(w, h):
    global VW, VH
    VW, VH = w, h


def main():
    pygame.init()
    windowed = os.environ.get("GK_WINDOW") == "1"
    try:
        screen = pygame.display.set_mode((0, 0) if not windowed else (1280, 720),
                                         pygame.FULLSCREEN if not windowed else 0)
    except pygame.error:
        screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Gölge Kule")
    sw, sh = screen.get_size()
    scale = max(2, int(round(sh / 210.0)))
    configure(-(-sw // scale), -(-sh // scale))          # tüm ekranı kaplasın
    pygame.mouse.set_visible(True)

    # yükleniyor ekranı (sesler üretilirken)
    f = pygame.font.Font(None, 40)
    screen.fill((10, 10, 24))
    t = f.render("GÖLGE KULE  -  yükleniyor...", True, (230, 220, 190))
    screen.blit(t, ((sw - t.get_width()) // 2, (sh - t.get_height()) // 2))
    pygame.display.flip()

    audio = Audio()
    settings = Settings()
    game = Game(audio, settings)
    surf = pygame.Surface((VW, VH))
    big = pygame.Surface((VW * scale, VH * scale))
    clock = pygame.time.Clock()
    K = pygame
    while True:
        edge = dict(space_edge=False, up_edge=False, shoot_edge=False, sword_edge=False)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.MOUSEMOTION:
                game.mouse = (e.pos[0] // scale, e.pos[1] // scale)
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mp = (e.pos[0] // scale, e.pos[1] // scale)
                if game.close_rect.collidepoint(mp):
                    return
                if game.menu_open:
                    game.menu_click(mp)
                elif game.gear_rect.collidepoint(mp):
                    game.open_menu()
            if e.type == pygame.KEYDOWN:
                if game.menu_open:
                    game.menu_key(e.key)
                    continue
                if e.key == K.K_ESCAPE:
                    game.open_menu()
                    continue
                if e.key == K.K_r:
                    game.reset()
                if e.key == K.K_m:
                    audio.toggle()
                if e.key in settings.keys['jump']:
                    edge['space_edge'] = True
                if e.key in settings.keys['up']:
                    edge['up_edge'] = True
                if e.key in settings.keys['sword']:
                    edge['sword_edge'] = True
                if e.key in settings.keys['shoot']:
                    edge['shoot_edge'] = True
        k = pygame.key.get_pressed()
        inp = dict(left=settings.held(k, 'left'), right=settings.held(k, 'right'),
                   up=settings.held(k, 'up'), down=settings.held(k, 'down'),
                   space=settings.held(k, 'jump'), **edge)
        if not game.menu_open:
            game.update(inp)
        game.draw(surf)
        pygame.transform.scale(surf, big.get_size(), big)
        screen.blit(big, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
    pygame.quit()
    sys.exit()