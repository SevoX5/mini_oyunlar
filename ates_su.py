"""
ATEŞ VE SU  -  Fireboy & Watergirl tarzı iki kişilik platform oyunu
Python 3 + pygame            (5 seviye: kolaydan zora)

Kurulum:   pip install pygame
Çalıştır:  python ates_ve_su.py

Oyun TAM EKRAN açılır ve görüntü ekranı TAMAMEN doldurur (esnetilir).
(F11: tam ekran    F1 / dişli: ayarlar    M: sesi aç/kapat)
Ses efektleri ve müzik oyunun içinde üretilir, ek dosya gerekmez.

Menüden "Ayarlar" ile:
  - Ateş'i hangi oyuncunun oynayacağı (1. Oyuncu / 2. Oyuncu)
  - her oyuncunun sol / sağ / zıpla / kol tuşları
  - seviye süresi (varsayılan 60 sn, geriye doğru akar)
  - tam ekran, görüntü (esnet / oranı koru), ses efektleri, müzik
değiştirilebilir. Ayarlar ates_su_ayarlar.json dosyasına kaydedilir.

Varsayılan kontroller
  1. Oyuncu : Ok tuşları  (aşağı ok = kolu çek)   -> Ateş
  2. Oyuncu : A, W, D     (S = kolu çek)          -> Su
  R : seviyeyi yeniden başlat     ENTER : sonraki seviye (bitirince)
  1-5 : seviye seç                ESC : menü       M : ses aç/kapat

Kurallar
  - Ateş lavda yaşar, suda ölür.   Su suda yaşar, lavda ölür.
  - Yeşil çamur ikisini de öldürür.
  - Kırmızı elmasları Ateş, mavi elmasları Su toplar.
  - Mor butona basılı tutulunca (ya da üstüne kutu itilince) mor bariyer açılır.
  - Sarı bariyeri kol açar.
  - İkisi de kendi kapısına girince seviye biter.
  - Süre dolmadan bitirmelisin! Süre geriye doğru akar.
"""
import array
import json
import math
import os
import random
import sys

import pygame

TILE = 40
COLS, ROWS = 24, 18
WIDTH, HEIGHT = COLS * TILE, ROWS * TILE
FPS = 60

GRAVITY = 0.55
JUMP_SPEED = -12.5
MOVE_SPEED = 4
MAX_FALL = 13

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ates_su_ayarlar.json")

KEY_LABELS = ["Sol", "Sağ", "Zıpla", "Kol çek / Aşağı"]
DEFAULT_KEYS = {
    "P1": [pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN],
    "P2": [pygame.K_a, pygame.K_d, pygame.K_w, pygame.K_s],
}
# Oyunun kendi kullandığı tuşlar: oyuncu tuşu olarak atanamaz
RESERVED_KEYS = {pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r, pygame.K_F11,
                 pygame.K_F1, pygame.K_m,
                 pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5,
                 pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9}

KEY_TR = {
    pygame.K_LEFT: "SOL OK", pygame.K_RIGHT: "SAĞ OK", pygame.K_UP: "YUKARI OK",
    pygame.K_DOWN: "AŞAĞI OK", pygame.K_SPACE: "BOŞLUK", pygame.K_LSHIFT: "SOL SHIFT",
    pygame.K_RSHIFT: "SAĞ SHIFT", pygame.K_LCTRL: "SOL CTRL", pygame.K_RCTRL: "SAĞ CTRL",
    pygame.K_TAB: "TAB", pygame.K_BACKSPACE: "GERİ SİL",
}


def key_name(k):
    if k in KEY_TR:
        return KEY_TR[k]
    n = pygame.key.name(k)
    return n.upper() if n else "?"


def player_name(pk):
    return "1. Oyuncu" if pk == "P1" else "2. Oyuncu"


# ---------------------------------------------------------------------------
# Ayarlar
# ---------------------------------------------------------------------------
class Settings:
    def __init__(self):
        self.set_defaults()
        self.load()

    def set_defaults(self):
        self.keys = {k: list(v) for k, v in DEFAULT_KEYS.items()}
        self.fire_player = "P1"      # Ateş'i oynayan: "P1" veya "P2"
        self.time_limit = 60         # saniye
        self.fullscreen = True
        self.stretch = True          # True: ekranı tamamen doldur (esnet)
        self.sound_on = True         # ses efektleri
        self.music_on = True         # müzik

    def player_of(self, element):
        if element == "fire":
            return self.fire_player
        return "P2" if self.fire_player == "P1" else "P1"

    def element_of(self, pk):
        return "fire" if self.fire_player == pk else "water"

    def keys_for(self, element):
        return tuple(self.keys[self.player_of(element)])

    def save(self):
        data = {"keys": self.keys, "fire_player": self.fire_player,
                "time_limit": self.time_limit, "fullscreen": self.fullscreen,
                "stretch_v2": self.stretch,
                "sound_on": self.sound_on, "music_on": self.music_on}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except OSError:
            pass

    def load(self):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        try:
            for pk in ("P1", "P2"):
                ks = d["keys"][pk]
                if len(ks) == 4 and all(isinstance(k, int) for k in ks):
                    self.keys[pk] = ks
        except (KeyError, TypeError):
            pass
        if d.get("fire_player") in ("P1", "P2"):
            self.fire_player = d["fire_player"]
        t = d.get("time_limit")
        if isinstance(t, int) and 10 <= t <= 600:
            self.time_limit = t
        self.fullscreen = bool(d.get("fullscreen", True))
        # eski "stretch" anahtarı yok sayılır: varsayılan artık tam esnetme
        self.stretch = bool(d.get("stretch_v2", True))
        self.sound_on = bool(d.get("sound_on", True))
        self.music_on = bool(d.get("music_on", True))


# ---------------------------------------------------------------------------
# Ses: tüm sesler kodla üretilir (dosya gerekmez)
# ---------------------------------------------------------------------------
class Sfx:
    def __init__(self, settings):
        self.settings = settings
        self.ok = False
        self.sounds = {}
        self.music = None
        self.music_ch = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, fmt, self.channels = pygame.mixer.get_init()
            if fmt != -16:
                return
            self.build()
            self.ok = True
        except Exception:
            self.ok = False

    # --- üretim ------------------------------------------------------------
    def tone(self, f0, f1, dur, wave="sine", vol=0.5, decay=0.0):
        rate = self.rate
        n = max(1, int(rate * dur))
        out = []
        phase = 0.0
        att = 0.004 * rate
        rel = 0.02 * rate
        for i in range(n):
            t = i / n
            f = f0 + (f1 - f0) * t
            phase += f / rate
            ph = phase % 1.0
            if wave == "sine":
                v = math.sin(2 * math.pi * ph)
            elif wave == "square":
                v = 0.6 if ph < 0.5 else -0.6
            elif wave == "tri":
                v = 4 * abs(ph - 0.5) - 1
            else:
                v = random.uniform(-1, 1)
            env = min(1.0, i / att, (n - i) / rel)
            if decay:
                env *= (1 - t) ** decay
            out.append(v * env * vol)
        return out

    def silence(self, dur):
        return [0.0] * int(self.rate * dur)

    def to_sound(self, samples):
        arr = array.array("h")
        for s in samples:
            v = int(max(-1.0, min(1.0, s)) * 32767)
            for _ in range(self.channels):
                arr.append(v)
        return pygame.mixer.Sound(buffer=arr.tobytes())

    def build(self):
        T = self.tone
        S = self.sounds
        S["jump"] = self.to_sound(T(280, 620, 0.16, "sine", 0.45, 0.6))
        S["gem"] = self.to_sound(T(988, 988, 0.07, "square", 0.25) + T(1318, 1318, 0.16, "square", 0.25, 1.0))
        S["lever"] = self.to_sound(T(160, 120, 0.07, "square", 0.4) + T(300, 220, 0.09, "square", 0.35, 1.0))
        S["button_on"] = self.to_sound(T(330, 330, 0.09, "square", 0.3, 0.8))
        S["button_off"] = self.to_sound(T(220, 220, 0.09, "square", 0.3, 0.8))
        S["tick"] = self.to_sound(T(900, 900, 0.04, "square", 0.2))
        S["dead"] = self.to_sound(T(440, 70, 0.7, "square", 0.4, 0.5) + T(0, 0, 0.1, "noise", 0.0))
        win = []
        for f in (523, 659, 784, 1047):
            win += T(f, f, 0.13, "tri", 0.5, 0.3)
        win += T(1047, 1047, 0.35, "tri", 0.5, 1.0)
        S["win"] = self.to_sound(win)
        S["menu"] = self.to_sound(T(600, 600, 0.04, "square", 0.2))
        self.build_music()

    def build_music(self):
        eighth = 0.25
        a3 = 220.0

        def fr(semi):
            return a3 * 2 ** (semi / 12)
        bars_mel = [
            [12, 15, 17, 15, 12, None, 10, 12],
            [8, 12, 15, 12, 8, None, 7, 8],
            [10, 14, 17, 14, 10, None, 7, 10],
            [7, 11, 14, 11, 7, None, 4, 7],
        ]
        bass = [-12, -16, -14, -17]
        lead, low = [], []
        for bi, bar in enumerate(bars_mel):
            for n in bar:
                if n is None:
                    lead += self.silence(eighth)
                else:
                    lead += self.tone(fr(n), fr(n), eighth, "tri", 0.30, 0.8)
            for _ in range(2):
                low += self.tone(fr(bass[bi]), fr(bass[bi]), eighth * 4, "square", 0.16, 0.9)
        n = min(len(lead), len(low))
        mix = [lead[i] + low[i] for i in range(n)]
        self.music = self.to_sound(mix)
        self.music.set_volume(0.45)

    # --- çalma -------------------------------------------------------------
    def play(self, name):
        if self.ok and self.settings.sound_on:
            snd = self.sounds.get(name)
            if snd:
                snd.play()

    def sync_music(self):
        if not self.ok or not self.music:
            return
        if self.settings.music_on:
            if self.music_ch is None or not self.music_ch.get_busy():
                self.music_ch = self.music.play(loops=-1)
        else:
            self.music.stop()
            self.music_ch = None


# ---------------------------------------------------------------------------
# Harita karakterleri
#  #  duvar          L lav            W su            G yeşil çamur
#  R  kırmızı elmas  B mavi elmas     F ateş kapısı   D su kapısı
#  f  Ateş başlangıç               w  Su başlangıç
#  X  itilebilir kutu                 P  mor buton
#  V  kol                             1  mor bariyer (butonla)   2 sarı bariyer (kolla)
# Her satır tam 24 karakter, her seviye 18 satır olmalı.
# "@FIRE" / "@WATER" ipuçları ayarlardaki tuşlarla otomatik doldurulur.
# ---------------------------------------------------------------------------
LEVELS = [
    # ------------------------------------------------------------ 1 (kolay)
    {
        "name": "Başlangıç",
        "hints": [("@FIRE", 60, 300),
                  ("@WATER", 60, 330),
                  ("Kırmızı: lav, mavi: su. Yanlış havuza girme!", 60, 360),
                  ("İkiniz de kapıya ulaşın.", 60, 390)],
        "rows": [
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "#......................#",
            "#......................#",
            "#......................#",
            "#......................#",
            "#..................FD..#",
            "#...............########",
            "#..............#########",
            "#.............##########",
            "#fwR.B.R..B..###########",
            "#######LL#WW############",
            "########################",
        ],
    },
    # ------------------------------------------------------------ 2 (butonlar)
    {
        "name": "Butonlar",
        "hints": [("Biri butona bassın,", 60, 460),
                  ("diğeri bariyerden geçsin!", 60, 488),
                  ("Sağdaki buton bariyeri açık tutar.", 540, 460)],
        "rows": [
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "#...........1..........#",
            "#...........1..........#",
            "#...........1..........#",
            "#...........1..........#",
            "#fwRP..R.B..1..B.R.P.FD#",
            "#######LL######WW#######",
            "########################",
        ],
    },
    # ------------------------------------------------------------ 3 (iki kat + kol)
    {
        "name": "Kol",
        "hints": [("Kolun yanında 'aşağı' tuşuna bas", 60, 372),
                  ("Basamaktan yukarı zıpla!", 330, 560)],
        "rows": [
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "#...............2......#",
            "#.......R...B...2......#",
            "#............V..2...FD.#",
            "#....###GG##############",
            "#......................#",
            "#..###.................#",
            "#..####...R...B.....fw.#",
            "##########LL##WW########",
            "########################",
        ],
    },
    # ------------------------------------------------------------ 4 (kutu)
    {
        "name": "Kutu",
        "hints": [("Kutuyu butonun üstüne it!", 60, 372)],
        "rows": [
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "########################",
            "#...............1......#",
            "#.....B....R....1......#",
            "#.......X....P..1....FD#",
            "#....#############GG####",
            "#......................#",
            "#..###.................#",
            "#..####....R.....B...fw#",
            "###########LL####WW#####",
            "########################",
        ],
    },
    # ------------------------------------------------------------ 5 (zor)
    {
        "name": "Kule",
        "hints": [("Zor seviye! Birlikte çalışın.", 300, 505),
                  ("Kol: 'aşağı' tuşu", 260, 250)],
        "rows": [
            "########################",
            "#...............1......#",
            "#...............1......#",
            "#.......R...B...1...FD.#",
            "#....###################",
            "#............2.........#",
            "#..###.......2.........#",
            "#B.####...R..2..V......#",
            "##########GG#######....#",
            "#......................#",
            "#.........R....B..###..#",
            "#......X.....P...####..#",
            "#....###################",
            "#......................#",
            "#..###.................#",
            "#..####..R....B.....fw.#",
            "#########LL###WW########",
            "########################",
        ],
    },
]
for _n, _lv in enumerate(LEVELS):
    assert len(_lv["rows"]) == ROWS, f"Seviye {_n + 1}: {len(_lv['rows'])} satır"
    for _i, _row in enumerate(_lv["rows"]):
        assert len(_row) == COLS, f"Seviye {_n + 1} satır {_i}: uzunluk {len(_row)} (olması gereken {COLS})"
    _all = "".join(_lv["rows"])
    for _c in "fwFD":
        assert _c in _all, f"Seviye {_n + 1}: '{_c}' yok"

# Renkler
BG = (22, 42, 26)
WALL = (118, 112, 66)
WALL_DARK = (28, 26, 12)
WALL_MID = (92, 88, 50)
LAVA = (235, 70, 20)
WATER = (40, 110, 200)
GOO = (80, 200, 40)
GOLD = (230, 200, 90)
FIRE_TXT = (255, 130, 105)
WATER_TXT = (140, 200, 255)


class Barrier:
    def __init__(self, rects, color, ctrl):
        self.full = rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0].copy()
        self.color = color
        self.ctrl = ctrl  # "button" | "lever"
        self.open = 0.0

    @property
    def rect(self):
        h = int(self.full.h * (1 - self.open))
        return pygame.Rect(self.full.x, self.full.y, self.full.w, h)

    def update(self, want_open, blockers):
        if want_open:
            self.open = min(1.0, self.open + 0.05)
        elif not any(self.full.colliderect(b) for b in blockers):
            self.open = max(0.0, self.open - 0.05)

    def draw(self, surf):
        r = self.rect
        if r.h <= 0:
            return
        pygame.draw.rect(surf, self.color, r)
        pygame.draw.rect(surf, (255, 255, 255), r, 2)
        for y in range(r.y + 6, r.bottom, 12):
            pygame.draw.line(surf, (0, 0, 0), (r.x + 4, y), (r.right - 5, y), 1)


class Box:
    def __init__(self, rect):
        self.rect = rect.copy()
        self.vy = 0.0

    def push(self, dx, game):
        new = self.rect.move(dx, 0)
        if new.collidelist(game.solid_rects()) != -1:
            return False
        for b in game.boxes:
            if b is not self and new.colliderect(b.rect):
                return False
        self.rect = new
        return True

    def update(self, game):
        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        dy = max(1, int(self.vy))
        new = self.rect.move(0, dy)
        blocked = new.collidelist(game.solid_rects()) != -1
        if not blocked:
            blocked = any(new.colliderect(p.rect) for p in game.players) or \
                any(b is not self and new.colliderect(b.rect) for b in game.boxes)
        if blocked:
            self.vy = 0
        else:
            self.rect = new

    def draw(self, surf):
        r = self.rect
        pygame.draw.rect(surf, (170, 170, 175), r)
        pygame.draw.rect(surf, (235, 190, 40), r, 4)
        pygame.draw.line(surf, (120, 120, 125), r.topleft, r.bottomright, 2)
        pygame.draw.line(surf, (120, 120, 125), r.topright, r.bottomleft, 2)


class Player:
    def __init__(self, name, element, spawn, keys):
        self.name = name
        self.element = element  # "fire" | "water"
        self.spawn = spawn
        self.set_keys(keys)
        self.rect = pygame.Rect(spawn[0] + 6, spawn[1] + 4, 28, 36)
        self.vy = 0.0
        self.on_ground = False
        self.facing = 1
        self.gems = 0

    def set_keys(self, keys):
        self.k_left, self.k_right, self.k_up, self.k_down = keys

    def move_x(self, dx, game):
        if dx == 0:
            return
        self.rect.x += dx
        for r in game.solid_rects():
            if self.rect.colliderect(r):
                if dx > 0:
                    self.rect.right = r.left
                else:
                    self.rect.left = r.right
        for b in game.boxes:
            if self.rect.colliderect(b.rect):
                b.push(dx, game)
                if self.rect.colliderect(b.rect):
                    if dx > 0:
                        self.rect.right = b.rect.left
                    else:
                        self.rect.left = b.rect.right

    def move_y(self, dy, game):
        self.on_ground = False
        self.rect.y += dy
        for r in game.solid_rects() + [b.rect for b in game.boxes]:
            if self.rect.colliderect(r):
                if dy > 0:
                    self.rect.bottom = r.top
                    self.on_ground = True
                else:
                    self.rect.top = r.bottom
                self.vy = 0

    def update(self, keys, game):
        left, right, up = keys[self.k_left], keys[self.k_right], keys[self.k_up]
        dx = (int(bool(right)) - int(bool(left))) * MOVE_SPEED
        if dx:
            self.facing = 1 if dx > 0 else -1
        if up and self.on_ground:
            self.vy = JUMP_SPEED
            self.on_ground = False
            game.sfx.play("jump")
        self.vy = min(self.vy + GRAVITY, MAX_FALL)
        dy = int(self.vy) if self.vy < 0 else max(1, int(self.vy))
        self.move_x(dx, game)
        self.move_y(dy, game)

    def draw(self, surf, t):
        r = self.rect
        cx = r.centerx
        if self.element == "fire":
            body, dark = (225, 50, 30), (150, 20, 10)
            flick = math.sin(t * 0.3) * 3
            pts = [(r.left + 2, r.top + 14), (r.left + 4, r.top - 2 + flick),
                   (r.left + 10, r.top + 6), (cx, r.top - 12 - flick),
                   (r.right - 10, r.top + 6), (r.right - 4, r.top - 2 + flick),
                   (r.right - 2, r.top + 14)]
            pygame.draw.polygon(surf, body, pts)
            pygame.draw.polygon(surf, (255, 190, 40),
                                [(cx - 5, r.top + 12), (cx, r.top - 2), (cx + 5, r.top + 12)])
            pygame.draw.rect(surf, body, (r.left + 3, r.top + 12, r.w - 6, r.h - 12), border_radius=5)
            pygame.draw.rect(surf, dark, (r.left + 3, r.top + 12, r.w - 6, r.h - 12), 2, border_radius=5)
        else:
            body, dark = (60, 150, 235), (20, 70, 150)
            pygame.draw.ellipse(surf, dark, (r.left, r.top - 6, r.w, 26))
            pygame.draw.circle(surf, dark, (r.left + 2, r.top + 8), 6)
            pygame.draw.circle(surf, dark, (r.right - 2, r.top + 8), 6)
            pygame.draw.rect(surf, body, (r.left + 3, r.top + 8, r.w - 6, r.h - 8), border_radius=6)
            pygame.draw.rect(surf, dark, (r.left + 3, r.top + 8, r.w - 6, r.h - 8), 2, border_radius=6)
            pygame.draw.ellipse(surf, (170, 220, 255), (r.left + 5, r.top + 4, r.w - 10, 16))
        ex = 4 * self.facing
        for off in (-6, 6):
            pygame.draw.circle(surf, (255, 255, 255), (cx + off, r.top + 14), 4)
            pygame.draw.circle(surf, (0, 0, 0), (cx + off + ex // 2, r.top + 14), 2)


class Game:
    def __init__(self, settings, sfx, level=0):
        self.settings = settings
        self.sfx = sfx
        self.font = pygame.font.Font(None, 28)
        self.small = pygame.font.Font(None, 24)
        self.big = pygame.font.Font(None, 64)
        self.timer_font = pygame.font.Font(None, 48)
        self.level_index = 0
        self.load(level)

    # --- seviye yükleme ----------------------------------------------------
    def load(self, index):
        self.level_index = index
        lv = LEVELS[index]
        self.level_name = lv["name"]
        self.raw_hints = lv["hints"]
        self.walls, self.hazards, self.gem_defs = [], [], []
        self.buttons, self.box_defs, self.levers = [], [], []
        self.fire_door = self.water_door = None
        self.fire_spawn = self.water_spawn = (0, 0)
        groups = {"1": [], "2": []}
        for r, row in enumerate(lv["rows"]):
            for c, ch in enumerate(row):
                x, y = c * TILE, r * TILE
                rect = pygame.Rect(x, y, TILE, TILE)
                if ch == "#":
                    self.walls.append(rect)
                elif ch in "LWG":
                    self.hazards.append((rect, ch))
                elif ch in "RB":
                    self.gem_defs.append((pygame.Rect(x + 8, y + 8, 24, 24), ch))
                elif ch == "F":
                    self.fire_door = pygame.Rect(x, y - TILE, TILE, TILE * 2)
                elif ch == "D":
                    self.water_door = pygame.Rect(x, y - TILE, TILE, TILE * 2)
                elif ch == "f":
                    self.fire_spawn = (x, y)
                elif ch == "w":
                    self.water_spawn = (x, y)
                elif ch == "X":
                    self.box_defs.append(rect)
                elif ch == "P":
                    self.buttons.append(pygame.Rect(x + 4, y + TILE - 10, TILE - 8, 10))
                elif ch == "V":
                    self.levers.append(rect)
                elif ch in groups:
                    groups[ch].append(rect)
        self.barrier_defs = []
        if groups["1"]:
            self.barrier_defs.append((groups["1"], (170, 70, 210), "button"))
        if groups["2"]:
            self.barrier_defs.append((groups["2"], (215, 190, 50), "lever"))
        self.make_background()
        self.reset()

    def reset(self):
        s = self.settings
        self.players = [
            Player("Ateş", "fire", self.fire_spawn, s.keys_for("fire")),
            Player("Su", "water", self.water_spawn, s.keys_for("water")),
        ]
        self.boxes = [Box(r) for r in self.box_defs]
        self.gems = [[r.copy(), k, True] for r, k in self.gem_defs]
        self.barriers = [Barrier(rs, col, ctrl) for rs, col, ctrl in self.barrier_defs]
        self.lever_on = False
        self.was_pressed = False
        self.last_sec = None
        self.state = "play"
        self.title = ""
        self.message = ""
        self.frames = 0
        self.total_frames = max(10, s.time_limit) * FPS
        self.time_left = self.total_frames

    def apply_keys(self):
        """Ayarlar değişince çalışan oyunun tuşlarını günceller (seviye sıfırlanmaz)."""
        for p in self.players:
            p.set_keys(self.settings.keys_for(p.element))

    def next_level(self):
        self.load((self.level_index + 1) % len(LEVELS))

    # --- yardımcılar -------------------------------------------------------
    def solid_rects(self):
        return self.walls + [b.rect for b in self.barriers if b.rect.h > 0]

    def deadly(self, p):
        """Oyuncu ölümcül bir sıvıya değiyorsa sıvı türünü döndürür."""
        for rect, kind in self.hazards:
            hr = pygame.Rect(rect.x + 4, rect.y + 10, rect.w - 8, rect.h - 10)
            if p.rect.colliderect(hr):
                if kind == "G" or (kind == "L" and p.element == "water") or \
                        (kind == "W" and p.element == "fire"):
                    return kind
        return None

    def hint_text(self, t):
        s = self.settings
        if t == "@FIRE":
            k = [key_name(x) for x in s.keys_for("fire")]
            return f"Ateş ({player_name(s.player_of('fire'))}):  {k[0]}  /  {k[2]}  /  {k[1]}"
        if t == "@WATER":
            k = [key_name(x) for x in s.keys_for("water")]
            return f"Su ({player_name(s.player_of('water'))}):  {k[0]}  /  {k[2]}  /  {k[1]}"
        return t

    def make_background(self):
        rnd = random.Random(7)
        bg = pygame.Surface((WIDTH, HEIGHT))
        bg.fill(BG)
        for y in range(0, HEIGHT, 20):
            for x in range((y // 20 % 2) * 20, WIDTH, 40):
                pygame.draw.rect(bg, (26, 50, 30), (x, y, 40, 20), 1)
        wallset = {(r.x // TILE, r.y // TILE) for r in self.walls}
        for r in self.walls:
            pygame.draw.rect(bg, WALL, r)
            pygame.draw.line(bg, WALL_MID, (r.x, r.y + 20), (r.right, r.y + 20), 2)
            off = 20 if (r.y // TILE) % 2 else 0
            pygame.draw.line(bg, WALL_MID, (r.x + off, r.y), (r.x + off, r.y + 20), 2)
            pygame.draw.line(bg, WALL_MID, (r.x + 20 - off, r.y + 20), (r.x + 20 - off, r.bottom), 2)
            c, ro = r.x // TILE, r.y // TILE
            for dc, dr, a, b in ((0, -1, r.topleft, r.topright), (0, 1, r.bottomleft, r.bottomright),
                                 (-1, 0, r.topleft, r.bottomleft), (1, 0, r.topright, r.bottomright)):
                if (c + dc, ro + dr) not in wallset:
                    pygame.draw.line(bg, WALL_DARK, a, b, 4)
            if (c, ro - 1) not in wallset and rnd.random() < 0.35:
                gx = r.x + rnd.randint(6, 30)
                pygame.draw.line(bg, (40, 140, 40), (gx, r.y), (gx - 3, r.y - 9), 3)
                pygame.draw.line(bg, (40, 140, 40), (gx, r.y), (gx + 4, r.y - 8), 3)
        self.bg = bg

    # --- güncelleme --------------------------------------------------------
    def kill(self, title, message):
        self.state = "dead"
        self.title = title
        self.message = message
        self.sfx.play("dead")

    def update(self, keys):
        if self.state != "play":
            return
        self.frames += 1
        self.time_left -= 1
        for p in self.players:
            p.update(keys, self)
        for b in self.boxes:
            b.update(self)

        pressers = [p.rect for p in self.players] + [b.rect for b in self.boxes]
        pressed = any(btn.colliderect(r) for btn in self.buttons for r in pressers)
        if pressed != self.was_pressed:
            self.sfx.play("button_on" if pressed else "button_off")
            self.was_pressed = pressed
        for br in self.barriers:
            br.update(pressed if br.ctrl == "button" else self.lever_on, pressers)

        fire, water = self.players
        for g in self.gems:
            if not g[2]:
                continue
            for p in self.players:
                if p.rect.colliderect(g[0]) and (
                        (g[1] == "R" and p.element == "fire") or (g[1] == "B" and p.element == "water")):
                    g[2] = False
                    p.gems += 1
                    self.sfx.play("gem")

        for p in self.players:
            kind = self.deadly(p)
            if kind and self.state == "play":
                what = {"G": "yeşil çamura düştü!", "L": "lava düştü!", "W": "suya düştü!"}[kind]
                self.kill("Öldün!", f"{p.name} {what}")
            elif p.rect.y > HEIGHT and self.state == "play":
                self.kill("Öldün!", "Haritanın dışına düştün!")

        if self.state == "play" and self.fire_door.collidepoint(fire.rect.center) \
                and self.water_door.collidepoint(water.rect.center):
            self.state = "win"
            self.sfx.play("win")
            return

        secs = math.ceil(self.time_left / FPS)
        if self.state == "play" and secs <= 10 and secs != self.last_sec and self.time_left > 0:
            self.sfx.play("tick")
        self.last_sec = secs

        if self.state == "play" and self.time_left <= 0:
            self.time_left = 0
            self.kill("Süre doldu!", "Zaman bitti, tekrar dene.")

    def pull_lever(self, player):
        if any(player.rect.colliderect(lv.inflate(30, 10)) for lv in self.levers):
            self.lever_on = not self.lever_on
            self.sfx.play("lever")

    # --- çizim -------------------------------------------------------------
    def draw_liquid(self, surf, rect, kind):
        col = {"L": LAVA, "W": WATER, "G": GOO}[kind]
        light = {"L": (255, 170, 50), "W": (120, 190, 255), "G": (170, 255, 110)}[kind]
        pygame.draw.rect(surf, col, rect)
        t = self.frames * 0.12
        pts = [(rect.x + i, rect.y + 4 + math.sin(t + (rect.x + i) * 0.25) * 2.5)
               for i in range(0, rect.w + 1, 4)]
        pygame.draw.lines(surf, light, False, pts, 3)

    def draw_door(self, surf, rect, fire):
        col = (200, 60, 50) if fire else (60, 130, 220)
        pygame.draw.rect(surf, (88, 82, 55), rect.inflate(6, 4))
        pygame.draw.rect(surf, WALL_DARK, rect.inflate(6, 4), 3)
        pygame.draw.rect(surf, (60, 58, 40), rect)
        c = rect.center
        pygame.draw.circle(surf, col, (c[0], c[1] - 4), 8, 2)
        if fire:
            pygame.draw.line(surf, col, (c[0] + 5, c[1] - 10), (c[0] + 12, c[1] - 17), 2)
            pygame.draw.line(surf, col, (c[0] + 12, c[1] - 17), (c[0] + 6, c[1] - 17), 2)
            pygame.draw.line(surf, col, (c[0] + 12, c[1] - 17), (c[0] + 12, c[1] - 11), 2)
        else:
            pygame.draw.line(surf, col, (c[0], c[1] + 4), (c[0], c[1] + 16), 2)
            pygame.draw.line(surf, col, (c[0] - 5, c[1] + 10), (c[0] + 5, c[1] + 10), 2)

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        for text, x, y in self.raw_hints:
            surf.blit(self.font.render(self.hint_text(text), True, GOLD), (x, y))
        for rect, kind in self.hazards:
            self.draw_liquid(surf, rect, kind)
        for btn in self.buttons:
            pressed = any(btn.colliderect(r) for r in
                          [p.rect for p in self.players] + [b.rect for b in self.boxes])
            h = 4 if pressed else 10
            pygame.draw.rect(surf, (230, 150, 40), (btn.x - 2, btn.bottom - h, btn.w + 4, h), border_radius=3)
            pygame.draw.rect(surf, (190, 70, 230), (btn.x + 6, btn.bottom - h, btn.w - 12, max(2, h - 4)))
        for lv in self.levers:
            lx, ly = lv.centerx, lv.bottom
            pygame.draw.rect(surf, (225, 190, 60), (lx - 14, ly - 8, 28, 8), border_radius=3)
            tip = (lx + (16 if self.lever_on else -16), ly - 26)
            pygame.draw.line(surf, (200, 200, 190), (lx, ly - 8), tip, 4)
            pygame.draw.circle(surf, (235, 200, 60), tip, 6)
        self.draw_door(surf, self.fire_door, True)
        self.draw_door(surf, self.water_door, False)
        for r, kind, alive in self.gems:
            if not alive:
                continue
            bob = math.sin(self.frames * 0.08 + r.x) * 3
            cx, cy = r.centerx, r.centery + bob
            col = (230, 40, 50) if kind == "R" else (70, 175, 255)
            hi = (255, 150, 150) if kind == "R" else (190, 235, 255)
            pts = [(cx, cy - 13), (cx + 12, cy - 4), (cx, cy + 13), (cx - 12, cy - 4)]
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, hi, [(cx, cy - 13), (cx + 4, cy - 4), (cx, cy - 2), (cx - 5, cy - 5)])
            pygame.draw.polygon(surf, (0, 0, 0), pts, 2)
        for b in self.boxes:
            b.draw(surf)
        for br in self.barriers:
            br.draw(surf)
        for p in self.players:
            p.draw(surf, self.frames)
        self.draw_hud(surf)

    def draw_hud(self, surf):
        secs = math.ceil(self.time_left / FPS)
        low = secs <= 10 and self.state == "play"
        flash = low and (self.frames // 15) % 2 == 0
        tcol = (255, 80, 70) if low else GOLD
        txt = self.timer_font.render(f"{secs // 60:02d}:{secs % 60:02d}", True, tcol)
        box = pygame.Rect(0, 0, 130, 44)
        box.midtop = (WIDTH // 2, 0)
        pygame.draw.rect(surf, (60, 15, 15) if flash else (20, 30, 20), box,
                         border_bottom_left_radius=14, border_bottom_right_radius=14)
        pygame.draw.rect(surf, (230, 70, 60) if low else (80, 100, 60), box, 3,
                         border_bottom_left_radius=14, border_bottom_right_radius=14)
        surf.blit(txt, txt.get_rect(center=box.center))

        total_r = sum(1 for g in self.gems if g[1] == "R")
        total_b = sum(1 for g in self.gems if g[1] == "B")
        f, w = self.players
        surf.blit(self.font.render(f"Ateş: {f.gems}/{total_r}", True, FIRE_TXT), (50, 6))
        surf.blit(self.font.render(f"Su: {w.gems}/{total_b}", True, WATER_TXT), (50, 28))
        lvl = self.font.render(f"Seviye {self.level_index + 1}/{len(LEVELS)}: {self.level_name}", True, GOLD)
        surf.blit(lvl, lvl.get_rect(topright=(WIDTH - 104, 6)))
        help_img = self.small.render("R: yeniden  1-5: seviye  ESC: menü  F1: ayar  M: ses", True, (160, 160, 120))
        surf.blit(help_img, help_img.get_rect(topright=(WIDTH - 104, 30)))

        if self.state != "play":
            ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 150))
            surf.blit(ov, (0, 0))
            last = self.level_index == len(LEVELS) - 1
            if self.state == "win":
                title = "OYUN BİTTİ! Tebrikler!" if last else "Seviye tamamlandı!"
                t1 = self.big.render(title, True, (120, 255, 120))
                used = (self.total_frames - self.time_left) // FPS
                t2 = self.font.render(f"Kalan süre: {secs // 60:02d}:{secs % 60:02d}   "
                                      f"(geçen: {used // 60:02d}:{used % 60:02d})   "
                                      f"Elmas: {f.gems + w.gems}/{total_r + total_b}", True, (255, 255, 255))
                again = "ENTER: baştan başla   R: bu seviyeyi tekrarla" if last else \
                    "ENTER: sonraki seviye   R: tekrarla"
                t3 = self.font.render(again, True, GOLD)
            else:
                t1 = self.big.render(self.title or "Öldün!", True, (255, 90, 80))
                t2 = self.font.render(self.message, True, (255, 255, 255))
                t3 = self.font.render("Yeniden başlamak için R tuşuna bas", True, GOLD)
            surf.blit(t1, t1.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50)))
            surf.blit(t2, t2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 5)))
            surf.blit(t3, t3.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 45)))


# ---------------------------------------------------------------------------
# Uygulama: menü + ayarlar + oyun, tam ekran ölçekleme
# ---------------------------------------------------------------------------
class App:
    def __init__(self):
        if sys.platform == "win32":
            try:  # Windows ekran ölçeklemesi tam ekranı küçültmesin
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        try:
            pygame.mixer.pre_init(22050, -16, 1, 512)
        except Exception:
            pass
        pygame.init()
        pygame.display.set_caption("Ateş ve Su")
        info = pygame.display.Info()
        self.win_scale = min(1.0, info.current_w * 0.92 / WIDTH, info.current_h * 0.86 / HEIGHT)
        self.settings = Settings()
        self.sfx = Sfx(self.settings)
        self.sfx.sync_music()
        self.apply_display()
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.f_title = pygame.font.Font(None, 104)
        self.f_head = pygame.font.Font(None, 60)
        self.f_menu = pygame.font.Font(None, 46)
        self.f_row = pygame.font.Font(None, 28)
        self.f_small = pygame.font.Font(None, 24)
        self.game = Game(self.settings, self.sfx, 0)
        self.mode = "menu"          # menu | settings | game
        self.in_progress = False
        self.menu_sel = 0
        self.menu_level = 0
        self.set_sel = 0
        self.capture = None         # (oyuncu, tuş sırası) -> yeni tuş bekleniyor
        self.notice = ""
        self.settings_from = "menu"
        self._fill = None
        self.gear_rect = pygame.Rect(0, 0, 0, 0)
        self.close_rect = pygame.Rect(0, 0, 0, 0)

    # --- ekran -------------------------------------------------------------
    def apply_display(self):
        if self.settings.fullscreen:
            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            pygame.mouse.set_visible(True)
        else:
            size = (int(WIDTH * self.win_scale), int(HEIGHT * self.win_scale))
            pygame.display.set_mode(size, pygame.RESIZABLE)
            pygame.mouse.set_visible(True)

    def toggle_fullscreen(self):
        self.settings.fullscreen = not self.settings.fullscreen
        self.apply_display()
        self.settings.save()

    def toggle_sound(self):
        s = self.settings
        on = not (s.sound_on or s.music_on)
        s.sound_on = on
        s.music_on = on
        self.sfx.sync_music()
        s.save()

    def fill_surface(self, sw, sh):
        """Oran korunurken kenarlarda kalan boşluğu doldurur (yalnızca 'oranı koru' modunda)."""
        if self._fill and self._fill[0] == (sw, sh):
            return self._fill[1]
        f = pygame.Surface((sw, sh))
        f.fill((12, 20, 14))
        self._fill = ((sw, sh), f)
        return f

    def present(self):
        screen = pygame.display.get_surface()
        sw, sh = screen.get_size()
        if self.settings.stretch:
            # ekranı tamamen doldur
            if (sw, sh) == (WIDTH, HEIGHT):
                screen.blit(self.canvas, (0, 0))
            else:
                pygame.transform.smoothscale(self.canvas, (sw, sh), screen)
        else:
            scale = min(sw / WIDTH, sh / HEIGHT)
            size = (max(1, int(WIDTH * scale)), max(1, int(HEIGHT * scale)))
            img = self.canvas if size == (WIDTH, HEIGHT) else pygame.transform.smoothscale(self.canvas, size)
            if size[0] < sw or size[1] < sh:
                screen.blit(self.fill_surface(sw, sh), (0, 0))
            screen.blit(img, ((sw - size[0]) // 2, (sh - size[1]) // 2))
        self.draw_gear(screen, sw)
        self.draw_close(screen, sw)
        pygame.display.flip()

    def draw_gear(self, screen, sw):
        self.gear_rect = pygame.Rect(sw - 96, 8, 40, 40)
        hover = self.gear_rect.collidepoint(pygame.mouse.get_pos())
        col = GOLD if (hover or self.mode == "settings") else (205, 205, 190)
        pygame.draw.rect(screen, (20, 30, 20), self.gear_rect, border_radius=10)
        pygame.draw.rect(screen, (80, 100, 60), self.gear_rect, 2, border_radius=10)
        cx, cy = self.gear_rect.center
        for k in range(8):
            a = k * math.pi / 4
            pygame.draw.line(screen, col, (cx + math.cos(a) * 8, cy + math.sin(a) * 8),
                             (cx + math.cos(a) * 15, cy + math.sin(a) * 15), 5)
        pygame.draw.circle(screen, col, (cx, cy), 11)
        pygame.draw.circle(screen, (20, 30, 20), (cx, cy), 5)

    def draw_close(self, screen, sw):
        self.close_rect = pygame.Rect(sw - 48, 8, 40, 40)
        hover = self.close_rect.collidepoint(pygame.mouse.get_pos())
        bg = (170, 40, 35) if hover else (20, 30, 20)
        col = (255, 255, 255) if hover else (205, 205, 190)
        pygame.draw.rect(screen, bg, self.close_rect, border_radius=10)
        pygame.draw.rect(screen, (230, 80, 70) if hover else (80, 100, 60), self.close_rect, 2, border_radius=10)
        x0, y0, x1, y1 = self.close_rect.x + 12, self.close_rect.y + 12, self.close_rect.right - 12, self.close_rect.bottom - 12
        pygame.draw.line(screen, col, (x0, y0), (x1, y1), 4)
        pygame.draw.line(screen, col, (x0, y1), (x1, y0), 4)

    def open_settings(self):
        if self.capture:
            return
        if self.mode == "settings":
            self.leave_settings()
            return
        self.settings_from = "game" if self.mode == "game" else "menu"
        self.mode = "settings"
        self.set_sel = 0
        self.notice = ""

    # --- yardımcı çizim ----------------------------------------------------
    def text(self, font, s, color, **pos):
        img = font.render(s, True, color)
        r = img.get_rect(**pos)
        self.canvas.blit(img, r)
        return r

    def dim(self, alpha):
        ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, alpha))
        self.canvas.blit(ov, (0, 0))

    # --- ana menü ----------------------------------------------------------
    def menu_items(self):
        items = []
        if self.in_progress:
            items.append(("resume", "Devam Et"))
        items.append(("start", "Başla"))
        items.append(("level", f"Seviye:   {self.menu_level + 1}. {LEVELS[self.menu_level]['name']}"))
        items.append(("settings", "Ayarlar"))
        items.append(("quit", "Çıkış"))
        return items

    def enter_menu(self):
        self.mode = "menu"
        self.menu_sel = 0
        self.menu_level = self.game.level_index

    def draw_menu(self):
        self.game.draw(self.canvas)
        self.dim(190)
        self.text(self.f_title, "ATEŞ VE SU", (255, 170, 60), center=(WIDTH // 2, 120))
        self.text(self.f_row, "Ateş  &  Su", (230, 230, 200), center=(WIDTH // 2, 185))
        y = 270
        for i, (kind, label) in enumerate(self.menu_items()):
            sel = i == self.menu_sel
            if kind == "level":
                label = "<   " + label.replace("Seviye:   ", "Seviye ") + "   >"
            r = self.text(self.f_menu, label, GOLD if sel else (200, 200, 190), center=(WIDTH // 2, y))
            if sel:
                pygame.draw.rect(self.canvas, GOLD, r.inflate(48, 14), 2, border_radius=10)
            y += 66
        s = self.settings
        fk = [key_name(k) for k in s.keys_for("fire")]
        wk = [key_name(k) for k in s.keys_for("water")]
        self.text(self.f_small, f"Ateş: {fk[0]} / {fk[2]} / {fk[1]}  (kol: {fk[3]})", FIRE_TXT,
                  center=(WIDTH // 2, 600))
        self.text(self.f_small, f"Su: {wk[0]} / {wk[2]} / {wk[1]}  (kol: {wk[3]})", WATER_TXT,
                  center=(WIDTH // 2, 628))
        self.text(self.f_small, f"Seviye süresi: {s.time_limit} sn", (200, 200, 170), center=(WIDTH // 2, 656))
        self.text(self.f_small, "YUKARI/AŞAĞI: seç   ENTER: onayla   F11: tam ekran   F1: ayar   M: ses",
                  (150, 150, 120), center=(WIDTH // 2, 695))

    def menu_key(self, key):
        items = self.menu_items()
        n = len(items)
        self.menu_sel = min(self.menu_sel, n - 1)
        kind = items[self.menu_sel][0]
        if key in (pygame.K_UP, pygame.K_w):
            self.menu_sel = (self.menu_sel - 1) % n
            self.sfx.play("menu")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_sel = (self.menu_sel + 1) % n
            self.sfx.play("menu")
        elif key in (pygame.K_LEFT, pygame.K_a) and kind == "level":
            self.menu_level = (self.menu_level - 1) % len(LEVELS)
            self.sfx.play("menu")
        elif key in (pygame.K_RIGHT, pygame.K_d) and kind == "level":
            self.menu_level = (self.menu_level + 1) % len(LEVELS)
            self.sfx.play("menu")
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.sfx.play("menu")
            if kind == "resume":
                self.mode = "game"
            elif kind == "start":
                self.game.load(self.menu_level)
                self.in_progress = True
                self.mode = "game"
            elif kind == "level":
                self.menu_level = (self.menu_level + 1) % len(LEVELS)
            elif kind == "settings":
                self.open_settings()
            elif kind == "quit":
                self.quit()
        elif key == pygame.K_ESCAPE:
            if self.in_progress:
                self.mode = "game"
            else:
                self.quit()

    # --- ayarlar -----------------------------------------------------------
    def settings_rows(self):
        s = self.settings
        rows = [("fireplayer", "Ateş'i kim oynuyor?", f"<   {player_name(s.fire_player)}   >", GOLD)]
        for pk in ("P1", "P2"):
            el = s.element_of(pk)
            who = "Ateş" if el == "fire" else "Su"
            col = FIRE_TXT if el == "fire" else WATER_TXT
            for i, lab in enumerate(KEY_LABELS):
                rows.append((("key", pk, i), f"{player_name(pk)} ({who})  -  {lab}",
                             key_name(s.keys[pk][i]), col))
        rows.append(("time", "Seviye süresi (geriye doğru)", f"<   {s.time_limit} sn   >", GOLD))
        rows.append(("full", "Tam ekran", "<   AÇIK   >" if s.fullscreen else "<   KAPALI   >", GOLD))
        rows.append(("fit", "Görüntü", "<   ESNET (tam doldur)   >" if s.stretch else "<   ORANI KORU   >", GOLD))
        rows.append(("sound", "Ses efektleri", "<   AÇIK   >" if s.sound_on else "<   KAPALI   >", GOLD))
        rows.append(("music", "Müzik", "<   AÇIK   >" if s.music_on else "<   KAPALI   >", GOLD))
        rows.append(("reset", "Varsayılan ayarlara dön", "", (230, 230, 200)))
        rows.append(("back", "Geri", "", (230, 230, 200)))
        return rows

    def draw_settings(self):
        c = self.canvas
        c.blit(self.game.bg, (0, 0))
        self.dim(205)
        s = self.settings
        self.text(self.f_head, "AYARLAR", GOLD, center=(WIDTH // 2, 36))
        other = "P2" if s.fire_player == "P1" else "P1"
        self.text(self.f_small,
                  f"{player_name(s.fire_player)} = Ateş (kırmızı)        {player_name(other)} = Su (mavi)",
                  (230, 230, 200), center=(WIDTH // 2, 72))
        y = 96
        for i, (kind, label, value, col) in enumerate(self.settings_rows()):
            sel = i == self.set_sel
            rect = pygame.Rect(80, y, WIDTH - 160, 31)
            if sel:
                pygame.draw.rect(c, (60, 70, 40), rect, border_radius=8)
                pygame.draw.rect(c, GOLD, rect, 2, border_radius=8)
            self.text(self.f_row, label, col, midleft=(rect.x + 16, rect.centery))
            if sel and self.capture and isinstance(kind, tuple):
                value = "Bir tuşa bas..."
            self.text(self.f_row, value, GOLD if sel else (225, 225, 205), midright=(rect.right - 16, rect.centery))
            y += 34
        if self.notice:
            self.text(self.f_small, self.notice, (255, 220, 120), center=(WIDTH // 2, 660))
        self.text(self.f_small, "YUKARI/AŞAĞI: seç    SOL/SAĞ: değiştir    ENTER: tuş ata / onayla    ESC: geri",
                  (150, 150, 120), center=(WIDTH // 2, 695))

    def assign_key(self, pk, i, key):
        s = self.settings
        old = s.keys[pk][i]
        swapped = None
        for ok in s.keys:
            for j, k in enumerate(s.keys[ok]):
                if k == key and (ok, j) != (pk, i):
                    s.keys[ok][j] = old
                    swapped = (ok, j)
        s.keys[pk][i] = key
        self.notice = f"{key_name(key)} atandı."
        if swapped:
            self.notice += f" ({player_name(swapped[0])} - {KEY_LABELS[swapped[1]]} ile yer değiştirdi)"

    def leave_settings(self):
        self.settings.save()
        self.game.apply_keys()
        self.capture = None
        if self.settings_from == "game":
            self.mode = "game"
            return
        self.mode = "menu"
        self.menu_sel = 0
        self.menu_level = self.game.level_index
        for i, (k, _) in enumerate(self.menu_items()):
            if k == "settings":
                self.menu_sel = i

    def settings_key(self, key):
        s = self.settings
        if self.capture:
            pk, i = self.capture
            if key == pygame.K_ESCAPE:
                self.capture = None
                self.notice = "İptal edildi."
            elif key in RESERVED_KEYS:
                self.notice = f"{key_name(key)} oyunda kullanılıyor, başka bir tuş seç."
            else:
                self.assign_key(pk, i, key)
                self.capture = None
                s.save()
            return
        rows = self.settings_rows()
        n = len(rows)
        self.set_sel = min(self.set_sel, n - 1)
        kind = rows[self.set_sel][0]
        left = key in (pygame.K_LEFT, pygame.K_a)
        right = key in (pygame.K_RIGHT, pygame.K_d)
        enter = key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
        if key == pygame.K_ESCAPE:
            self.leave_settings()
        elif key in (pygame.K_UP, pygame.K_w):
            self.set_sel = (self.set_sel - 1) % n
            self.notice = ""
            self.sfx.play("menu")
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.set_sel = (self.set_sel + 1) % n
            self.notice = ""
            self.sfx.play("menu")
        elif kind == "fireplayer" and (left or right or enter):
            s.fire_player = "P2" if s.fire_player == "P1" else "P1"
            self.notice = "Karakterler değişti: tuşlar yerine göre güncellendi."
            s.save()
        elif isinstance(kind, tuple) and enter:
            self.capture = (kind[1], kind[2])
            self.notice = f"'{KEY_LABELS[kind[2]]}' için yeni tuşa bas  (ESC: iptal)"
        elif kind == "time" and (left or right or enter):
            if left:
                s.time_limit = max(30, s.time_limit - 10)
            else:
                s.time_limit = s.time_limit + 10 if s.time_limit < 180 else 30
            self.notice = "Yeni süre seviye yeniden başlayınca geçerli olur."
            s.save()
        elif kind == "full" and (left or right or enter):
            self.toggle_fullscreen()
        elif kind == "fit" and (left or right or enter):
            s.stretch = not s.stretch
            s.save()
        elif kind == "sound" and (left or right or enter):
            s.sound_on = not s.sound_on
            self.sfx.play("gem")
            s.save()
        elif kind == "music" and (left or right or enter):
            s.music_on = not s.music_on
            self.sfx.sync_music()
            s.save()
        elif kind == "reset" and enter:
            full = s.fullscreen
            s.set_defaults()
            s.fullscreen = full
            s.save()
            self.sfx.sync_music()
            self.notice = "Varsayılan ayarlar yüklendi."
        elif kind == "back" and enter:
            self.leave_settings()

    # --- oyun --------------------------------------------------------------
    def game_key(self, key):
        g = self.game
        if key == pygame.K_ESCAPE:
            self.enter_menu()
            return
        if key == pygame.K_r:
            g.reset()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER) and g.state == "win":
            g.next_level()
        elif pygame.K_1 <= key <= pygame.K_9 and key - pygame.K_1 < len(LEVELS):
            g.load(key - pygame.K_1)
        elif g.state == "play":
            for p in g.players:
                if key == p.k_down:
                    g.pull_lever(p)

    # --- döngü -------------------------------------------------------------
    def quit(self):
        self.settings.save()
        pygame.quit()
        sys.exit()

    def run(self):
        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.quit()
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    if self.close_rect.collidepoint(e.pos):
                        self.quit()
                    elif self.gear_rect.collidepoint(e.pos):
                        self.open_settings()
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_F11:
                        self.toggle_fullscreen()
                    elif e.key == pygame.K_F1:
                        self.open_settings()
                    elif e.key == pygame.K_m and not self.capture:
                        self.toggle_sound()
                    elif self.mode == "menu":
                        self.menu_key(e.key)
                    elif self.mode == "settings":
                        self.settings_key(e.key)
                    else:
                        self.game_key(e.key)
            if self.mode == "game":
                self.game.update(pygame.key.get_pressed())
                self.game.draw(self.canvas)
            elif self.mode == "menu":
                self.draw_menu()
            else:
                self.draw_settings()
            self.sfx.sync_music()
            self.present()
            self.clock.tick(FPS)


def main():
    App().run()


if __name__ == "__main__":
    main()