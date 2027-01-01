#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CANDY MATCH ADVENTURE  -  Python + Pygame (tek dosya)

Calistirma:   pip install pygame      ->      python main.py

Ozellikler
 - Baslik ekrani, kivrimli seviye haritasi (30 seviye), kilitli/acik seviyeler
 - Yildiz sistemi (1-3 yildiz), jeton, ilerleme kaydi (candy_save.json)
 - 8x8 sekerli patlatma tahtasi, sekilli tahtalar, kaskad (zincir) patlamalari
 - Ozel sekerler: 4'lu eslesme = cizgili seker, 5'li eslesme = cikolata bombasi
 - Hedefler: puan + renk toplama; hamle siniri
 - Boosterlar: Cekic (3), Karistir (2), Ipucu
 - Tum gorseller Pygame ile cizilir (harici dosya gerekmez)

Kontroller: fare / dokunmatik  (sekeri surukle ya da iki komsu sekere tikla)
Harita: surukle, fare tekerlegi veya yukari/asagi ok tuslari
Cikis: sag ustteki kirmizi X (onay sorar); baslik ekraninda ESC
Tam ekran: acilista tam ekran; F11 ile pencere/tam ekran gecisi
Ses: sag ustteki hoparlor simgesi veya M tusu (ses/muzik ac-kapat)
"""
import pygame, sys, math, random, json, os

try:                                  # Windows'ta net goruntu icin (DPI olcekleme kapali)
    import ctypes
    ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass
pygame.init()
W, H = 540, 800                       # oyunun mantiksal cozunurlugu
FULL = True


def set_display(full):
    global FULL
    FULL = full
    try:
        if full:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode((900, 700), pygame.RESIZABLE)
    except Exception:
        return pygame.display.set_mode((900, 700), pygame.RESIZABLE)


set_display(True)
screen = pygame.Surface((W, H))       # oyun bu yuzeye cizilir, sonra ekrana oranli buyutulur
pygame.display.set_caption("Candy Match Adventure")
clock = pygame.time.Clock()

XBTN = pygame.Rect(0, 0, 0, 0)          # ekranin sag ustundeki cikis (X) butonu
CONFIRM = [False]                      # cikis onay penceresi acik mi
VIEW = [1.0, 0, 0]                    # olcek, x kaydirma, y kaydirma
_bg = None
_bgn = 0


def to_logical(p):
    return (int((p[0] - VIEW[1]) / VIEW[0]), int((p[1] - VIEW[2]) / VIEW[0]))


_real_get_pos = pygame.mouse.get_pos
pygame.mouse.get_pos = lambda: to_logical(_real_get_pos())


def conv_event(ev):
    if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        d = dict(ev.dict)
        d["pos"] = to_logical(ev.pos)
        if "rel" in d:
            d["rel"] = (d["rel"][0] / VIEW[0], d["rel"][1] / VIEW[0])
        return pygame.event.Event(ev.type, d)
    return ev


def present():
    """Oyunu ekrana oranli buyutur; yanlari oyunun bulanik hali ile doldurur (siyah bosluk kalmaz)."""
    global _bg, _bgn
    real = pygame.display.get_surface()
    RW, RH = real.get_size()
    sc = min(RW / W, RH / H)
    gw, gh = int(W * sc), int(H * sc)
    ox, oy = (RW - gw) // 2, (RH - gh) // 2
    VIEW[0], VIEW[1], VIEW[2] = sc, ox, oy
    if gw < RW - 1 or gh < RH - 1:
        # yanlar: sabit, koyu ve sakin gradyan (titreme/hareket yok, gozu yormaz)
        if _bg is None or _bg.get_size() != (RW, RH):
            _bg = vgrad(RW, RH, [(0, (46, 28, 78)), (1, (28, 16, 52))])
        real.blit(_bg, (0, 0))
    real.blit(pygame.transform.smoothscale(screen, (gw, gh)), (ox, oy))
    if FULL:
        XBTN.update(RW - 54, 10, 44, 44)
        hov = XBTN.collidepoint(_real_get_pos())
        cx, cy = XBTN.center
        pygame.draw.circle(real, (255, 255, 255), (cx, cy), 22)
        pygame.draw.circle(real, (255, 110, 120) if hov else (225, 60, 80), (cx, cy), 19)
        pygame.draw.line(real, (255, 255, 255), (cx - 8, cy - 8), (cx + 8, cy + 8), 4)
        pygame.draw.line(real, (255, 255, 255), (cx - 8, cy + 8), (cx + 8, cy - 8), 4)
    else:
        XBTN.update(0, 0, 0, 0)


def confirm_rects():
    return pygame.Rect(100, 410, 150, 58), pygame.Rect(290, 410, 150, 58)


def draw_confirm():
    arect((0, 0, W, H), (15, 0, 35, 190))
    panel = pygame.Rect(70, 290, W - 140, 220)
    rrect(screen, (120, 50, 120), panel.move(0, 8), 28)
    rrect(screen, (255, 240, 250), panel, 28)
    rrect(screen, (255, 150, 210), panel, 28, 6)
    text("Oyundan çıkılsın mı?", 30, (W // 2, 345), col=(255, 100, 160), ol=(255, 255, 255), ow=3)
    text("İlerlemen otomatik kaydedildi.", 20, (W // 2, 382), col=(120, 60, 160), ol=(255, 255, 255), ow=2)
    yes, no = confirm_rects()
    mpos = pygame.mouse.get_pos()
    jelly_button(yes, (225, 70, 90), "Evet", 28, yes.collidepoint(mpos))
    jelly_button(no, (80, 200, 100), "Hayır", 28, no.collidepoint(mpos))

NUM_LEVELS = 30
CS = 58                      # hucre boyutu
SP = 54                      # seker sprite boyutu
OX = (W - 8 * CS) // 2       # tahta sol
OY = 200                     # tahta ust

CANDY_COL = {0: (160, 80, 230), 1: (235, 45, 60), 2: (255, 215, 40),
             3: (50, 165, 250), 4: (255, 150, 30), 5: (80, 210, 90), -1: (150, 90, 50)}

# ----------------------------------------------------------------------------
#  YARDIMCILAR
# ----------------------------------------------------------------------------
def lerp(a, b, t): return a + (b - a) * t
def lerpc(c1, c2, t): return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))
def shade(col, f): return tuple(max(0, min(255, int(v * f))) for v in col[:3])
def clamp(v, a, b): return max(a, min(b, v))


def vgrad(w, h, stops):
    s = pygame.Surface((w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        col = stops[-1][1]
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                u = (t - stops[i][0]) / max(1e-6, stops[i + 1][0] - stops[i][0])
                col = lerpc(stops[i][1], stops[i + 1][1], u)
                break
        pygame.draw.line(s, col, (0, y), (w, y))
    return s


_fc, _tc = {}, {}
def get_font(sz):
    if sz not in _fc:
        _fc[sz] = pygame.font.SysFont("trebuchetms,comicsansms,arial,dejavusans", sz, bold=True)
    return _fc[sz]


def text_surf(s, sz, col, ol, ow):
    key = (s, sz, col, ol, ow)
    sf = _tc.get(key)
    if sf is None:
        if len(_tc) > 900:
            _tc.clear()
        f = get_font(sz)
        base = f.render(s, True, col)
        if ow > 0:
            o = f.render(s, True, ol)
            w, h = base.get_size()
            sf = pygame.Surface((w + 2 * ow, h + 2 * ow), pygame.SRCALPHA)
            for dx in range(-ow, ow + 1):
                for dy in range(-ow, ow + 1):
                    if dx or dy:
                        sf.blit(o, (ow + dx, ow + dy))
            sf.blit(base, (ow, ow))
        else:
            sf = base
        _tc[key] = sf
    return sf


def text(s, sz, pos, col=(255, 255, 255), ol=(90, 30, 110), ow=2, anchor="center", surf=None):
    sf = text_surf(str(s), sz, col, ol, ow)
    r = sf.get_rect(**{anchor: (int(pos[0]), int(pos[1]))})
    (surf or screen).blit(sf, r)
    return r


def rrect(surf, col, rect, rad=14, width=0):
    pygame.draw.rect(surf, col, rect, width, border_radius=rad)


def arect(rect, col, rad=0):
    r = pygame.Rect(rect)
    s = pygame.Surface(r.size, pygame.SRCALPHA)
    pygame.draw.rect(s, col, s.get_rect(), border_radius=rad)
    screen.blit(s, r.topleft)


def jelly_button(rect, col, label=None, size=26, hover=False, disabled=False):
    rect = pygame.Rect(rect)
    if disabled:
        col = (150, 150, 165)
    elif hover:
        col = tuple(min(255, v + 25) for v in col)
    rad = min(20, rect.h // 2)
    rrect(screen, shade(col, 0.55), rect.move(0, 5), rad)
    rrect(screen, col, rect, rad)
    arect((rect.x + 6, rect.y + 4, rect.w - 12, rect.h // 2 - 4), (255, 255, 255, 80), rad)
    rrect(screen, shade(col, 0.7), rect, rad, 2)
    if label:
        text(label, size, rect.center, ol=shade(col, 0.45), ow=2)
    return rect


def star_pts(cx, cy, r):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.46
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    return pts


def draw_star(surf, cx, cy, r, filled=True):
    pts = star_pts(cx, cy, r)
    if filled:
        pygame.draw.polygon(surf, (255, 214, 40), pts)
        pygame.draw.polygon(surf, (255, 245, 150), star_pts(cx, cy - r * 0.05, r * 0.6))
        pygame.draw.polygon(surf, (205, 120, 10), pts, max(2, int(r / 6)))
    else:
        pygame.draw.polygon(surf, (125, 105, 150), pts)
        pygame.draw.polygon(surf, (80, 60, 105), pts, max(2, int(r / 6)))


def draw_coin(surf, cx, cy, r=13):
    pygame.draw.circle(surf, (190, 120, 10), (cx, cy + 2), r)
    pygame.draw.circle(surf, (255, 205, 40), (cx, cy), r)
    pygame.draw.circle(surf, (255, 235, 120), (cx, cy), int(r * 0.68))
    pygame.draw.circle(surf, (230, 160, 20), (cx, cy), int(r * 0.68), 2)


def draw_check(surf, cx, cy, col=(70, 230, 100)):
    pygame.draw.lines(surf, (30, 90, 40), False, [(cx - 8, cy + 1), (cx - 2, cy + 8), (cx + 9, cy - 7)], 8)
    pygame.draw.lines(surf, col, False, [(cx - 8, cy), (cx - 2, cy + 7), (cx + 9, cy - 8)], 5)


def draw_lock(surf, cx, cy):
    pygame.draw.arc(surf, (90, 90, 110), (cx - 9, cy - 20, 18, 22), 0, math.pi, 4)
    pygame.draw.line(surf, (90, 90, 110), (cx - 9, cy - 9), (cx - 9, cy - 4), 4)
    pygame.draw.line(surf, (90, 90, 110), (cx + 8, cy - 9), (cx + 8, cy - 4), 4)
    rrect(surf, (120, 120, 140), (cx - 13, cy - 5, 26, 20), 5)
    rrect(surf, (70, 70, 90), (cx - 13, cy - 5, 26, 20), 5, 2)
    pygame.draw.circle(surf, (60, 60, 80), (cx, cy + 4), 3)


# ----------------------------------------------------------------------------
#  KAYIT
# ----------------------------------------------------------------------------
try:
    SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "candy_save.json")
except NameError:
    SAVE_FILE = "candy_save.json"


def load_save():
    d = {"unlocked": 1, "stars": {}, "coins": 0, "muted": False}
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            x = json.load(f)
        d["unlocked"] = clamp(int(x.get("unlocked", 1)), 1, NUM_LEVELS)
        d["stars"] = {str(k): int(v) for k, v in x.get("stars", {}).items()}
        d["coins"] = int(x.get("coins", 0))
        d["muted"] = bool(x.get("muted", False))
    except Exception:
        pass
    return d


DATA = load_save()


def save_game():
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(DATA, f)
    except Exception:
        pass


def total_stars():
    return sum(DATA["stars"].values())


# ----------------------------------------------------------------------------
#  SES (hepsi kodla uretilir, harici dosya yok)
# ----------------------------------------------------------------------------
import array
SND_OK = False
SFX = {}
MUSIC = None
MUSIC_CH = None
SR, CH = 22050, 1
try:
    pygame.mixer.quit()
    pygame.mixer.init(SR, -16, 1, 512)
    _info = pygame.mixer.get_init()
    if _info and _info[1] == -16:
        SR, _f, CH = _info
        pygame.mixer.set_reserved(1)
        SND_OK = True
except Exception:
    SND_OK = False


def _render(parts):
    buf = array.array("h")
    for f0, f1, dur, vol, kind in parts:
        n = int(SR * dur)
        ph = 0.0
        for i in range(n):
            u = i / n
            ph += 2 * math.pi * (f0 + (f1 - f0) * u) / SR
            if f0 == 0:
                w = 0.0
            elif kind == "sq":
                w = 0.5 if math.sin(ph) >= 0 else -0.5
            elif kind == "tri":
                w = math.asin(math.sin(ph)) * 2 / math.pi
            elif kind == "noise":
                w = random.uniform(-1, 1)
            else:
                w = math.sin(ph) + 0.25 * math.sin(2 * ph)
            env = min(1.0, i / (SR * 0.004)) * (1 - u) ** 1.5
            v = int(32767 * vol * env * w * 0.8)
            for _ in range(CH):
                buf.append(v)
    return pygame.mixer.Sound(buffer=buf.tobytes())


def build_sounds():
    for k in range(5):
        b = 480 * (2 ** (k / 5))
        SFX["pop%d" % k] = _render([(b, b * 1.6, 0.11, 0.35, "sin")])
    SFX["swap"] = _render([(380, 520, 0.07, 0.3, "tri")])
    SFX["bad"] = _render([(190, 120, 0.16, 0.3, "sq")])
    SFX["click"] = _render([(900, 900, 0.045, 0.25, "tri")])
    SFX["star"] = _render([(880, 1320, 0.18, 0.35, "tri")])
    SFX["beam"] = _render([(250, 1500, 0.3, 0.28, "sin")])
    SFX["hammer"] = _render([(200, 50, 0.18, 0.5, "sin"), (300, 100, 0.1, 0.25, "noise")])
    SFX["shuffle"] = _render([(300, 900, 0.12, 0.2, "noise"), (600, 1000, 0.1, 0.25, "tri")])
    SFX["special"] = _render([(523, 523, 0.07, 0.3, "tri"), (659, 659, 0.07, 0.3, "tri"),
                              (784, 784, 0.07, 0.3, "tri"), (1047, 1047, 0.14, 0.3, "tri")])
    SFX["win"] = _render([(523, 523, 0.12, 0.35, "tri"), (659, 659, 0.12, 0.35, "tri"), (784, 784, 0.12, 0.35, "tri"),
                          (1047, 1047, 0.12, 0.35, "tri"), (1319, 1319, 0.5, 0.35, "tri")])
    SFX["lose"] = _render([(392, 392, 0.18, 0.3, "tri"), (330, 330, 0.18, 0.3, "tri"),
                           (262, 262, 0.18, 0.3, "tri"), (196, 196, 0.45, 0.3, "tri")])


def build_music():
    P = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    mel = [0, 2, 3, 2, 4, 3, 2, 0, 1, 2, 3, 5, 4, 3, 2, 1, 0, 2, 3, 2, 4, 5, 4, 3, 2, 1, 0, 1, 2, 0, -1, -1]
    bass = [130.8, 110.0, 87.3, 98.0] * 2
    nd = 0.22
    nn = int(SR * nd)
    total = nn * len(mel)
    mix = [0.0] * total
    for k, m in enumerate(mel):
        if m < 0:
            continue
        f = P[m]
        for i in range(nn):
            u = i / nn
            mix[k * nn + i] += 0.16 * math.asin(math.sin(2 * math.pi * f * i / SR)) * 2 / math.pi * min(1, i / 200) * (1 - u) ** 0.8
    seg = nn * 4
    for b, f in enumerate(bass):
        for i in range(seg):
            u = i / seg
            mix[b * seg + i] += 0.18 * math.sin(2 * math.pi * f * i / SR) * min(1, i / 300) * (1 - u) ** 0.5
    buf = array.array("h")
    for v in mix:
        x = int(32767 * max(-1, min(1, v)))
        for _ in range(CH):
            buf.append(x)
    return pygame.mixer.Sound(buffer=buf.tobytes())


if SND_OK:
    try:
        build_sounds()
        MUSIC = build_music()
        MUSIC_CH = pygame.mixer.Channel(0)
    except Exception:
        SND_OK = False


def sfx(name):
    if SND_OK and not DATA.get("muted") and name in SFX:
        try:
            SFX[name].play()
        except Exception:
            pass


def start_music():
    if SND_OK and MUSIC and MUSIC_CH:
        MUSIC_CH.play(MUSIC, loops=-1)
        MUSIC_CH.set_volume(0.45)
        if DATA.get("muted"):
            MUSIC_CH.pause()


def set_muted(m):
    DATA["muted"] = m
    if SND_OK and MUSIC_CH:
        if m:
            MUSIC_CH.pause()
        else:
            MUSIC_CH.unpause()
    save_game()


SPK = pygame.Rect(W - 50, 12, 38, 38)


def draw_speaker():
    muted = DATA.get("muted")
    cx, cy = SPK.center
    pygame.draw.circle(screen, (255, 255, 255), SPK.center, 20)
    pygame.draw.circle(screen, (150, 150, 170) if muted else (70, 170, 230), SPK.center, 17)
    pygame.draw.polygon(screen, (255, 255, 255), [(cx - 10, cy - 4), (cx - 5, cy - 4), (cx + 1, cy - 9), (cx + 1, cy + 9),
                                                   (cx - 5, cy + 4), (cx - 10, cy + 4)])
    if muted:
        pygame.draw.line(screen, (230, 50, 70), (cx + 4, cy - 6), (cx + 12, cy + 6), 3)
        pygame.draw.line(screen, (230, 50, 70), (cx + 4, cy + 6), (cx + 12, cy - 6), 3)
    else:
        pygame.draw.arc(screen, (255, 255, 255), (cx - 3, cy - 7, 12, 14), -1.0, 1.0, 2)
        pygame.draw.arc(screen, (255, 255, 255), (cx - 3, cy - 12, 20, 24), -1.0, 1.0, 2)


# ----------------------------------------------------------------------------
#  SEVIYE TANIMLARI
# ----------------------------------------------------------------------------
SHAPES = ["full", "corners", "tapered", "wave", "arch"]


def column_ranges(shape):
    if shape == "corners":
        return [(1, 6) if c in (0, 7) else (0, 7) for c in range(8)]
    if shape == "tapered":
        return [(2, 5) if c in (0, 7) else (1, 6) if c in (1, 6) else (0, 7) for c in range(8)]
    if shape == "wave":
        return [(0, 6) if c % 2 == 0 else (1, 7) for c in range(8)]
    if shape == "arch":
        return [(3, 7), (1, 7), (0, 7), (0, 6), (0, 6), (0, 7), (1, 7), (3, 7)]
    return [(0, 7)] * 8


def make_level(n):
    rnd = random.Random(n * 7919 + 13)
    ncol = min(6, 4 + n // 6)
    cfg = {"n": n, "colors": ncol, "moves": max(18, 30 - n // 3), "target": 400 + n * 60,
           "goals": [], "shape": SHAPES[(n - 1) % 5]}
    if n >= 2 and n % 2 == 0:
        k = 1 if n < 12 else 2
        for c in rnd.sample(range(ncol), k):
            cfg["goals"].append([c, 8 + n // 2 + rnd.randint(0, 4)])
    cfg["ranges"] = column_ranges(cfg["shape"])
    return cfg


# ----------------------------------------------------------------------------
#  SEKER SPRITE'LARI (Pygame ile cizilir)
# ----------------------------------------------------------------------------
K = 3
N = SP * K


def _new(): return pygame.Surface((N, N), pygame.SRCALPHA)


def spr_ball(col):
    s = _new(); c = N // 2
    pygame.draw.circle(s, shade(col, 0.5), (c, c + 5), 66)
    pygame.draw.circle(s, col, (c, c), 64)
    pygame.draw.circle(s, shade(col, 1.25), (c - 5, c - 8), 50)
    pygame.draw.ellipse(s, shade(col, 0.78), (c - 62, c - 10, 124, 22))
    pygame.draw.ellipse(s, (255, 255, 255, 170), (c - 42, c - 46, 40, 22))
    return s


def spr_bean(col):
    t = _new(); c = N // 2
    pygame.draw.ellipse(t, shade(col, 0.5), (c - 70, c - 31, 140, 76))
    pygame.draw.ellipse(t, col, (c - 70, c - 38, 140, 76))
    pygame.draw.ellipse(t, shade(col, 1.3), (c - 58, c - 32, 116, 40))
    pygame.draw.ellipse(t, (255, 255, 255, 180), (c - 46, c - 28, 42, 15))
    r = pygame.transform.rotate(t, 35)
    out = _new(); out.blit(r, r.get_rect(center=(c, c)))
    return out


def spr_tri(col):
    s = _new(); c = N // 2
    base = [(c, c - 46), (c + 48, c + 38), (c - 48, c + 38)]

    def poly(color, off, scale=1.0):
        cx, cy = c, c + 10
        pts = [(cx + (x - cx) * scale, cy + (y - cy) * scale + off) for x, y in base]
        pygame.draw.polygon(s, color, pts)
        pygame.draw.lines(s, color, True, pts, int(34 * scale))
        for p in pts:
            pygame.draw.circle(s, color, (int(p[0]), int(p[1])), int(17 * scale))
    poly(shade(col, 0.55), 6)
    poly(col, 0)
    poly(shade(col, 1.2), -2, 0.62)
    pygame.draw.ellipse(s, (255, 255, 255, 170), (c - 22, c - 36, 26, 14))
    return s


def spr_ring(col):
    s = _new(); c = N // 2
    pygame.draw.circle(s, shade(col, 0.5), (c, c + 5), 66)
    pygame.draw.circle(s, col, (c, c), 64)
    pygame.draw.circle(s, shade(col, 1.25), (c - 4, c - 6), 52)
    pygame.draw.circle(s, shade(col, 0.6), (c, c), 33)
    pygame.draw.circle(s, (0, 0, 0, 0), (c, c), 26)
    pygame.draw.ellipse(s, (255, 255, 255, 190), (c - 46, c - 44, 38, 16))
    return s


def spr_flower(col):
    s = _new(); c = N // 2
    for off, colr in ((5, shade(col, 0.55)), (0, col)):
        for i in range(8):
            a = i * math.pi / 4
            pygame.draw.circle(s, colr, (int(c + math.cos(a) * 42), int(c + math.sin(a) * 42 + off)), 27)
        pygame.draw.circle(s, colr, (c, c + off), 44)
    pygame.draw.circle(s, shade(col, 1.25), (c, c), 38)
    pts = []
    for i in range(40):
        t = i / 39
        a = t * 6.0
        rad = 4 + t * 30
        pts.append((c + math.cos(a) * rad, c + math.sin(a) * rad))
    pygame.draw.lines(s, (255, 246, 214), False, pts, 6)
    pygame.draw.ellipse(s, (255, 255, 255, 170), (c - 40, c - 50, 30, 14))
    return s


def spr_gum(col):
    s = _new(); c = N // 2
    rrect(s, shade(col, 0.5), (c - 56, c - 50, 112, 112), 36)
    rrect(s, col, (c - 56, c - 56, 112, 112), 36)
    rrect(s, shade(col, 1.25), (c - 44, c - 46, 88, 78), 30)
    pygame.draw.line(s, shade(col, 0.8), (c - 30, c + 34), (c + 34, c - 30), 8)
    pygame.draw.ellipse(s, (255, 255, 255, 180), (c - 44, c - 46, 36, 16))
    return s


def spr_bomb():
    s = _new(); c = N // 2
    rnd = random.Random(3)
    col = (95, 52, 30)
    pygame.draw.circle(s, shade(col, 0.5), (c, c + 5), 66)
    pygame.draw.circle(s, col, (c, c), 64)
    pygame.draw.circle(s, shade(col, 1.4), (c - 5, c - 8), 48)
    cols = [(255, 80, 120), (255, 220, 50), (80, 200, 255), (120, 240, 120), (255, 255, 255), (200, 120, 255)]
    for i in range(16):
        a = rnd.random() * 6.283
        d = rnd.random() * 48
        x, y = c + math.cos(a) * d, c + math.sin(a) * d
        a2 = rnd.random() * 6.283
        pygame.draw.line(s, cols[i % 6], (x, y), (x + math.cos(a2) * 14, y + math.sin(a2) * 14), 7)
    pygame.draw.ellipse(s, (255, 255, 255, 150), (c - 44, c - 46, 36, 18))
    return s


def add_stripes(base, kind):
    st = pygame.Surface((N, N), pygame.SRCALPHA)
    for p in range(N // 2 - 60, N // 2 + 62, 28):
        if kind == 1:
            pygame.draw.rect(st, (255, 255, 255, 210), (0, p, N, 12))
        else:
            pygame.draw.rect(st, (255, 255, 255, 210), (p, 0, 12, N))
    mask = base.copy()
    mask.fill((255, 255, 255, 255), special_flags=pygame.BLEND_RGB_MAX)
    st.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    out = base.copy()
    out.blit(st, (0, 0))
    return out


def build_sprites():
    spr = {}
    makers = [spr_ball, spr_bean, spr_tri, spr_ring, spr_flower, spr_gum]
    for t, mk in enumerate(makers):
        base = mk(CANDY_COL[t])
        spr[(t, 0)] = pygame.transform.smoothscale(base, (SP, SP))
        spr[(t, 1)] = pygame.transform.smoothscale(add_stripes(base, 1), (SP, SP))
        spr[(t, 2)] = pygame.transform.smoothscale(add_stripes(base, 2), (SP, SP))
    spr[(-1, 3)] = pygame.transform.smoothscale(spr_bomb(), (SP, SP))
    return spr


SPR = build_sprites()
ICON = {t: pygame.transform.smoothscale(SPR[(t, 0)], (34, 34)) for t in range(6)}

# ----------------------------------------------------------------------------
#  DEKOR CIZIMLERI
# ----------------------------------------------------------------------------
def d_tree(s, x, y, z=1.0):
    pygame.draw.rect(s, (120, 75, 40), (x - 6 * z, y - 14 * z, 12 * z, 26 * z), border_radius=3)
    for dx, dy, r, col in ((0, -44, 30, (40, 140, 60)), (-16, -28, 22, (50, 160, 70)), (16, -28, 22, (50, 160, 70)),
                           (-4, -52, 14, (90, 200, 100))):
        pygame.draw.circle(s, col, (int(x + dx * z), int(y + dy * z)), int(r * z))


def d_lolli(s, x, y, r, col):
    pygame.draw.rect(s, (245, 240, 250), (x - 4, y, 8, r * 1.7), border_radius=4)
    pygame.draw.rect(s, (200, 190, 215), (x - 4, y, 8, r * 1.7), 1, border_radius=4)
    pygame.draw.circle(s, shade(col, 0.7), (x, y + 3), r + 2)
    pygame.draw.circle(s, col, (x, y), r)
    for f, cc in ((0.75, (255, 255, 255)), (0.55, col), (0.36, (255, 255, 255)), (0.18, col)):
        pygame.draw.circle(s, cc, (x, y), int(r * f))
    pygame.draw.ellipse(s, (255, 255, 255), (x - r * 0.6, y - r * 0.7, r * 0.5, r * 0.28))


def d_cane(s, x, y, h=70):
    for i in range(0, h, 12):
        pygame.draw.line(s, (255, 255, 255) if (i // 12) % 2 else (230, 40, 60), (x, y - i), (x, y - i - 12), 9)
    pygame.draw.arc(s, (230, 40, 60), (x - 4, y - h - 22, 26, 26), 0.1, math.pi, 9)


def d_cupcake(s, x, y):
    pygame.draw.polygon(s, (200, 120, 70), [(x - 20, y), (x + 20, y), (x + 14, y + 26), (x - 14, y + 26)])
    for i in range(-14, 15, 7):
        pygame.draw.line(s, (160, 90, 50), (x + i, y), (x + i * 0.7, y + 26), 2)
    for dy, r, col in ((-4, 22, (255, 150, 200)), (-16, 17, (255, 175, 215)), (-27, 11, (255, 200, 230))):
        pygame.draw.circle(s, col, (x, y + dy), r)
    pygame.draw.circle(s, (220, 30, 50), (x, y - 40), 6)


def d_cloud(s, x, y, z=1.0):
    for dx, dy, r in ((0, 0, 22), (24, -8, 26), (52, 2, 20), (26, 8, 22)):
        pygame.draw.circle(s, (255, 255, 255), (int(x + dx * z), int(y + dy * z)), int(r * z))


def d_flower(s, x, y):
    for i in range(5):
        a = i * 1.2566
        pygame.draw.circle(s, (255, 130, 190), (int(x + math.cos(a) * 7), int(y + math.sin(a) * 7)), 6)
    pygame.draw.circle(s, (255, 230, 60), (x, y), 4)


def d_cookie(s, x, y):
    pygame.draw.circle(s, (170, 110, 60), (x, y + 3), 24)
    pygame.draw.circle(s, (225, 170, 100), (x, y), 24)
    for dx, dy in ((-8, -6), (7, -9), (4, 7), (-9, 8), (12, 2)):
        pygame.draw.circle(s, (90, 50, 30), (x + dx, y + dy), 4)


def d_bush(s, x, y):
    for dx, r in ((-18, 16), (0, 20), (18, 16)):
        pygame.draw.circle(s, (45, 150, 70), (x + dx, y), r)
    for dx, dy in ((-10, -4), (8, -8), (14, 4)):
        pygame.draw.circle(s, (255, 80, 100), (x + dx, y + dy), 3)


def make_map_geometry():
    nodes = []
    for i in range(NUM_LEVELS):
        x = W / 2 + 140 * math.sin(i * 1.15 + 0.4)
        y = MAP_H - 170 - i * 105
        nodes.append((x, y))
    path = [(nodes[0][0], nodes[0][1] + 140)]
    for i in range(len(nodes) - 1):
        (x0, y0), (x1, y1) = nodes[i], nodes[i + 1]
        for k in range(24):
            t = k / 24
            path.append((x0 + (x1 - x0) * (1 - math.cos(math.pi * t)) / 2, y0 + (y1 - y0) * t))
    path.append(nodes[-1])
    return nodes, path


MAP_H = 170 + NUM_LEVELS * 105 + 260
NODES, PATH = make_map_geometry()


def make_map_bg():
    s = vgrad(W, MAP_H, [(0, (150, 205, 255)), (0.16, (205, 175, 248)), (0.38, (255, 178, 212)),
                         (0.58, (255, 210, 155)), (0.78, (150, 228, 200)), (1, (105, 198, 88))])
    rnd = random.Random(5)
    # yol
    for p in PATH:
        pygame.draw.circle(s, (170, 110, 90), (int(p[0]), int(p[1])), 35)
    for p in PATH:
        pygame.draw.circle(s, (255, 235, 190), (int(p[0]), int(p[1])), 29)
    for i, p in enumerate(PATH):
        if i % 3 == 0:
            pygame.draw.circle(s, (255, 255, 255), (int(p[0]), int(p[1])), 3)
    # dekor
    items = []
    for _ in range(420):
        x, y = rnd.randint(10, W - 10), rnd.randint(30, MAP_H - 30)
        if min((x - px) ** 2 + (y - py) ** 2 for px, py in PATH) < 68 ** 2:
            continue
        items.append((y, x))
    items.sort()
    for y, x in items:
        t = y / MAP_H
        r = rnd.random()
        if t > 0.74:
            (d_tree(s, x, y, rnd.uniform(0.8, 1.2)) if r < 0.45 else d_bush(s, x, y) if r < 0.7 else
             d_flower(s, x, y) if r < 0.93 else d_cupcake(s, x, y))
        elif t > 0.52:
            (d_tree(s, x, y, 0.9) if r < 0.2 else d_lolli(s, x, y, rnd.randint(18, 28), rnd.choice(list(CANDY_COL.values())[:6])) if r < 0.5
             else d_cookie(s, x, y) if r < 0.65 else d_cane(s, x, y) if r < 0.8 else d_cupcake(s, x, y))
        elif t > 0.26:
            (d_lolli(s, x, y, rnd.randint(18, 30), rnd.choice(list(CANDY_COL.values())[:6])) if r < 0.4 else
             d_cane(s, x, y, rnd.randint(50, 80)) if r < 0.6 else d_cupcake(s, x, y) if r < 0.85 else d_cookie(s, x, y))
        else:
            (d_cloud(s, x - 20, y, rnd.uniform(0.8, 1.4)) if r < 0.55 else
             d_lolli(s, x, y, rnd.randint(16, 26), rnd.choice(list(CANDY_COL.values())[:6])) if r < 0.8 else
             draw_star(s, x, y, rnd.randint(6, 10), True))
    return s


def make_level_bg():
    s = vgrad(W, H, [(0, (115, 200, 255)), (0.5, (255, 190, 235)), (1, (255, 226, 160))])
    rnd = random.Random(9)
    for x, y, z in ((60, 90, 1.2), (400, 140, 1.0), (240, 60, 0.8)):
        d_cloud(s, x, y, z)
    for x, y, r, col in ((55, 330, 62, (255, 120, 200)), (485, 300, 54, (255, 205, 70)), (90, 590, 46, (120, 190, 255)),
                         (460, 610, 70, (255, 130, 210)), (270, 760, 40, (140, 230, 140))):
        d_lolli(s, x, y, r, col)
    for i, (cx, cy, rw, rh, col) in enumerate(((120, 800, 420, 200, (110, 205, 100)), (420, 810, 440, 220, (90, 190, 90)),
                                                 (270, 830, 520, 180, (130, 220, 110)))):
        pygame.draw.ellipse(s, col, (cx - rw // 2, cy - rh // 2, rw, rh))
    for _ in range(40):
        x, y = rnd.randint(0, W), rnd.randint(740, 798)
        d_flower(s, x, y)
    return s


def make_title_bg():
    s = vgrad(W, H, [(0, (110, 90, 200)), (0.35, (220, 130, 200)), (0.7, (255, 190, 170)), (1, (255, 225, 170))])
    rnd = random.Random(21)
    for _ in range(50):
        draw_star(s, rnd.randint(5, W - 5), rnd.randint(5, 300), rnd.randint(2, 5), True)
    houses = [(-10, 330, 160, 220, (190, 120, 220), (110, 70, 160)), (130, 300, 150, 250, (255, 190, 210), (230, 100, 160)),
              (300, 340, 130, 210, (255, 225, 140), (220, 150, 60)), (420, 310, 160, 240, (150, 210, 250), (60, 130, 200))]
    for x, y, w, h, wall, roof in houses:
        pygame.draw.rect(s, wall, (x, y + 60, w, h), border_radius=6)
        pygame.draw.polygon(s, roof, [(x - 10, y + 70), (x + w // 2, y - 10), (x + w + 10, y + 70)])
        for i in range(0, w, 26):
            pygame.draw.line(s, shade(roof, 0.85), (x + i, y + 62 - i * 0.0), (x + w // 2, y - 8), 1)
        for wx in (x + 20, x + w - 50):
            rrect(s, (255, 240, 170), (wx, y + 100, 30, 44), 8)
            rrect(s, (120, 80, 60), (wx, y + 100, 30, 44), 8, 3)
        rrect(s, (140, 90, 60), (x + w // 2 - 18, y + h - 20, 36, 80), 8)
    pygame.draw.rect(s, (200, 170, 190), (0, 590, W, 210))
    for yy in range(590, H, 26):
        for xx in range(-20 + (yy // 26 % 2) * 22, W, 44):
            pygame.draw.ellipse(s, (225, 195, 215), (xx, yy, 40, 22))
            pygame.draw.ellipse(s, (170, 140, 170), (xx, yy, 40, 22), 2)
    return s


LEVEL_BG = make_level_bg()
MAP_BG = make_map_bg()
TITLE_BG = make_title_bg()

# ----------------------------------------------------------------------------
#  SEVIYE OYNANIS SINIFI
# ----------------------------------------------------------------------------
class Candy:
    __slots__ = ("t", "sp", "x", "y", "vy", "dying", "dt", "pop")

    def __init__(self, t, x, y, sp=0):
        self.t, self.sp, self.x, self.y = t, sp, x, y
        self.vy = 0.0; self.dying = False; self.dt = 0.0; self.pop = 0.0


def cell_xy(r, c):
    return OX + c * CS + (CS - SP) / 2, OY + r * CS + (CS - SP) / 2


def move_candy(cd, tx, ty, dt, lerp_mode):
    at = True
    dx = tx - cd.x
    dy = ty - cd.y
    if abs(dx) > 0.5:
        cd.x += dx * min(1, dt * 18); at = False
    else:
        cd.x = tx
    if lerp_mode:
        if abs(dy) > 0.5:
            cd.y += dy * min(1, dt * 18); at = False
        else:
            cd.y = ty
    else:
        if dy > 0.01:
            cd.vy = min(cd.vy + 2800 * dt, 1500)
            cd.y += cd.vy * dt
            if cd.y >= ty:
                cd.y = ty; cd.vy = 0
            else:
                at = False
        elif dy < -0.5:
            cd.y += dy * min(1, dt * 18); at = False
        else:
            cd.y = ty
    return at


class LevelPlay:
    PAUSE_C = (38, 34)
    BTN_H = pygame.Rect(20, 706, 158, 58)
    BTN_S = pygame.Rect(190, 706, 158, 58)
    BTN_I = pygame.Rect(360, 706, 160, 58)

    def __init__(self, n):
        self.n = n
        self.cfg = make_level(n)
        self.ncol = self.cfg["colors"]
        self.ranges = self.cfg["ranges"]
        self.rng = random.Random()
        self.moves = self.cfg["moves"]
        self.score = 0
        self.collected = [0] * len(self.cfg["goals"])
        self.board = [[None] * 8 for _ in range(8)]
        self.phase = "falling"
        self.timer = 0.0
        self.sel = None
        self.drag = None
        self.cascade = 0
        self.parts, self.popups, self.beams = [], [], []
        self.hint = None
        self.idle_t = 0.0
        self.t_total = 0.0
        self.last_swap = None
        self.result = None
        self.end_t = 0.0
        self.paused = False
        self.hammer = False
        self.hammers, self.shuffles = 3, 2
        self.stars = 0; self.bonus = 0; self.final = 0
        self.fill_initial()

    # ---------------- tahta kurulumu ----------------
    def playable(self, r, c):
        top, bot = self.ranges[c]
        return top <= r <= bot

    def fill_initial(self):
        for _ in range(100):
            self.board = [[None] * 8 for _ in range(8)]
            for c in range(8):
                top, bot = self.ranges[c]
                for r in range(top, bot + 1):
                    t = 0
                    for _try in range(20):
                        t = self.rng.randrange(self.ncol)
                        if c >= 2 and self.board[r][c - 1] and self.board[r][c - 2] and \
                                self.board[r][c - 1].t == t == self.board[r][c - 2].t:
                            continue
                        if r >= top + 2 and self.board[r - 1][c].t == t == self.board[r - 2][c].t:
                            continue
                        break
                    x, y = cell_xy(r, c)
                    self.board[r][c] = Candy(t, x, y - 480 - (7 - r) * CS - c * 18)
            if not self.find_runs() and self.find_move():
                break
        self.phase = "falling"

    # ---------------- eslesme bulma ----------------
    def find_runs(self):
        runs = []
        b = self.board
        for r in range(8):
            c = 0
            while c < 8:
                cd = b[r][c]
                if cd is None or cd.t < 0 or cd.dying:
                    c += 1; continue
                e = c
                while e + 1 < 8 and b[r][e + 1] and not b[r][e + 1].dying and b[r][e + 1].t == cd.t:
                    e += 1
                if e - c + 1 >= 3:
                    runs.append(([(r, k) for k in range(c, e + 1)], "h"))
                c = e + 1
        for c in range(8):
            r = 0
            while r < 8:
                cd = b[r][c]
                if cd is None or cd.t < 0 or cd.dying:
                    r += 1; continue
                e = r
                while e + 1 < 8 and b[e + 1][c] and not b[e + 1][c].dying and b[e + 1][c].t == cd.t:
                    e += 1
                if e - r + 1 >= 3:
                    runs.append(([(k, c) for k in range(r, e + 1)], "v"))
                r = e + 1
        return runs

    def find_move(self):
        b = self.board
        for r in range(8):
            for c in range(8):
                if b[r][c] is None:
                    continue
                for dr, dc in ((0, 1), (1, 0)):
                    r2, c2 = r + dr, c + dc
                    if r2 > 7 or c2 > 7 or b[r2][c2] is None:
                        continue
                    a, d = b[r][c], b[r2][c2]
                    if a.sp == 3 or d.sp == 3:
                        return ((r, c), (r2, c2))
                    b[r][c], b[r2][c2] = d, a
                    ok = bool(self.find_runs())
                    b[r][c], b[r2][c2] = a, d
                    if ok:
                        return ((r, c), (r2, c2))
        return None

    def shuffle_board(self):
        cells = [(r, c) for r in range(8) for c in range(8) if self.board[r][c]]
        cands = [self.board[r][c] for r, c in cells]
        ok = False
        for i in range(300):
            if i > 60:
                for cd in cands:
                    if cd.t >= 0 and cd.sp == 0:
                        cd.t = self.rng.randrange(self.ncol)
            random.shuffle(cands)
            for (r, c), cd in zip(cells, cands):
                self.board[r][c] = cd
            if not self.find_runs() and self.find_move():
                ok = True; break
        self.phase = "shuffling"
        sfx("shuffle")
        self.hint = None; self.sel = None
        self.popup("Karıştırıldı!", W / 2, OY + 200, 1.0, 38, (255, 240, 130))

    # ---------------- hamleler ----------------
    def try_swap(self, a, b):
        ca, cb = self.board[a[0]][a[1]], self.board[b[0]][b[1]]
        if ca is None or cb is None:
            return
        self.board[a[0]][a[1]], self.board[b[0]][b[1]] = cb, ca
        self.last_swap = (a, b)
        self.phase = "swapping"
        self.sel = None; self.hint = None; self.idle_t = 0
        sfx("swap")

    def after_swap(self):
        a, b = self.last_swap
        ca, cb = self.board[a[0]][a[1]], self.board[b[0]][b[1]]
        sa, sb = ca.sp, cb.sp
        if sa == 3 or sb == 3:
            self.moves -= 1; self.cascade = 0; sfx("beam")
            if sa == 3 and sb == 3:
                cells = {(r, c) for r in range(8) for c in range(8) if self.board[r][c]}
                nt = {a, b}
            else:
                bp, op = (a, b) if sa == 3 else (b, a)
                oc = self.board[op[0]][op[1]]
                cells = {(r, c) for r in range(8) for c in range(8)
                         if self.board[r][c] and self.board[r][c].t == oc.t}
                cells.add(bp)
                nt = {bp}
            self.clear_cells(cells, None, nt)
            return
        if sa in (1, 2) and sb in (1, 2):
            self.moves -= 1; self.cascade = 0
            self.clear_cells({a, b})
            return
        runs = self.find_runs()
        if runs:
            self.moves -= 1; self.cascade = 0
            self.process_matches(runs, [a, b])
        else:
            self.board[a[0]][a[1]], self.board[b[0]][b[1]] = cb, ca
            self.phase = "swapback"
            sfx("bad")
            self.popup("Eşleşme yok", W / 2, OY + 232, 0.6, 26, (255, 255, 255))

    def process_matches(self, runs, pref=None):
        clear = set(); creations = {}
        for cells, d in runs:
            clear.update(cells)
        for cells, d in runs:
            if len(cells) >= 4:
                pos = None
                for p in (pref or []):
                    if p in cells:
                        pos = p; break
                if pos is None:
                    pos = cells[len(cells) // 2]
                cd = self.board[pos[0]][pos[1]]
                if cd.sp != 0 or pos in creations:
                    continue
                creations[pos] = 3 if len(cells) >= 5 else (2 if d == "h" else 1)
        self.clear_cells(clear, creations)

    def clear_cells(self, cells, creations=None, no_trigger=()):
        creations = creations or {}
        seen = set(); todo = list(cells); trig = False
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            r, c = p
            cd = self.board[r][c]
            if cd is None or cd.dying:
                continue
            seen.add(p)
            if p in creations or p in no_trigger:
                continue
            if cd.sp == 1:
                todo.extend((r, k) for k in range(8)); self.beams.append(["h", r, 0.35]); trig = True
            elif cd.sp == 2:
                todo.extend((k, c) for k in range(8)); self.beams.append(["v", c, 0.35]); trig = True
            elif cd.sp == 3:
                trig = True
                cnt = {}
                for rr in range(8):
                    for cc in range(8):
                        o = self.board[rr][cc]
                        if o and o.t >= 0:
                            cnt[o.t] = cnt.get(o.t, 0) + 1
                if cnt:
                    tc = max(cnt, key=cnt.get)
                    todo.extend((rr, cc) for rr in range(8) for cc in range(8)
                                if self.board[rr][cc] and self.board[rr][cc].t == tc)
        mult = 1 + self.cascade
        n = 0; sx = sy = 0.0
        for p in seen:
            r, c = p
            cd = self.board[r][c]
            if p in creations:
                cd.sp = creations[p]; cd.pop = 0.35
                if cd.sp == 3:
                    cd.t = -1
                self.score += 60
                continue
            cd.dying = True; cd.dt = 0.0
            n += 1
            x, y = cell_xy(r, c)
            sx += x; sy += y
            self.score += 10 * mult
            if cd.t >= 0:
                for g, gl in enumerate(self.cfg["goals"]):
                    if gl[0] == cd.t and self.collected[g] < gl[1]:
                        self.collected[g] += 1
            self.burst(x + SP / 2, y + SP / 2, cd.t)
        if n:
            self.popup("+%d" % (10 * mult * n), sx / n + SP / 2, sy / n + SP / 2, 0.9, 30, (255, 255, 255))
        if self.cascade >= 1:
            msg = ["", "Harika!", "Muhteşem!", "İnanılmaz!"][min(3, self.cascade)]
            self.popup(msg, W / 2, OY + 200, 1.1, 42, (255, 240, 120))
        if n:
            sfx("pop%d" % min(self.cascade, 4))
        if creations:
            sfx("special")
        if trig:
            sfx("beam")
        self.phase = "clearing"
        self.timer = 0.3

    def apply_gravity(self):
        for c in range(8):
            top, bot = self.ranges[c]
            stack = [self.board[r][c] for r in range(bot, top - 1, -1) if self.board[r][c] is not None]
            r = bot
            for cd in stack:
                self.board[r][c] = cd; r -= 1
            idx = 0
            while r >= top:
                x, y = cell_xy(r, c)
                self.board[r][c] = Candy(self.rng.randrange(self.ncol), x, OY + top * CS - SP - idx * CS)
                idx += 1; r -= 1

    def goals_met(self):
        if self.score < self.cfg["target"]:
            return False
        return all(self.collected[i] >= g[1] for i, g in enumerate(self.cfg["goals"]))

    def end_turn(self):
        self.cascade = 0
        if self.goals_met():
            self.finish(True); return
        if self.moves <= 0:
            self.finish(False); return
        if not self.find_move():
            self.shuffle_board(); return
        self.phase = "idle"; self.idle_t = 0; self.hint = None

    def finish(self, win):
        self.phase = "ending"; self.end_t = 0.0; self.result = win; self.hint = None; self.sel = None
        self.star_snd = 0
        sfx("win" if win else "lose")
        if win:
            self.bonus = max(0, self.moves) * 30
            self.final = self.score + self.bonus
            ratio = self.final / self.cfg["target"]
            self.stars = 3 if ratio >= 2.1 else 2 if ratio >= 1.5 else 1
            k = str(self.n)
            old = DATA["stars"].get(k, 0)
            DATA["coins"] += 5 + 10 * max(0, self.stars - old)
            DATA["stars"][k] = max(old, self.stars)
            if self.n == DATA["unlocked"] and self.n < NUM_LEVELS:
                DATA["unlocked"] = self.n + 1
            save_game()

    # ---------------- efektler ----------------
    def burst(self, x, y, t):
        col = CANDY_COL.get(t, (255, 255, 255))
        for _ in range(7):
            a = random.random() * 6.283
            sp = random.uniform(60, 260)
            self.parts.append([x, y, math.cos(a) * sp, math.sin(a) * sp - 80, random.uniform(0.35, 0.75), col,
                               random.uniform(3, 6)])

    def popup(self, s, x, y, life, size, col):
        self.popups.append([s, x, y, life, life, size, col])

    # ---------------- guncelleme ----------------
    def update(self, dt):
        self.t_total += dt
        for p in self.parts:
            p[0] += p[2] * dt; p[1] += p[3] * dt; p[3] += 650 * dt; p[4] -= dt
        self.parts = [p for p in self.parts if p[4] > 0]
        for p in self.popups:
            p[2] -= 40 * dt; p[3] -= dt
        self.popups = [p for p in self.popups if p[3] > 0]
        for b in self.beams:
            b[2] -= dt
        self.beams = [b for b in self.beams if b[2] > 0]
        if self.paused:
            return
        lerp_mode = self.phase in ("swapping", "swapback", "shuffling")
        settled = True
        for r in range(8):
            for c in range(8):
                cd = self.board[r][c]
                if not cd:
                    continue
                if cd.pop > 0:
                    cd.pop = max(0.0, cd.pop - dt)
                if cd.dying:
                    cd.dt += dt; continue
                tx, ty = cell_xy(r, c)
                if not move_candy(cd, tx, ty, dt, lerp_mode):
                    settled = False
        p = self.phase
        if p == "swapping" and settled:
            self.after_swap()
        elif p == "swapback" and settled:
            self.phase = "idle"; self.idle_t = 0
        elif p == "shuffling" and settled:
            self.phase = "idle"; self.idle_t = 0
        elif p == "clearing":
            self.timer -= dt
            if self.timer <= 0:
                for r in range(8):
                    for c in range(8):
                        if self.board[r][c] and self.board[r][c].dying:
                            self.board[r][c] = None
                self.apply_gravity()
                self.phase = "falling"
        elif p == "falling" and settled:
            runs = self.find_runs()
            if runs:
                self.cascade += 1
                self.process_matches(runs)
            else:
                self.end_turn()
        elif p == "idle":
            self.idle_t += dt
            if self.idle_t > 6 and self.hint is None:
                self.hint = self.find_move()
        elif p == "ending":
            self.end_t += dt
            if self.result and self.star_snd < self.stars and self.end_t > 0.5 + 0.35 * self.star_snd:
                sfx("star"); self.star_snd += 1
            if self.result and 0.3 < self.end_t < 2.5 and random.random() < 0.6:
                col = random.choice(list(CANDY_COL.values())[:6])
                self.parts.append([random.uniform(0, W), -10, random.uniform(-40, 40), random.uniform(80, 200), 3.0, col, 5])

    # ---------------- girdi ----------------
    def cell_at(self, pos):
        c = (pos[0] - OX) // CS
        r = (pos[1] - OY) // CS
        if 0 <= r < 8 and 0 <= c < 8 and self.playable(r, c):
            return (r, c)
        return None

    def end_rects(self):
        panel = pygame.Rect(50, 170, W - 100, 420)
        return panel, pygame.Rect(panel.x + 24, panel.bottom - 86, 180, 58), pygame.Rect(panel.right - 204, panel.bottom - 86, 180, 58)

    def pause_rects(self):
        return (pygame.Rect(W // 2 - 110, 320, 220, 58), pygame.Rect(W // 2 - 110, 392, 220, 58),
                pygame.Rect(W // 2 - 110, 464, 220, 58), pygame.Rect(W // 2 - 110, 536, 220, 58))

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE and self.phase != "ending":
            self.paused = not self.paused
            return None
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.drag = None
            return None
        if ev.type == pygame.MOUSEMOTION and self.drag and self.phase == "idle" and not self.paused:
            p0, cell = self.drag
            dx, dy = ev.pos[0] - p0[0], ev.pos[1] - p0[1]
            if max(abs(dx), abs(dy)) > CS * 0.45:
                d = (0, 1 if dx > 0 else -1) if abs(dx) > abs(dy) else (1 if dy > 0 else -1, 0)
                tgt = (cell[0] + d[0], cell[1] + d[1])
                self.drag = None
                if 0 <= tgt[0] < 8 and 0 <= tgt[1] < 8 and self.playable(*tgt):
                    self.try_swap(cell, tgt)
            return None
        if ev.type != pygame.MOUSEBUTTONDOWN or ev.button != 1:
            return None
        pos = ev.pos
        if self.paused:
            a, b, c, d = self.pause_rects()
            if a.collidepoint(pos): self.paused = False
            elif b.collidepoint(pos): return "retry"
            elif c.collidepoint(pos): return "map"
            elif d.collidepoint(pos): return "quit"
            return None
        if self.phase == "ending":
            if self.end_t > 0.8:
                panel, left, right = self.end_rects()
                if left.collidepoint(pos): return "map"
                if right.collidepoint(pos):
                    return ("next" if self.n < NUM_LEVELS else "map") if self.result else "retry"
            return None
        if (pos[0] - self.PAUSE_C[0]) ** 2 + (pos[1] - self.PAUSE_C[1]) ** 2 < 28 ** 2:
            self.paused = True
            return None
        if self.phase != "idle":
            return None
        if self.BTN_H.collidepoint(pos):
            if self.hammers > 0:
                self.hammer = not self.hammer; self.sel = None
            return None
        if self.BTN_S.collidepoint(pos):
            if self.shuffles > 0:
                self.shuffles -= 1; self.hammer = False
                self.shuffle_board()
            return None
        if self.BTN_I.collidepoint(pos):
            self.hint = self.find_move(); self.hammer = False; sfx("click")
            return None
        cell = self.cell_at(pos)
        if not cell:
            return None
        if self.hammer:
            if self.board[cell[0]][cell[1]]:
                self.hammer = False; self.hammers -= 1; self.cascade = 0; self.hint = None; sfx("hammer")
                self.clear_cells({cell})
            return None
        if self.sel and abs(self.sel[0] - cell[0]) + abs(self.sel[1] - cell[1]) == 1:
            self.try_swap(self.sel, cell)
            return None
        self.sel = cell
        self.drag = (pos, cell)
        self.hint = None
        self.idle_t = 0
        return None

    # ---------------- cizim ----------------
    def draw(self):
        screen.blit(LEVEL_BG, (0, 0))
        self.draw_hud()
        self.draw_board()
        self.draw_fx()
        self.draw_bottom()
        if self.paused:
            self.draw_pause()
        if self.phase == "ending" and self.end_t > 0.5:
            self.draw_end()

    def draw_hud(self):
        cfg = self.cfg
        arect((0, 0, W, 66), (70, 20, 110, 175))
        pygame.draw.circle(screen, (20, 120, 120), self.PAUSE_C, 26)
        pygame.draw.circle(screen, (45, 200, 190), self.PAUSE_C, 24)
        pygame.draw.circle(screen, (255, 255, 255), self.PAUSE_C, 24, 3)
        rrect(screen, (255, 255, 255), (self.PAUSE_C[0] - 8, self.PAUSE_C[1] - 9, 6, 18), 2)
        rrect(screen, (255, 255, 255), (self.PAUSE_C[0] + 3, self.PAUSE_C[1] - 9, 6, 18), 2)
        rrect(screen, (190, 50, 110), (W // 2 - 90, 16, 180, 46), 23)
        rrect(screen, (255, 110, 170), (W // 2 - 90, 12, 180, 46), 23)
        text("SEVİYE %d" % self.n, 26, (W // 2, 35), ol=(150, 30, 90))
        draw_coin(screen, W - 140, 34, 14)
        text(DATA["coins"], 24, (W - 120, 34), anchor="midleft", ol=(80, 40, 10))
        # hamle kutusu
        box = pygame.Rect(16, 78, 108, 100)
        rrect(screen, (170, 80, 10), box.move(0, 5), 20)
        rrect(screen, (255, 170, 30), box, 20)
        arect((box.x + 6, box.y + 4, box.w - 12, 30), (255, 255, 255, 70), 14)
        text("HAMLE", 18, (box.centerx, box.y + 22), ol=(150, 70, 0))
        text(max(0, self.moves), 52, (box.centerx, box.y + 63), col=(255, 80, 80) if self.moves <= 5 else (255, 255, 255),
             ol=(130, 60, 0), ow=3)
        # puan cubugu
        bx, by, bw, bh = 142, 104, W - 162, 24
        maxs = cfg["target"] * 2.1
        rrect(screen, (60, 25, 100), (bx, by, bw, bh), 12)
        fill = min(1.0, self.score / maxs)
        if fill > 0:
            rrect(screen, (255, 110, 200), (bx + 2, by + 2, max(12, (bw - 4) * fill), bh - 4), 10)
            arect((bx + 4, by + 4, max(8, (bw - 8) * fill), 8), (255, 255, 255, 90), 6)
        rrect(screen, (255, 255, 255), (bx, by, bw, bh), 12, 2)
        for th in (1.0, 1.5, 2.1):
            draw_star(screen, bx + bw * th / 2.1 - (6 if th == 2.1 else 0), by - 9, 13, self.score >= cfg["target"] * th)
        # hedef paneli
        panel = pygame.Rect(142, 140, W - 162, 44)
        arect(panel, (60, 20, 100, 165), 14)
        items = [("score", None)] + [("goal", i) for i in range(len(cfg["goals"]))]
        cw = panel.w / len(items)
        for k, (kind, i) in enumerate(items):
            cx = panel.x + cw * k + cw / 2
            if kind == "score":
                draw_star(screen, int(cx - 28), panel.centery, 13, True)
                rem = max(0, cfg["target"] - self.score)
                if rem == 0:
                    draw_check(screen, int(cx + 12), panel.centery)
                else:
                    text(rem, 22, (cx - 8, panel.centery), anchor="midleft", ol=(60, 20, 90))
            else:
                g = cfg["goals"][i]
                screen.blit(ICON[g[0]], (int(cx - 42), panel.centery - 17))
                rem = max(0, g[1] - self.collected[i])
                if rem == 0:
                    draw_check(screen, int(cx + 14), panel.centery)
                else:
                    text(rem, 22, (cx - 4, panel.centery), anchor="midleft", ol=(60, 20, 90))

    def draw_board(self):
        for r in range(8):
            for c in range(8):
                if self.playable(r, c):
                    pygame.draw.rect(screen, (240, 130, 225), (OX + c * CS - 5, OY + r * CS - 5, CS + 10, CS + 10), border_radius=10)
        for r in range(8):
            for c in range(8):
                if self.playable(r, c):
                    col = (84, 48, 134) if (r + c) % 2 == 0 else (104, 62, 160)
                    pygame.draw.rect(screen, col, (OX + c * CS, OY + r * CS, CS, CS))
        if self.sel and self.phase == "idle":
            r, c = self.sel
            pygame.draw.rect(screen, (255, 255, 255), (OX + c * CS + 1, OY + r * CS + 1, CS - 2, CS - 2), 3, border_radius=8)
        pulse = math.sin(self.t_total * 9)
        for r in range(8):
            for c in range(8):
                cd = self.board[r][c]
                if not cd:
                    continue
                top = self.ranges[c][0]
                screen.set_clip(pygame.Rect(OX - 12, OY + top * CS, 8 * CS + 24, H))
                spr = SPR[(cd.t, cd.sp)]
                sc = 1.0
                if cd.dying:
                    sc = max(0.0, 1 - cd.dt / 0.3)
                elif cd.pop > 0:
                    sc = 1 + 0.3 * math.sin(cd.pop / 0.35 * math.pi)
                elif self.sel == (r, c) and self.phase == "idle":
                    sc = 1.1 + 0.05 * pulse
                elif self.hint and (r, c) in self.hint and self.phase == "idle":
                    sc = 1.08 + 0.1 * pulse
                elif cd.sp == 3:
                    sc = 1 + 0.05 * math.sin(self.t_total * 4)
                if sc != 1.0:
                    w = max(2, int(SP * sc))
                    img = pygame.transform.smoothscale(spr, (w, w))
                    if cd.dying:
                        img.set_alpha(int(255 * sc))
                    screen.blit(img, (cd.x + SP / 2 - w / 2, cd.y + SP / 2 - w / 2))
                else:
                    screen.blit(spr, (cd.x, cd.y))
        screen.set_clip(None)

    def draw_fx(self):
        for kind, idx, life in self.beams:
            a = int(190 * life / 0.35)
            if kind == "h":
                arect((OX, OY + idx * CS + 8, 8 * CS, CS - 16), (255, 255, 255, a), 14)
            else:
                arect((OX + idx * CS + 8, OY, CS - 16, 8 * CS), (255, 255, 255, a), 14)
        for x, y, vx, vy, life, col, sz in self.parts:
            r = max(1, int(sz * min(1, life * 2)))
            pygame.draw.circle(screen, col, (int(x), int(y)), r)
            pygame.draw.circle(screen, (255, 255, 255), (int(x), int(y)), max(1, r // 2))
        for s, x, y, life, mx, size, col in self.popups:
            sf = text_surf(s, size, col, (90, 30, 110), 2)
            sf = sf.copy(); sf.set_alpha(int(255 * min(1, life / mx * 2)))
            screen.blit(sf, sf.get_rect(center=(int(x), int(y))))

    def draw_bottom(self):
        mp = pygame.mouse.get_pos()
        jelly_button(self.BTN_H, (255, 120, 180) if not self.hammer else (255, 200, 40),
                     "Çekiç ×%d" % self.hammers, 22, self.BTN_H.collidepoint(mp), self.hammers == 0)
        jelly_button(self.BTN_S, (70, 160, 255), "Karıştır ×%d" % self.shuffles, 22,
                     self.BTN_S.collidepoint(mp), self.shuffles == 0)
        jelly_button(self.BTN_I, (80, 200, 100), "İpucu", 22, self.BTN_I.collidepoint(mp))
        if self.hammer:
            text("Kırmak istediğin şekere dokun!", 20, (W // 2, 684), ol=(120, 40, 100))

    def draw_pause(self):
        arect((0, 0, W, H), (20, 0, 40, 170))
        panel = pygame.Rect(90, 240, W - 180, 380)
        rrect(screen, (120, 50, 120), panel.move(0, 8), 28)
        rrect(screen, (255, 240, 250), panel, 28)
        rrect(screen, (255, 150, 210), panel, 28, 6)
        text("DURAKLATILDI", 30, (W // 2, 280), col=(255, 100, 160), ol=(255, 255, 255), ow=3)
        mp = pygame.mouse.get_pos()
        a, b, c, d = self.pause_rects()
        jelly_button(a, (80, 200, 100), "Devam", 26, a.collidepoint(mp))
        jelly_button(b, (255, 170, 40), "Yeniden Başla", 24, b.collidepoint(mp))
        jelly_button(c, (70, 160, 255), "Harita", 26, c.collidepoint(mp))
        jelly_button(d, (225, 70, 90), "Çıkış", 26, d.collidepoint(mp))

    def draw_end(self):
        arect((0, 0, W, H), (20, 0, 40, min(170, int(self.end_t * 300))))
        panel, left, right = self.end_rects()
        rrect(screen, (120, 50, 120), panel.move(0, 8), 30)
        rrect(screen, (255, 240, 250), panel, 30)
        rrect(screen, (255, 150, 210), panel, 30, 6)
        rrect(screen, (200, 50, 110), (panel.x + 30, panel.y - 20, panel.w - 60, 62), 30)
        rrect(screen, (255, 100, 160), (panel.x + 30, panel.y - 26, panel.w - 60, 62), 30)
        text("TEBRİKLER!" if self.result else "HAMLE BİTTİ", 34, (panel.centerx, panel.y + 5), ol=(150, 30, 90), ow=3)
        mp = pygame.mouse.get_pos()
        if self.result:
            for i in range(3):
                t0 = 0.5 + 0.35 * i
                x = panel.centerx + (i - 1) * 100
                y = panel.y + 125 - (26 if i == 1 else 0)
                if self.end_t > t0:
                    u = min(1, (self.end_t - t0) / 0.35)
                    sc = 1 + 0.5 * math.sin(u * math.pi) * (1 - u) + 0.0
                    sc = u * (1.0 + 0.25 * math.sin(u * math.pi))
                    draw_star(screen, x, y, 44 * sc, i < self.stars)
                else:
                    draw_star(screen, x, y, 44, False)
            text("Puan: %d" % self.score, 30, (panel.centerx, panel.y + 218), col=(255, 120, 60), ol=(255, 255, 255), ow=3)
            if self.bonus:
                text("Kalan hamle bonusu: +%d" % self.bonus, 22, (panel.centerx, panel.y + 258), col=(120, 60, 160), ol=(255, 255, 255), ow=2)
            text("Toplam: %d" % self.final, 28, (panel.centerx, panel.y + 300), col=(70, 170, 90), ol=(255, 255, 255), ow=3)
            jelly_button(left, (70, 160, 255), "Harita", 26, left.collidepoint(mp))
            jelly_button(right, (80, 200, 100), "Sonraki" if self.n < NUM_LEVELS else "Harita", 26, right.collidepoint(mp))
        else:
            text("Hedefe ulaşılamadı", 28, (panel.centerx, panel.y + 120), col=(200, 70, 110), ol=(255, 255, 255), ow=3)
            text("Puan: %d / %d" % (self.score, self.cfg["target"]), 26, (panel.centerx, panel.y + 190), col=(120, 60, 160), ol=(255, 255, 255))
            for i, g in enumerate(self.cfg["goals"]):
                x = panel.centerx - 60 + i * 120
                screen.blit(ICON[g[0]], (x - 40, panel.y + 225))
                text("%d/%d" % (min(self.collected[i], g[1]), g[1]), 24, (x + 10, panel.y + 242), anchor="midleft", col=(120, 60, 160), ol=(255, 255, 255))
            jelly_button(left, (70, 160, 255), "Harita", 26, left.collidepoint(mp))
            jelly_button(right, (255, 170, 40), "Tekrar", 26, right.collidepoint(mp))


# ----------------------------------------------------------------------------
#  HARITA EKRANI
# ----------------------------------------------------------------------------
class MapScreen:
    def __init__(self):
        self.cam = 0.0
        self.drag = None
        self.moved = 0
        self.dialog = None
        self.t = 0.0
        self.toast = ("", 0.0)
        self.focus(DATA["unlocked"])

    def focus(self, n):
        y = NODES[n - 1][1]
        self.cam = clamp(y - H * 0.6, 0, MAP_H - H)

    def update(self, dt):
        self.t += dt
        if self.toast[1] > 0:
            self.toast = (self.toast[0], self.toast[1] - dt)
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP]: self.cam -= 500 * dt
        if keys[pygame.K_DOWN]: self.cam += 500 * dt
        self.cam = clamp(self.cam, 0, MAP_H - H)

    def dlg_rects(self):
        panel = pygame.Rect(60, 190, W - 120, 420)
        return panel, pygame.Rect(W // 2 - 100, panel.bottom - 90, 200, 64), pygame.Rect(panel.right - 34, panel.y - 14, 44, 44)

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            if self.dialog: self.dialog = None
            else: return "title"
        if self.dialog:
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                panel, play, close = self.dlg_rects()
                if play.collidepoint(ev.pos):
                    n = self.dialog; self.dialog = None
                    return ("play", n)
                if close.collidepoint(ev.pos) or not panel.collidepoint(ev.pos):
                    self.dialog = None
            return None
        if ev.type == pygame.MOUSEWHEEL:
            self.cam = clamp(self.cam - ev.y * 70, 0, MAP_H - H)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.drag = ev.pos; self.moved = 0
        elif ev.type == pygame.MOUSEMOTION and self.drag and ev.buttons[0]:
            self.cam = clamp(self.cam - ev.rel[1], 0, MAP_H - H)
            self.moved += abs(ev.rel[1]) + abs(ev.rel[0])
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.drag:
            pos = ev.pos
            was_click = self.moved < 10
            self.drag = None
            if not was_click:
                return None
            if pos[1] > H - 100:
                if (pos[0] - 52) ** 2 + (pos[1] - (H - 52)) ** 2 < 40 ** 2:
                    return "title"
                if (pos[0] - (W - 52)) ** 2 + (pos[1] - (H - 52)) ** 2 < 40 ** 2:
                    self.dialog = DATA["unlocked"]; sfx("click")
                    return None
            for i, (x, y) in enumerate(NODES):
                sy = y - self.cam
                if (pos[0] - x) ** 2 + (pos[1] - sy) ** 2 < 38 ** 2:
                    if i + 1 <= DATA["unlocked"]:
                        self.dialog = i + 1; sfx("click")
                    else:
                        self.toast = ("Önce önceki seviyeleri bitir!", 1.6)
                    break
        return None

    def draw_node(self, n, x, sy):
        unl = n <= DATA["unlocked"]
        cur = n == DATA["unlocked"]
        stars = DATA["stars"].get(str(n), 0)
        pul = 1 + 0.06 * math.sin(self.t * 5) if cur else 1
        splash = (120, 225, 225) if unl else (150, 160, 190)
        pygame.draw.ellipse(screen, shade(splash, 0.7), (x - 40, sy + 14, 80, 34))
        pygame.draw.ellipse(screen, splash, (x - 40, sy + 10, 80, 32))
        r = int(30 * pul)
        if unl:
            col = (235, 50, 90) if stars == 0 else (245, 70, 150)
            pygame.draw.circle(screen, shade(col, 0.55), (x, sy + 4), r)
            pygame.draw.circle(screen, col, (x, sy), r)
            pygame.draw.circle(screen, shade(col, 1.25), (x - 2, sy - 3), int(r * 0.8))
            pygame.draw.circle(screen, (255, 255, 255), (x, sy), r, 3)
            pygame.draw.ellipse(screen, (255, 255, 255), (x - 20, sy - 24, 20, 10))
            text(n, 30, (x, sy + 2), ol=(110, 20, 60), ow=3)
        else:
            pygame.draw.circle(screen, (110, 115, 140), (x, sy + 4), r)
            pygame.draw.circle(screen, (170, 175, 200), (x, sy), r)
            pygame.draw.circle(screen, (205, 208, 225), (x - 2, sy - 3), int(r * 0.78))
            draw_lock(screen, x, sy - 2)
        if stars > 0:
            for i, (dx, dy) in enumerate(((-30, -36), (0, -46), (30, -36))):
                draw_star(screen, x + dx, sy + dy, 12, i < stars)
        if cur:
            bob = math.sin(self.t * 4) * 5
            fy = int(sy - 62 + bob)
            pygame.draw.circle(screen, (255, 255, 255), (x, fy), 22)
            pygame.draw.circle(screen, (255, 215, 180), (x, fy), 18)
            pygame.draw.ellipse(screen, (110, 60, 30), (x - 19, fy - 20, 38, 22))
            pygame.draw.circle(screen, (255, 215, 180), (x, fy + 3), 15)
            pygame.draw.circle(screen, (40, 30, 40), (x - 6, fy + 3), 2)
            pygame.draw.circle(screen, (40, 30, 40), (x + 6, fy + 3), 2)
            pygame.draw.arc(screen, (170, 60, 60), (x - 6, fy + 4, 12, 8), math.pi, 2 * math.pi, 2)
            pygame.draw.polygon(screen, (255, 255, 255), [(x - 7, fy + 22), (x + 7, fy + 22), (x, fy + 31)])

    def draw(self):
        screen.blit(MAP_BG, (0, 0), (0, int(self.cam), W, H))
        for i, (x, y) in enumerate(NODES):
            sy = y - self.cam
            if -90 < sy < H + 90:
                self.draw_node(i + 1, int(x), int(sy))
        # ust bar
        arect((0, 0, W, 58), (80, 30, 120, 200))
        rrect(screen, (255, 255, 255), (0, 54, W, 4), 0)
        draw_star(screen, 34, 29, 16, True)
        text(total_stars(), 24, (56, 29), anchor="midleft", ol=(80, 40, 10))
        text("ŞEKER HARİTASI", 26, (W // 2, 29), col=(255, 230, 120), ol=(120, 40, 100))
        draw_coin(screen, W - 140, 29, 14)
        text(DATA["coins"], 24, (W - 120, 29), anchor="midleft", ol=(80, 40, 10))
        # alt butonlar
        mp = pygame.mouse.get_pos()
        for cx, kind in ((52, "menu"), (W - 52, "play")):
            c = (cx, H - 52)
            hov = (mp[0] - c[0]) ** 2 + (mp[1] - c[1]) ** 2 < 40 ** 2
            pygame.draw.circle(screen, (20, 110, 110), (c[0], c[1] + 5), 38)
            pygame.draw.circle(screen, (60, 205, 195) if not hov else (100, 230, 220), c, 38)
            pygame.draw.circle(screen, (255, 255, 255), c, 38, 4)
            arect((c[0] - 24, c[1] - 32, 48, 24), (255, 255, 255, 70), 12)
            if kind == "menu":
                for k in (-11, 0, 11):
                    rrect(screen, (255, 255, 255), (c[0] - 16, c[1] + k - 3, 32, 6), 3)
            else:
                pygame.draw.polygon(screen, (255, 255, 255), [(c[0] - 10, c[1] - 16), (c[0] - 10, c[1] + 16), (c[0] + 17, c[1])])
        if self.toast[1] > 0:
            r = text(self.toast[0], 22, (W // 2, H - 130), ol=(90, 30, 110))
            pygame.draw.rect(screen, (255, 255, 255), r.inflate(24, 14), 2, border_radius=14)
        if self.dialog:
            self.draw_dialog()

    def draw_dialog(self):
        n = self.dialog
        cfg = make_level(n)
        arect((0, 0, W, H), (20, 0, 40, 170))
        panel, play, close = self.dlg_rects()
        rrect(screen, (120, 50, 120), panel.move(0, 8), 30)
        rrect(screen, (255, 240, 250), panel, 30)
        rrect(screen, (255, 150, 210), panel, 30, 6)
        rrect(screen, (200, 50, 110), (panel.x + 40, panel.y - 24, panel.w - 80, 62), 30)
        rrect(screen, (255, 100, 160), (panel.x + 40, panel.y - 30, panel.w - 80, 62), 30)
        text("SEVİYE %d" % n, 34, (panel.centerx, panel.y + 1), ol=(150, 30, 90), ow=3)
        stars = DATA["stars"].get(str(n), 0)
        for i in range(3):
            draw_star(screen, panel.centerx + (i - 1) * 76, panel.y + 92 - (14 if i == 1 else 0), 30, i < stars)
        text("HEDEFLER", 24, (panel.centerx, panel.y + 160), col=(150, 60, 150), ol=(255, 255, 255), ow=2)
        y = panel.y + 200
        draw_star(screen, panel.centerx - 100, y, 14, True)
        text("%d puan" % cfg["target"], 24, (panel.centerx - 78, y), anchor="midleft", col=(120, 60, 160), ol=(255, 255, 255))
        for g in cfg["goals"]:
            y += 40
            screen.blit(ICON[g[0]], (panel.centerx - 118, y - 17))
            text("×%d topla" % g[1], 24, (panel.centerx - 76, y), anchor="midleft", col=(120, 60, 160), ol=(255, 255, 255))
        text("Hamle: %d" % cfg["moves"], 24, (panel.centerx, panel.bottom - 118), col=(230, 110, 30), ol=(255, 255, 255))
        mp = pygame.mouse.get_pos()
        jelly_button(play, (80, 200, 100), "OYNA", 32, play.collidepoint(mp))
        pygame.draw.circle(screen, (200, 50, 70), close.center, 22)
        pygame.draw.circle(screen, (255, 255, 255), close.center, 22, 3)
        pygame.draw.line(screen, (255, 255, 255), (close.centerx - 8, close.centery - 8), (close.centerx + 8, close.centery + 8), 4)
        pygame.draw.line(screen, (255, 255, 255), (close.centerx - 8, close.centery + 8), (close.centerx + 8, close.centery - 8), 4)


# ----------------------------------------------------------------------------
#  BASLIK EKRANI
# ----------------------------------------------------------------------------
class TitleScreen:
    PLAY_C = (W // 2, 590)
    RESET = pygame.Rect(20, H - 64, 320, 40)
    EXIT = pygame.Rect(W - 170, H - 64, 150, 40)

    def __init__(self):
        self.t = 0.0
        self.reset_t = 0.0

    def update(self, dt):
        self.t += dt
        self.reset_t = max(0, self.reset_t - dt)

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                return "map"
            if ev.key == pygame.K_ESCAPE:
                return "quit"
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if (ev.pos[0] - self.PLAY_C[0]) ** 2 + (ev.pos[1] - self.PLAY_C[1]) ** 2 < 80 ** 2:
                return "map"
            if self.EXIT.collidepoint(ev.pos):
                return "quit"
            if self.RESET.collidepoint(ev.pos):
                if self.reset_t > 0:
                    DATA["unlocked"] = 1; DATA["stars"] = {}; DATA["coins"] = 0
                    save_game(); self.reset_t = 0
                else:
                    self.reset_t = 3.0
        return None

    def draw(self):
        screen.blit(TITLE_BG, (0, 0))
        t = self.t
        # ucusan sekerler
        for i in range(12):
            x = (i * 53 + t * 26) % (W + 60) - 30
            y = 420 + 36 * math.sin(t * 1.6 + i) + (i % 3) * 18
            screen.blit(SPR[(i % 6, 0)], (x, y))
        # logo
        crown_y = 70 + math.sin(t * 2) * 4
        for i in range(6):
            screen.blit(SPR[(i, 0)], (W // 2 - 165 + i * 55, crown_y + (10 if i in (0, 5) else 0) - (14 if i in (2, 3) else 0)))
        pal = [(255, 120, 190), (255, 170, 50), (255, 230, 70), (90, 190, 255), (120, 220, 110), (200, 130, 255)]
        f = get_font(92)
        letters = "CANDY"
        total = sum(f.size(ch)[0] for ch in letters) + 4 * len(letters)
        x = W // 2 - total / 2
        for i, ch in enumerate(letters):
            w = f.size(ch)[0]
            text(ch, 92, (x + w / 2, 205 + math.sin(t * 3 + i) * 3), col=pal[i % 6], ol=(255, 255, 255), ow=5)
            x += w + 4
        text("MATCH", 74, (W // 2, 290), col=(255, 140, 60), ol=(255, 255, 255), ow=5)
        rrect(screen, (150, 40, 120), (W // 2 - 190, 340, 380, 62), 14)
        rrect(screen, (255, 90, 170), (W // 2 - 190, 334, 380, 62), 14)
        rrect(screen, (255, 255, 255), (W // 2 - 190, 334, 380, 62), 14, 3)
        text("ADVENTURE", 40, (W // 2, 366), col=(255, 240, 150), ol=(140, 30, 110), ow=3)
        # oynat dugmesi
        pul = 1 + 0.04 * math.sin(t * 4)
        c = self.PLAY_C
        r = int(66 * pul)
        pygame.draw.circle(screen, (30, 110, 30), (c[0], c[1] + 7), r + 8)
        pygame.draw.circle(screen, (255, 255, 255), c, r + 8)
        pygame.draw.circle(screen, (70, 180, 40), c, r)
        pygame.draw.circle(screen, (120, 225, 70), (c[0], c[1] - 4), int(r * 0.86))
        arect((c[0] - 40, c[1] - 56, 80, 36), (255, 255, 255, 90), 18)
        pygame.draw.polygon(screen, (255, 255, 255), [(c[0] - 18, c[1] - 30), (c[0] - 18, c[1] + 30), (c[0] + 32, c[1])])
        text("Başlamak için dokun", 22, (W // 2, 690), ol=(120, 40, 100))
        # sifirla
        mp = pygame.mouse.get_pos()
        lab = "Emin misin? Tekrar dokun" if self.reset_t > 0 else "İlerlemeyi Sıfırla"
        jelly_button(self.RESET, (190, 80, 110) if self.reset_t > 0 else (120, 90, 170), lab, 18, self.RESET.collidepoint(mp))
        jelly_button(self.EXIT, (225, 70, 90), "Çıkış", 22, self.EXIT.collidepoint(mp))
        rrect(screen, (20, 20, 20), (6, 6, 92, 34), 8)
        text("FPS: %d" % int(clock.get_fps()), 20, (52, 23), ol=(0, 0, 0), ow=0)


# ----------------------------------------------------------------------------
#  ANA DONGU
# ----------------------------------------------------------------------------
def main():
    state = "title"
    title = TitleScreen()
    mp = None
    lvl = None
    fade = 1.0
    cur_level = 1
    start_music()

    def goto(s):
        nonlocal state, fade, mp, title
        state = s; fade = 1.0
        if s == "map":
            mp = MapScreen()
        elif s == "title":
            title = TitleScreen()

    while True:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        for raw in pygame.event.get():
            ev = conv_event(raw)
            if raw.type == pygame.MOUSEBUTTONDOWN and raw.button == 1 and XBTN.collidepoint(raw.pos):
                CONFIRM[0] = True
                continue
            if CONFIRM[0]:
                if ev.type == pygame.QUIT:
                    save_game(); pygame.quit(); sys.exit()
                elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                    yes, no = confirm_rects()
                    if yes.collidepoint(ev.pos):
                        save_game(); pygame.quit(); sys.exit()
                    if no.collidepoint(ev.pos):
                        CONFIRM[0] = False
                elif ev.type == pygame.KEYDOWN:
                    if ev.key in (pygame.K_RETURN, pygame.K_y):
                        save_game(); pygame.quit(); sys.exit()
                    if ev.key in (pygame.K_ESCAPE, pygame.K_n):
                        CONFIRM[0] = False
                continue
            if ev.type == pygame.QUIT:
                save_game(); pygame.quit(); sys.exit()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                set_display(not FULL); continue
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
                set_muted(not DATA.get("muted")); continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and SPK.collidepoint(ev.pos):
                set_muted(not DATA.get("muted")); continue
            act = None
            if state == "title":
                act = title.handle_event(ev)
                if act: sfx("click")
                if act == "map": goto("map")
                elif act == "quit":
                    save_game(); pygame.quit(); sys.exit()
            elif state == "map":
                act = mp.handle_event(ev)
                if act: sfx("click")
                if act == "title": goto("title")
                elif isinstance(act, tuple) and act[0] == "play":
                    cur_level = act[1]; lvl = LevelPlay(cur_level); state = "level"; fade = 1.0
            elif state == "level":
                act = lvl.handle_event(ev)
                if act: sfx("click")
                if act == "map":
                    goto("map")
                    mp.focus(min(DATA["unlocked"], max(1, cur_level)))
                elif act == "quit":
                    save_game(); pygame.quit(); sys.exit()
                elif act == "retry":
                    lvl = LevelPlay(cur_level); fade = 1.0
                elif act == "next":
                    cur_level = min(NUM_LEVELS, cur_level + 1)
                    lvl = LevelPlay(cur_level); fade = 1.0

        if state == "title":
            title.update(dt); title.draw()
        elif state == "map":
            mp.update(dt); mp.draw()
        else:
            lvl.update(dt); lvl.draw()

        draw_speaker()
        if CONFIRM[0]:
            draw_confirm()
        if fade > 0:
            ov = pygame.Surface((W, H)); ov.fill((30, 10, 50)); ov.set_alpha(int(255 * fade))
            screen.blit(ov, (0, 0))
            fade = max(0.0, fade - dt * 3.2)
        present()
        pygame.display.flip()


if __name__ == "__main__":
    main()