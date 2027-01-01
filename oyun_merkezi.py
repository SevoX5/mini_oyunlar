"""
OYUN MERKEZİ  -  Kayıt ol / Giriş yap  ->  oyun ikonları  ->  oyunu başlat

çalıştırmak için unutma://diğer sürümlerde çalışmıyor 
py -3.12 oyun_merkezi.py

Bu dosya, aşağıdaki oyun dosyalarıyla AYNI KLASÖRDE olmalı:
    neon_storm.py     siber_kacis.py     flappy_bird.py     seker_oyunu.py
    kizil_pelerin.py  ates_su.py         altın_al.py        golge_kule.py
Kullanıcılar 'kullanicilar.json' dosyasında saklanır (şifreler karıştırılarak / hash'lenerek).

Aynı klasörde olması gerekenler:
    ayarlar.py  temalar.py  oyun_baslatici.py  (neon_storm.py  siber_kacis.py)
Ayarlar 'ayarlar.json' dosyasında, kullanıcıya özel saklanır.

YENİ OYUN EKLEMEK İÇİN: OYUNLAR listesine bir satır ekle (kimlik, dosya, renk),
sonra ikon_olustur() içine o kimlik için bir ikon ve OYUN_YEDEK içine başlık/açıklama ekle.
Menüde aynı anda 3 kart görünür; fazlası için yanlardaki oklar (veya ← → tuşları,
fare tekerleği) ile oyunlar arasında gidip gelinir.
"""
import array
import hashlib
import json
import math
import os
import random
import secrets
import subprocess
import sys
import time
import types

import pygame

import ayarlar
import temalar
from ayarlar import t

GENISLIK, YUKSEKLIK = 1100, 720                       # MANTIKSAL çözünürlük (çizimler hep bu boyuta göre yapılır)
MIN_GENISLIK, MIN_YUKSEKLIK = 640, 420                # pencerenin küçülebileceği en küçük boyut
KARE_HIZI = 60                                        # saniyedeki kare sayısı
KLASOR = os.path.dirname(os.path.abspath(__file__))   # bu dosyanın bulunduğu klasör
VERITABANI = os.path.join(KLASOR, "kullanicilar.json")  # kullanıcıların saklandığı dosya

TURKUAZ = (0, 235, 255)
PEMBE = (255, 50, 150)
SARI = (255, 225, 70)
YESIL = (80, 255, 150)
TURUNCU = (255, 140, 40)
MOR = (175, 95, 255)
KIRMIZI = (255, 80, 90)
BEYAZ = (255, 255, 255)
SEKER = (255, 130, 220)                               # şeker oyununun kart rengi
KIZIL = (235, 65, 65)                                 # Kızıl Pelerin kart rengi
ATES = (255, 105, 55)                                 # Ateş ve Su kart rengi
ALTIN = (255, 190, 40)                                # Altın Al kart rengi
GOLGE = (150, 110, 255)                               # Gölge Kule kart rengi

OYUNLAR = [
    dict(kimlik="neon", dosya="neon_storm.py", renk=TURKUAZ),
    dict(kimlik="siber", dosya="siber_kacis.py", renk=PEMBE,
         rekor="siber_kacis_rekor.txt"),
    dict(kimlik="flappy", dosya="flappy_bird.py", renk=SARI),
    # dogrudan=True: oyun_baslatici.py (tuş ayarı katmanı) kullanılmadan doğrudan çalıştırılır
    dict(kimlik="seker", dosya="seker_oyunu.py", renk=SEKER, dogrudan=True),
    dict(kimlik="kizil", dosya="kizil_pelerin.py", renk=KIZIL, dogrudan=True),
    dict(kimlik="atessu", dosya="ates_su.py", renk=ATES, dogrudan=True),
    dict(kimlik="altin", dosya="altın_al.py", renk=ALTIN, dogrudan=True),
    dict(kimlik="golge", dosya="golge_kule.py", renk=GOLGE, dogrudan=True),
]
AYAR = ayarlar.AyarDeposu()                           # kullanıcıya özel ayarlar (ayarlar.json)

# Kart yerleşimi: aynı anda GORUNEN kart görünür, geri kalanı oklarla kaydırılır
KART_GEN, KART_BOSLUK, KART_Y, KART_YUK = 300, 24, 215, 380
GORUNEN = 3

pygame.mixer.pre_init(44100, -16, 1, 512)             # ses sistemi: pygame.init'ten ÖNCE ayarlanmalı
pygame.init()
pygame.key.start_text_input()                         # Türkçe karakterli yazı girişi (TEXTINPUT olayı) için
ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK), pygame.RESIZABLE)   # RESIZABLE: fareyle boyutlanır
pygame.display.set_caption(t("app.baslik"))
try:                                                  # pencere çok küçülmesin (pygame 2.x)
    from pygame._sdl2.video import Window
    Window.from_display_module().minimum_size = (MIN_GENISLIK, MIN_YUKSEKLIK)
except Exception:
    pass
saat = pygame.time.Clock()
tuval = pygame.Surface((GENISLIK, YUKSEKLIK))         # her şeyin önce çizildiği (sabit boyutlu) yüzey
YAZI_TIPI = "dejavusansmono,consolas,couriernew,monospace"
yazi_k = pygame.font.SysFont(YAZI_TIPI, 15, bold=True)   # küçük
yazi_o = pygame.font.SysFont(YAZI_TIPI, 20, bold=True)   # orta
yazi_b = pygame.font.SysFont(YAZI_TIPI, 32, bold=True)   # büyük
yazi_xb = pygame.font.SysFont(YAZI_TIPI, 64, bold=True)  # çok büyük (başlık)


# ----------------------------------------------------------------- sesler
_sesler = {}   # ad -> pygame.mixer.Sound


def ses_uret(frekanslar, sure, seviye=0.35, azalma=7.0):
    """Verilen frekansları sırayla çalan kısa, sönümlü bir ses üretir (dosya gerekmez)."""
    hz, bicim, kanal = pygame.mixer.get_init()
    n = int(hz * sure)
    veri = array.array("h")
    faz = 0.0
    for i in range(n):
        f = frekanslar[min(len(frekanslar) - 1, i * len(frekanslar) // n)]
        faz += math.tau * f / hz                       # faz biriktirme: frekans değişirken "çıt" olmaz
        zarf = math.exp(-azalma * i / n) * min(1.0, i / 80)   # hızlı giriş, yumuşak sönüş
        ornek = int(32767 * seviye * zarf * math.sin(faz))
        veri.extend([ornek] * kanal)
    return pygame.mixer.Sound(buffer=veri.tobytes())


def sesleri_hazirla():
    """Tüm menü seslerini üretir. Ses kartı yoksa sessizce atlar (oyun yine çalışır)."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(44100, -16, 1, 512)
        if pygame.mixer.get_init()[1] != -16:          # sadece 16 bit işaretli formatı destekliyoruz
            return
        _sesler["tik"] = ses_uret([1300, 850], 0.07)                   # genel tıklama
        _sesler["oyna"] = ses_uret([520, 780, 1040], 0.22, 0.35, 4.0)  # oyun başlatma
        _sesler["basari"] = ses_uret([660, 880, 1320], 0.30, 0.35, 4.5)
        _sesler["hata"] = ses_uret([220, 165], 0.25, 0.4, 3.5)
    except Exception:
        _sesler.clear()


def ses_cal(ad):
    """Adı verilen sesi çalar (ses yoksa hiçbir şey yapmaz)."""
    ses = _sesler.get(ad)
    if ses and AYAR.al("ses"):
        ses.play()


sesleri_hazirla()


# ----------------------------------------------------------------- oyun yazıları (yedekli)
# ayarlar.py içindeki dil dosyasında "oyun.<kimlik>.baslik / aciklama" anahtarı yoksa
# (yeni eklenen oyunlar için) buradaki yedek metinler kullanılır.
OYUN_YEDEK = {
    "seker": {
        "baslik": {"tr": "ŞEKER PATLAT", "en": "CANDY MATCH"},
        "aciklama": {"tr": "Şekerleri eşleştir, bölümleri geç, yıldız topla ve haritada ilerle.",
                     "en": "Match candies, clear levels, collect stars and travel the map."},
    },
    "kizil": {
        "baslik": {"tr": "KIZIL PELERİN", "en": "RED CAPE"},
        "aciklama": {"tr": "Kadim ormanda canavarları yen, varilleri kır, altın topla ve yeni silahların kilidini aç.",
                     "en": "Defeat monsters in the ancient forest, smash barrels, collect gold and unlock new weapons."},
    },
    "atessu": {
        "baslik": {"tr": "ATEŞ VE SU", "en": "FIRE & WATER"},
        "aciklama": {"tr": "İki karakteri birlikte yönet, tuzaklardan kaçın ve ikisi de kapıya ulaşsın.",
                     "en": "Control both heroes together, avoid the traps and get them both to the doors."},
    },
    "altin": {
        "baslik": {"tr": "ALTIN AL", "en": "GRAB THE GOLD"},
        "aciklama": {"tr": "Altınları topla, engellerden kaç ve en yüksek skoru yap.",
                     "en": "Collect the gold, dodge the obstacles and beat the high score."},
    },
    "golge": {
        "baslik": {"tr": "GÖLGE KULE", "en": "SHADOW TOWER"},
        "aciklama": {"tr": "Gölgelerin kulesine meydan oku, tehlikeleri aş ve zirveye ulaş.",
                     "en": "Take on the tower of shadows, overcome the dangers and reach the top."},
    },
}


def oyun_metni(kimlik, alan):
    """Oyunun başlık/açıklamasını döndürür: önce dil dosyası, yoksa yedek metin."""
    anahtar = "oyun." + kimlik + "." + alan
    try:
        metin = t(anahtar)
    except Exception:
        metin = anahtar
    if metin and anahtar not in str(metin):
        return metin
    yedek = OYUN_YEDEK.get(kimlik, {}).get(alan)
    if yedek:
        try:
            dil = str(AYAR.al("dil")).lower()
        except Exception:
            dil = "tr"
        return yedek["en" if dil.startswith("en") else "tr"]
    return anahtar


# ----------------------------------------------------------------- kullanıcı veritabanı
def veritabani_yukle():
    """kullanicilar.json dosyasını okur; yoksa ya da bozuksa boş sözlük döndürür."""
    try:
        with open(VERITABANI, encoding="utf-8") as dosya:
            return json.load(dosya)
    except Exception:
        return {}


def veritabani_kaydet(veri):
    """Kullanıcı sözlüğünü kullanicilar.json dosyasına yazar."""
    gecici = VERITABANI + ".tmp"
    with open(gecici, "w", encoding="utf-8") as dosya:
        json.dump(veri, dosya, ensure_ascii=False, indent=2)
    os.replace(gecici, VERITABANI)                    # yazma yarıda kesilse bile hesaplar bozulmaz


def sifre_karistir(sifre, tuz_hex):
    """Şifreyi 'tuz' ile PBKDF2 yöntemiyle geri döndürülemez şekilde karıştırır (hash)."""
    return hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), bytes.fromhex(tuz_hex), 150_000).hex()


def kayit_ol(kullanici_adi, sifre, sifre_tekrar):
    """Yeni kullanıcı kaydeder. Döner: (başarılı mı, mesaj, kullanıcı adı)"""
    kullanici_adi = kullanici_adi.strip()
    if len(kullanici_adi) < 3:
        return False, "hata.ad_kisa", None
    if len(kullanici_adi) > 16:
        return False, "hata.ad_uzun", None
    if len(sifre) < 6:
        return False, "hata.sifre_kisa", None
    if sifre != sifre_tekrar:
        return False, "hata.sifre_uyusmuyor", None
    veri = veritabani_yukle()
    if kullanici_adi.lower() in veri:                 # büyük/küçük harf fark etmeden aynı ad var mı?
        return False, "hata.ad_alinmis", None
    tuz = secrets.token_hex(16)                       # her kullanıcıya özel rastgele tuz
    veri[kullanici_adi.lower()] = dict(ad=kullanici_adi, tuz=tuz, karisim=sifre_karistir(sifre, tuz),
                                       olusturma=int(time.time()))
    try:
        veritabani_kaydet(veri)
    except OSError:
        return False, "hata.yazilamadi", None
    return True, "ok.kayit", kullanici_adi


def giris_yap(kullanici_adi, sifre):
    """Kullanıcı adı ve şifreyi kontrol eder. Döner: (başarılı mı, mesaj, kullanıcı adı)"""
    kayit = veritabani_yukle().get(kullanici_adi.strip().lower())
    if kayit:   # eski sürümde kaydedilmiş hesaplar (name/salt/hash alanları) da çalışsın
        tuz = kayit.get("tuz", kayit.get("salt"))
        karisim = kayit.get("karisim", kayit.get("hash"))
        ad = kayit.get("ad", kayit.get("name"))
    if not kayit or not secrets.compare_digest(karisim, sifre_karistir(sifre, tuz)):
        return False, "hata.giris", None
    return True, "ok.giris", ad


def kullanici_adi_degistir(eski_ad, yeni_ad):
    """Hesabın görünen/giriş adını değiştirir; şifre ve diğer hesap verileri aynen korunur.
    Döner: (başarılı mı, mesaj anahtarı, yeni ad)"""
    yeni_ad = yeni_ad.strip()
    if len(yeni_ad) < 3:
        return False, "hata.ad_kisa", None
    if len(yeni_ad) > 16:
        return False, "hata.ad_uzun", None
    veri = veritabani_yukle()
    eski_k, yeni_k = eski_ad.lower(), yeni_ad.lower()
    kayit = veri.get(eski_k)
    if not kayit:
        return False, "hata.hesap_yok", None
    if yeni_k != eski_k and yeni_k in veri:
        return False, "hata.ad_alinmis", None
    kayit = dict(kayit)
    kayit["ad"] = yeni_ad
    if "name" in kayit:                               # eski sürüm alanı varsa o da güncellensin
        kayit["name"] = yeni_ad
    del veri[eski_k]
    veri[yeni_k] = kayit
    try:
        veritabani_kaydet(veri)
    except OSError:
        return False, "hata.yazilamadi", None
    return True, "ok.profil", yeni_ad


# ----------------------------------------------------------------- çizim yardımcıları
_parlama_onbellek = {}   # (renk, yarıçap) -> hazır parlama resmi


def parlama_sprite_olustur(renk, yaricap):
    """Merkezden dışa doğru sönen yumuşak ışık topu resmi üretir."""
    anahtar = (renk, yaricap)
    if anahtar not in _parlama_onbellek:
        yuzey = pygame.Surface((yaricap * 2, yaricap * 2))
        for i in range(yaricap, 0, -1):
            katsayi = (1 - i / yaricap) ** 2
            pygame.draw.circle(yuzey, tuple(int(c * katsayi) for c in renk), (yaricap, yaricap), i)
        _parlama_onbellek[anahtar] = yuzey
    return _parlama_onbellek[anahtar]


def parlama_ciz(yuzey, renk, konum, yaricap):
    """Verilen konuma neon parıltısı çizer."""
    yaricap = max(3, min(220, int(yaricap)))
    yuzey.blit(parlama_sprite_olustur(tuple(renk), yaricap), (int(konum[0] - yaricap), int(konum[1] - yaricap)),
               special_flags=pygame.BLEND_ADD)


def cokgen_ciz(yuzey, renk, noktalar, konum, aci=0.0, kalinlik=2):
    """Merkeze göre noktalardan çokgeni döndürüp çizer."""
    cos_a, sin_a = math.cos(aci), math.sin(aci)
    pygame.draw.polygon(yuzey, renk, [(konum[0] + x * cos_a - y * sin_a, konum[1] + x * sin_a + y * cos_a)
                                      for x, y in noktalar], kalinlik)


def duzgun_cokgen(kenar_sayisi, yaricap):
    """Düzgün n-gen köşe noktalarını döndürür."""
    return [(yaricap * math.cos(i * math.tau / kenar_sayisi), yaricap * math.sin(i * math.tau / kenar_sayisi))
            for i in range(kenar_sayisi)]


def yazi_yaz(font, metin, renk, konum, ortala=False, seffaflik=255, yuzey=None):
    """Gölgeli yazı yazar. 'ortala' True ise konum yazının merkezidir."""
    hedef = yuzey or tuval
    resim = font.render(metin, True, renk)
    resim.set_alpha(seffaflik)
    alan = resim.get_rect(center=konum) if ortala else resim.get_rect(topleft=konum)
    golge = font.render(metin, True, (0, 0, 0))
    golge.set_alpha(seffaflik)
    hedef.blit(golge, alan.move(2, 2))
    hedef.blit(resim, alan)
    return alan


def satirlara_bol(metin, font, genislik):
    """Uzun metni verilen piksel genişliğine sığacak satırlara böler."""
    satirlar, anlik = [], ""
    for kelime in metin.split():
        deneme = (anlik + " " + kelime).strip()
        if font.size(deneme)[0] <= genislik:
            anlik = deneme
        else:
            satirlar.append(anlik)
            anlik = kelime
    return satirlar + [anlik]


def panel_ciz(dikdortgen, seffaflik=215, renk=(14, 10, 34)):
    """Yarı saydam koyu panel (kart arka planı) çizer."""
    yuzey = pygame.Surface(dikdortgen.size, pygame.SRCALPHA)
    yuzey.fill((*renk, seffaflik))
    tuval.blit(yuzey, dikdortgen.topleft)


def karart(renk, katsayi):
    """Rengi koyulaştırır (katsayi 0-1 arası)."""
    return tuple(int(c * katsayi) for c in renk)



def ikon_olustur(oyun_kimligi, boyut=(300, 190)):
    """Oyun kartlarının üstündeki ikon resmini kodla çizer (resim dosyası gerekmez)."""
    genislik, yukseklik = boyut
    yuzey = pygame.Surface(boyut)
    uretici = random.Random(3)                         # sabit tohum: ikon hep aynı görünür
    if oyun_kimligi == "neon":                         # Neon Storm: uzay gemisi, düşmanlar, yıldızlar
        yuzey.fill((6, 4, 20))
        for _ in range(60):
            parlaklik = uretici.randint(70, 220)
            yuzey.fill((parlaklik, parlaklik, 255), (uretici.randint(0, genislik), uretici.randint(0, yukseklik), 2, uretici.randint(2, 5)))
        for x, y in ((70, 40), (150, 28), (230, 50), (110, 70), (200, 80)):    # pembe düşmanlar
            parlama_ciz(yuzey, PEMBE, (x, y), 30)
            cokgen_ciz(yuzey, PEMBE, [(0, 14), (14, -12), (-14, -12)], (x, y), 0, 3)
        for x in (150, 120, 180):                                              # mermiler
            pygame.draw.line(yuzey, TURKUAZ, (x, 120 if x == 150 else 135), (x, 98 if x == 150 else 115), 4)
            parlama_ciz(yuzey, TURKUAZ, (x, 110), 14)
        parlama_ciz(yuzey, TURKUAZ, (150, 150), 60)                            # oyuncunun gemisi
        cokgen_ciz(yuzey, TURKUAZ, [(0, -24), (18, 18), (0, 9), (-18, 18)], (150, 150), 0, 3)
        parlama_ciz(yuzey, TURUNCU, (150, 176), 16)
        
    elif oyun_kimligi == "flappy":
        # Flappy Bird: gökyüzü, borular ve kuş
        yuzey.fill((80, 190, 245))

        # Bulutlar
        for x, y in ((45, 35), (220, 55), (140, 100)):
            pygame.draw.circle(yuzey, BEYAZ, (x, y), 15)
            pygame.draw.circle(yuzey, BEYAZ, (x + 18, y - 5), 19)
            pygame.draw.circle(yuzey, BEYAZ, (x + 35, y), 14)

        # Üst boru
        pygame.draw.rect(yuzey, (40, 190, 75), (225, 0, 38, 65))
        pygame.draw.rect(yuzey, (20, 130, 50), (225, 0, 38, 65), 3)
        pygame.draw.rect(yuzey, (40, 190, 75), (218, 55, 52, 14))
        pygame.draw.rect(yuzey, (20, 130, 50), (218, 55, 52, 14), 3)

        # Alt boru
        pygame.draw.rect(yuzey, (40, 190, 75), (225, 125, 38, 65))
        pygame.draw.rect(yuzey, (20, 130, 50), (225, 125, 38, 65), 3)
        pygame.draw.rect(yuzey, (40, 190, 75), (218, 125, 52, 14))
        pygame.draw.rect(yuzey, (20, 130, 50), (218, 125, 52, 14), 3)

        # Kuş
        pygame.draw.circle(yuzey, SARI, (125, 95), 24)
        pygame.draw.circle(yuzey, (230, 160, 20), (125, 95), 24, 2)
        pygame.draw.circle(yuzey, BEYAZ, (135, 86), 9)
        pygame.draw.circle(yuzey, (10, 10, 20), (138, 86), 4)
        pygame.draw.polygon(yuzey, TURUNCU, [
            (147, 96), (169, 103), (147, 109)
        ])
        pygame.draw.ellipse(yuzey, (245, 180, 30), (105, 98, 23, 12))

        # Zemin
        pygame.draw.rect(yuzey, (220, 190, 100), (0, 175, genislik, 15))
        pygame.draw.rect(yuzey, (60, 180, 70), (0, 175, genislik, 5))

    elif oyun_kimligi == "seker":                      # Şeker Patlat: pembe gökyüzü, tahta ve şekerler
        for y in range(yukseklik):                     # gökyüzü geçişi (mavi -> pembe)
            k = y / yukseklik
            pygame.draw.line(yuzey, (int(120 + 135 * k), int(200 - 15 * k), int(255 - 30 * k)), (0, y), (genislik, y))
        yildiz = []
        for i in range(10):                            # küçük yıldız köşeleri
            r = 9 if i % 2 == 0 else 4
            yildiz.append((r * math.cos(-math.pi / 2 + i * math.pi / 5), r * math.sin(-math.pi / 2 + i * math.pi / 5)))
        for x, y in ((28, 28), (272, 24), (150, 14), (22, 120), (280, 118)):
            cokgen_ciz(yuzey, SARI, yildiz, (x, y), 0, 0)
        pygame.draw.ellipse(yuzey, (110, 205, 100), (-40, 168, 210, 60))       # yeşil tepecikler
        pygame.draw.ellipse(yuzey, (90, 190, 90), (110, 174, 250, 60))
        tahta = pygame.Rect(52, 14, 196, 132)
        pygame.draw.rect(yuzey, (240, 130, 225), tahta.inflate(10, 10), border_radius=12)
        pygame.draw.rect(yuzey, (84, 48, 134), tahta)
        renkler = [(160, 80, 230), (235, 45, 60), (255, 215, 40), (50, 165, 250), (255, 150, 30), (80, 210, 90)]
        for r in range(3):
            for c in range(4):
                if (r + c) % 2:
                    pygame.draw.rect(yuzey, (104, 62, 160), (tahta.x + c * 49, tahta.y + r * 44, 49, 44))
        parlama_ciz(yuzey, (255, 255, 255), (tahta.x + 73, tahta.y + 66), 46)   # eşleşen satırın parıltısı
        for r in range(3):
            for c in range(4):
                k = (c * 2 + r * 3) % 6
                if r == 1 and c < 3:
                    k = 3                              # ortadaki satırda 3'lü eşleşme
                cx, cy = tahta.x + c * 49 + 24, tahta.y + r * 44 + 22
                renk = renkler[k]
                if k == 0:                             # yuvarlak lolipop
                    pygame.draw.circle(yuzey, karart(renk, 0.6), (cx, cy + 2), 16)
                    pygame.draw.circle(yuzey, renk, (cx, cy), 16)
                elif k == 1:                           # jelibon
                    pygame.draw.ellipse(yuzey, renk, (cx - 17, cy - 9, 34, 18))
                elif k == 2:                           # üçgen şeker
                    pygame.draw.polygon(yuzey, renk, [(cx, cy - 16), (cx + 17, cy + 13), (cx - 17, cy + 13)])
                elif k == 3:                           # halka şeker
                    pygame.draw.circle(yuzey, renk, (cx, cy), 16)
                    pygame.draw.circle(yuzey, (84, 48, 134) if (r + c) % 2 == 0 else (104, 62, 160), (cx, cy), 6)
                elif k == 4:                           # çiçek şeker
                    for a in range(6):
                        pygame.draw.circle(yuzey, renk, (int(cx + math.cos(a * 1.047) * 10), int(cy + math.sin(a * 1.047) * 10)), 7)
                    pygame.draw.circle(yuzey, (255, 200, 120), (cx, cy), 7)
                else:                                  # kare jelatin
                    pygame.draw.rect(yuzey, renk, (cx - 14, cy - 14, 28, 28), border_radius=9)
                pygame.draw.ellipse(yuzey, (255, 255, 255), (cx - 10, cy - 11, 9, 5))   # parlak nokta

    elif oyun_kimligi == "kizil":                      # Kızıl Pelerin: orman, pelerinli savaşçı, kılıç darbesi
        for y in range(yukseklik):                     # yeşil orman geçişi
            k = y / yukseklik
            pygame.draw.line(yuzey, (int(115 - 55 * k), int(190 - 60 * k), int(140 - 55 * k)), (0, y), (genislik, y))
        for x, gen in ((24, 12), (96, 16), (200, 14), (270, 12)):               # ağaç gövdeleri ve taçları
            pygame.draw.rect(yuzey, (58, 110, 76), (x, 0, gen, 150))
            pygame.draw.ellipse(yuzey, (70, 135, 90), (x - 34, 8 + x % 30, 80, 38))
        pygame.draw.rect(yuzey, (72, 50, 36), (0, 150, genislik, 40))           # toprak
        for x in range(0, genislik, 9):
            pygame.draw.rect(yuzey, (52, 36, 26), (x, 160 + (x * 7) % 24, 3, 3))
        pygame.draw.rect(yuzey, (78, 175, 62), (0, 150, genislik, 6))           # çimen
        pygame.draw.arc(yuzey, BEYAZ, (78, 78, 90, 90), -1.1, 1.0, 5)           # kavisli kılıç darbesi
        pygame.draw.arc(yuzey, (190, 230, 255), (84, 84, 78, 78), -1.0, 0.9, 2)
        pygame.draw.polygon(yuzey, (200, 35, 45), [(98, 116), (80, 132), (84, 148), (100, 142)])   # kızıl pelerin
        pygame.draw.rect(yuzey, (35, 35, 70), (97, 136, 4, 14))                 # bacaklar
        pygame.draw.rect(yuzey, (45, 45, 85), (103, 136, 4, 14))
        pygame.draw.rect(yuzey, (60, 90, 170), (96, 118, 12, 19))               # gövde
        pygame.draw.rect(yuzey, (230, 180, 140), (97, 106, 10, 11))             # kafa
        pygame.draw.rect(yuzey, (25, 20, 25), (97, 104, 10, 4))                 # saç
        pygame.draw.rect(yuzey, (40, 30, 30), (99, 114, 8, 3))                  # sakal
        pygame.draw.line(yuzey, (225, 232, 245), (108, 126), (138, 106), 3)     # kılıç
        parlama_ciz(yuzey, BEYAZ, (140, 104), 18)
        pygame.draw.ellipse(yuzey, (95, 60, 120), (198, 126, 34, 24))           # mor yaratık
        pygame.draw.ellipse(yuzey, (150, 150, 165), (206, 134, 18, 14))
        pygame.draw.rect(yuzey, (255, 230, 80), (205, 131, 5, 5))
        pygame.draw.rect(yuzey, (255, 230, 80), (220, 131, 5, 5))
        for x, y in ((165, 140), (178, 145), (250, 143)):                       # altınlar
            parlama_ciz(yuzey, SARI, (x, y), 14)
            pygame.draw.circle(yuzey, (255, 214, 64), (x, y), 5)
            pygame.draw.circle(yuzey, (200, 140, 20), (x, y), 5, 1)

    elif oyun_kimligi == "atessu":                     # Ateş ve Su: mağara, iki karakter, havuzlar, kapılar
        yuzey.fill((26, 22, 42))
        for y in range(0, yukseklik, 14):              # tuğla duvar
            for x in range((y // 14 % 2) * 20, genislik, 40):
                pygame.draw.rect(yuzey, (38, 32, 60), (x, y, 38, 12), 1)
        pygame.draw.rect(yuzey, (80, 70, 100), (0, 150, genislik, 40))          # zemin
        pygame.draw.rect(yuzey, (112, 102, 138), (0, 150, genislik, 4))
        pygame.draw.rect(yuzey, (80, 70, 100), (110, 92, 80, 10))               # havadaki platform
        pygame.draw.rect(yuzey, (112, 102, 138), (110, 92, 80, 3))
        pygame.draw.rect(yuzey, (26, 22, 42), (118, 150, 64, 14))               # zemine oyulmuş havuzlar
        pygame.draw.rect(yuzey, (255, 85, 30), (118, 153, 30, 11))              # lav
        pygame.draw.rect(yuzey, (60, 150, 255), (152, 153, 30, 11))             # su
        parlama_ciz(yuzey, (255, 85, 30), (133, 152), 22)
        parlama_ciz(yuzey, (60, 150, 255), (167, 152), 22)
        pygame.draw.rect(yuzey, (45, 12, 10), (14, 70, 34, 80))                 # ateş kapısı
        pygame.draw.rect(yuzey, ATES, (14, 70, 34, 80), 3)
        pygame.draw.rect(yuzey, (10, 18, 45), (252, 70, 34, 80))                # su kapısı
        pygame.draw.rect(yuzey, (60, 150, 255), (252, 70, 34, 80), 3)
        parlama_ciz(yuzey, ATES, (80, 130), 50)                                 # ateş karakteri
        pygame.draw.polygon(yuzey, (255, 120, 30), [(66, 128), (80, 98), (94, 128)])
        pygame.draw.ellipse(yuzey, (255, 100, 30), (66, 118, 28, 32))
        pygame.draw.ellipse(yuzey, (255, 205, 70), (72, 126, 16, 20))
        pygame.draw.rect(yuzey, BEYAZ, (73, 130, 4, 5))
        pygame.draw.rect(yuzey, BEYAZ, (81, 130, 4, 5))
        parlama_ciz(yuzey, (60, 150, 255), (220, 130), 50)                      # su karakteri
        pygame.draw.polygon(yuzey, (50, 140, 255), [(206, 128), (220, 98), (234, 128)])
        pygame.draw.ellipse(yuzey, (50, 140, 255), (206, 118, 28, 32))
        pygame.draw.ellipse(yuzey, (150, 210, 255), (212, 126, 16, 20))
        pygame.draw.rect(yuzey, BEYAZ, (213, 130, 4, 5))
        pygame.draw.rect(yuzey, BEYAZ, (221, 130, 4, 5))
        for x, renk in ((132, (255, 80, 60)), (168, (70, 160, 255))):           # elmaslar
            parlama_ciz(yuzey, renk, (x, 74), 16)
            pygame.draw.polygon(yuzey, renk, [(x, 64), (x + 7, 74), (x, 84), (x - 7, 74)])

    elif oyun_kimligi == "altin":                      # Altın Al: gece gökyüzü, düşen altınlar, sepet
        for y in range(yukseklik):
            k = y / yukseklik
            pygame.draw.line(yuzey, (int(18 + 45 * k), int(14 + 24 * k), int(42 - 22 * k)), (0, y), (genislik, y))
        for _ in range(28):                            # yıldızlar
            parlaklik = uretici.randint(90, 220)
            yuzey.fill((parlaklik, parlaklik, 255), (uretici.randint(0, genislik), uretici.randint(0, 110), 2, 2))
        for x, y, r in ((60, 30, 13), (140, 62, 15), (232, 26, 12), (196, 104, 14), (92, 112, 11), (266, 84, 10)):
            parlama_ciz(yuzey, ALTIN, (x, y), r * 3)   # düşen altın paralar
            pygame.draw.circle(yuzey, (255, 214, 64), (x, y), r)
            pygame.draw.circle(yuzey, (200, 140, 20), (x, y), r, 2)
            pygame.draw.circle(yuzey, (255, 236, 150), (x, y), max(2, r // 2), 1)
        pygame.draw.polygon(yuzey, (140, 90, 45), [(110, 148), (190, 148), (178, 186), (122, 186)])   # sepet
        pygame.draw.polygon(yuzey, (90, 55, 28), [(110, 148), (190, 148), (178, 186), (122, 186)], 3)
        for x in (132, 150, 168):
            pygame.draw.line(yuzey, (90, 55, 28), (x, 150), (x - (150 - x) // 4, 185), 2)
        pygame.draw.rect(yuzey, (170, 115, 60), (104, 142, 92, 10), border_radius=4)
        pygame.draw.rect(yuzey, (90, 55, 28), (104, 142, 92, 10), 2, border_radius=4)
        for x in (128, 150, 172):                      # sepetin içindeki altınlar
            pygame.draw.circle(yuzey, (255, 214, 64), (x, 140), 8)
            pygame.draw.circle(yuzey, (200, 140, 20), (x, 140), 8, 2)
        parlama_ciz(yuzey, ALTIN, (150, 140), 46)

    elif oyun_kimligi == "golge":                      # Gölge Kule: mor gece, ay, parlayan kule, gölgeler
        for y in range(yukseklik):
            k = y / yukseklik
            pygame.draw.line(yuzey, (int(14 + 34 * k), int(8 + 12 * k), int(32 + 40 * k)), (0, y), (genislik, y))
        for _ in range(26):
            parlaklik = uretici.randint(80, 210)
            yuzey.fill((parlaklik, parlaklik, 255), (uretici.randint(0, genislik), uretici.randint(0, 120), 2, 2))
        parlama_ciz(yuzey, (130, 120, 190), (240, 46), 44)                      # ay
        pygame.draw.circle(yuzey, (225, 225, 245), (240, 46), 16)
        pygame.draw.circle(yuzey, (190, 190, 215), (235, 42), 4)
        pygame.draw.circle(yuzey, (190, 190, 215), (245, 52), 3)
        parlama_ciz(yuzey, GOLGE, (150, 100), 96)                               # kulenin mor aurası
        pygame.draw.rect(yuzey, (10, 6, 22), (112, 112, 76, 78))                # kule gövdesi (alttan üste daralır)
        pygame.draw.rect(yuzey, (10, 6, 22), (124, 70, 52, 44))
        pygame.draw.rect(yuzey, (10, 6, 22), (136, 30, 28, 42))
        pygame.draw.polygon(yuzey, (10, 6, 22), [(130, 32), (150, 4), (170, 32)])
        for dikdortgen in ((112, 112, 76, 78), (124, 70, 52, 44), (136, 30, 28, 42)):
            pygame.draw.rect(yuzey, GOLGE, dikdortgen, 2)
        pygame.draw.polygon(yuzey, GOLGE, [(130, 32), (150, 4), (170, 32)], 2)
        for x, y, g, y2 in ((128, 126, 8, 16), (164, 126, 8, 16), (146, 144, 8, 18), (130, 82, 7, 12),
                            (163, 82, 7, 12), (146, 44, 8, 12)):                # ışıklı pencereler
            pygame.draw.rect(yuzey, SARI, (x, y, g, y2))
        pygame.draw.ellipse(yuzey, (30, 18, 52), (-20, 168, 340, 44))           # yer sisi
        for x, y in ((48, 156), (252, 150)):                                    # kırmızı gözlü gölgeler
            pygame.draw.ellipse(yuzey, (6, 4, 14), (x - 16, y - 14, 32, 26))
            pygame.draw.rect(yuzey, KIRMIZI, (x - 8, y - 7, 5, 5))
            pygame.draw.rect(yuzey, KIRMIZI, (x + 3, y - 7, 5, 5))

    else:                                              # Siber Kaçış: neon binalar, robotlar, oyuncu
        yuzey.fill((8, 8, 21))
        for x in range(0, genislik, 30):
            pygame.draw.line(yuzey, (16, 16, 40), (x, 0), (x, yukseklik))
        for y in range(0, yukseklik, 30):
            pygame.draw.line(yuzey, (16, 16, 40), (0, y), (genislik, y))
        for bina, renk in ((pygame.Rect(8, 12, 80, 60), TURKUAZ), (pygame.Rect(212, 8, 80, 70), MOR),
                           (pygame.Rect(10, 118, 90, 64), MOR), (pygame.Rect(205, 122, 85, 60), TURKUAZ)):
            for kalinlik, katsayi in ((10, 0.1), (6, 0.25)):
                pygame.draw.rect(yuzey, karart(renk, katsayi), bina.inflate(kalinlik * 2, kalinlik * 2), kalinlik)
            pygame.draw.rect(yuzey, (11, 9, 26), bina)
            pygame.draw.rect(yuzey, renk, bina, 2)
        for x, y in ((120, 40), (180, 120)):           # turuncu robotlar
            parlama_ciz(yuzey, TURUNCU, (x, y), 34)
            cokgen_ciz(yuzey, TURUNCU, duzgun_cokgen(6, 15), (x, y), 0.3, 3)
            pygame.draw.line(yuzey, TURUNCU, (x, y), (x + 20, y + 6), 4)
        parlama_ciz(yuzey, TURKUAZ, (150, 92), 44)     # oyuncu
        pygame.draw.circle(yuzey, (8, 28, 44), (150, 92), 13)
        pygame.draw.circle(yuzey, TURKUAZ, (150, 92), 13, 3)
        pygame.draw.line(yuzey, TURKUAZ, (150, 92), (178, 80), 6)
        pygame.draw.line(yuzey, SARI, (186, 76), (240, 54), 2)
        parlama_ciz(yuzey, SARI, (186, 76), 12)
        parlama_ciz(yuzey, YESIL, (270, 160), 18)
    return yuzey


# ----------------------------------------------------------------- uygulama
class Uygulama:
    """Giriş/kayıt ekranını, oyun menüsünü ve oyun başlatmayı yöneten ana sınıf."""

    def __init__(self):
        self.durum = "giris"            # "giris" (giriş/kayıt) | "menu" (oyun kartları) | "oyun_acik"
        self.mod = "giris"              # giriş ekranındaki sekme: "giris" | "kayit"
        self.degerler = ["", "", ""]    # yazılan metinler: [kullanıcı adı, şifre, şifre tekrar]
        self.odak = 0                   # hangi giriş kutusu seçili (0, 1, 2)
        self.sifre_goster = False       # "Şifreyi göster" kutusu işaretli mi
        self.mesaj = ("", BEYAZ)        # giriş ekranındaki hata / bilgi mesajı: (metin, renk)
        self.kullanici = None           # giriş yapmış kullanıcının adı
        self.zaman = 0.0                # animasyonlar için geçen toplam süre
        self.fare = (0, 0)              # son fare konumu (MANTIKSAL koordinat; üzerine gelme efektleri için)
        self.fx = self.fy = 1.0         # büyük tuvalin pencereye göre ölçek oranları
        self.ofset = (0, 0)             # 1100x720'lik oyun alanının büyük tuval içindeki sol-üst konumu
        self.buyuk = None               # pencerenin TAMAMINI kaplayan tuval (arka plan buraya çizilir)
        self.surec = None               # çalışan oyunun işlemi (subprocess)
        self.acik_oyun = None           # şu an açık olan oyunun bilgisi
        self.bildirim = ("", 0.0, BEYAZ)  # alttaki geçici bildirim: (metin, kalan süre, renk)
        self.ikonlar = {o["kimlik"]: ikon_olustur(o["kimlik"]) for o in OYUNLAR}
        self.uzerinde = [0.0] * (len(OYUNLAR) + 1)    # her kartın "üzerine gelme" animasyon oranı (0-1)
        self.kay = 0.0                  # kart şeridinin şu anki (animasyonlu) kaydırma konumu
        self.kay_hedef = 0              # oklarla gidilmek istenen kaydırma konumu (kaçıncı karttan başlasın)
        self.bg_zaman = 0.0             # tema animasyonu için süre (ayardan kapatılınca durur)
        cizim = types.SimpleNamespace(      # ayarlar.py'nin kullandığı çizim/olay yardımcıları
            yazi=yazi_yaz, panel=panel_ciz, parlama=parlama_ciz, dugme=self.dugme_ciz, ses=ses_cal,
            fk=yazi_k, fo=yazi_o, fb=yazi_b, tuval=lambda: tuval, fare=lambda: self.fare,
            mantiksal=self.mantiksal, kullanici=lambda: self.kullanici, kullanici_ata=self.kullanici_ata,
            adi_degistir=kullanici_adi_degistir, tam_ekran=pygame.display.toggle_fullscreen,
            geri=self.ayarlardan_don, dil_degisti=self.dil_degisti)
        self.ayarlar_ekrani = ayarlar.AyarlarEkrani(AYAR, cizim, temalar)

    # --- pencere boyutlandırma
    def mantiksal(self, konum):
        """Pencere (piksel) koordinatını 1100x720'lik oyun alanının koordinatına çevirir.
        Böylece pencere ne kadar büyük/küçük olursa olsun tıklamalar doğru yere denk gelir."""
        return (int(konum[0] / self.fx - self.ofset[0]), int(konum[1] / self.fy - self.ofset[1]))

    def tuval_hazirla(self):
        """Pencere boyutuna göre büyük tuvali hazırlar. Arayüz (1100x720) bunun ortasındaki bir alt yüzeye
        çizilir; arka plan ise tuvalin tamamına çizilir, böylece yanlarda/üstte siyah boşluk kalmaz.
        Pencere simge durumundaysa False döner."""
        global tuval
        pencere = pygame.display.get_surface()
        pw, ph = pencere.get_size()
        if pw < 2 or ph < 2:
            return False
        oran = min(pw / GENISLIK, ph / YUKSEKLIK)
        gen = max(GENISLIK, math.ceil(pw / oran))
        yuk = max(YUKSEKLIK, math.ceil(ph / oran))
        if self.buyuk is None or self.buyuk.get_size() != (gen, yuk):
            self.buyuk = pygame.Surface((gen, yuk))
        self.ofset = ((gen - GENISLIK) // 2, (yuk - YUKSEKLIK) // 2)
        self.fx, self.fy = pw / gen, ph / yuk
        tuval = self.buyuk.subsurface(pygame.Rect(self.ofset, (GENISLIK, YUKSEKLIK)))   # tüm arayüz çizimleri buraya
        return True

    def pencereye_ciz(self):
        """Büyük tuvali pencere boyutuna ölçekleyip ekrana koyar."""
        pencere = pygame.display.get_surface()
        pw, ph = pencere.get_size()
        if self.buyuk.get_size() == (pw, ph):
            pencere.blit(self.buyuk, (0, 0))
        else:
            pencere.blit(pygame.transform.smoothscale(self.buyuk, (pw, ph)), (0, 0))

    # --- yerleşim hesapları
    def kutu_sayisi(self):
        """Giriş sekmesinde 2, kayıt sekmesinde 3 kutu var."""
        return 2 if self.mod == "giris" else 3

    def giris_yerlesimi(self):
        """Giriş/kayıt ekranındaki tüm elemanların dikdörtgenlerini hesaplar (çizim ve tıklama aynısını kullanır)."""
        n = self.kutu_sayisi()
        orta = GENISLIK // 2
        kart = pygame.Rect(orta - 235, 70, 470, 150 + n * 72 + 130)
        yerlesim = {"kart": kart}
        yerlesim["sekme_giris"] = pygame.Rect(kart.x + 35, kart.y + 88, 190, 38)
        yerlesim["sekme_kayit"] = pygame.Rect(kart.x + 245, kart.y + 88, 190, 38)
        yerlesim["kutular"] = [pygame.Rect(kart.x + 35, kart.y + 165 + i * 72, 400, 40) for i in range(n)]
        y = kart.y + 165 + n * 72 - 18
        yerlesim["onay_kutusu"] = pygame.Rect(kart.x + 35, y, 18, 18)
        yerlesim["mesaj"] = (orta, y + 42)
        yerlesim["gonder"] = pygame.Rect(kart.x + 35, y + 62, 400, 46)
        return yerlesim

    def etiketler(self):
        return [t("et.kullanici"), t("et.sifre"), t("et.sifre2")][: self.kutu_sayisi()]

    # --- kart şeridi (oyun listesi) yerleşimi
    def toplam_oge(self):
        """Şeritteki toplam kart sayısı: tüm oyunlar + sondaki 'yakında' kartı."""
        return len(OYUNLAR) + 1

    def en_fazla_kaydirma(self):
        """Şerit en fazla kaç kart kaydırılabilir (0 ise tüm kartlar zaten sığıyor, ok gösterilmez)."""
        return max(0, self.toplam_oge() - GORUNEN)

    def kart_dikdortgenleri(self):
        """Şeritteki TÜM kartların dikdörtgenleri (şu anki kaydırma konumuna göre; ekran dışında kalanlar da dahil)."""
        adim = KART_GEN + KART_BOSLUK
        baslangic_x = (GENISLIK - (GORUNEN * KART_GEN + (GORUNEN - 1) * KART_BOSLUK)) // 2
        return [pygame.Rect(int(baslangic_x + (i - self.kay) * adim), KART_Y, KART_GEN, KART_YUK)
                for i in range(self.toplam_oge())]

    def kart_alani(self):
        """Kartların görünür olduğu pencere (kaydırırken dışarı taşan kısımlar kesilir)."""
        return pygame.Rect(66, KART_Y - 40, GENISLIK - 132, KART_YUK + 80)

    def sol_ok_dikdortgeni(self):
        return pygame.Rect(10, KART_Y + KART_YUK // 2 - 45, 46, 90)

    def sag_ok_dikdortgeni(self):
        return pygame.Rect(GENISLIK - 56, KART_Y + KART_YUK // 2 - 45, 46, 90)

    def nokta_dikdortgenleri(self):
        """Kart şeridinin altındaki sayfa noktaları (kaç konum varsa o kadar)."""
        n = self.en_fazla_kaydirma() + 1
        if n <= 1:
            return []
        toplam = n * 14 + (n - 1) * 12
        x0 = GENISLIK // 2 - toplam // 2
        return [pygame.Rect(x0 + i * 26, KART_Y + KART_YUK + 34, 14, 14) for i in range(n)]

    def kaydir(self, yon):
        """Kart şeridini bir kart sola (-1) ya da sağa (+1) kaydırır."""
        yeni = max(0, min(self.en_fazla_kaydirma(), self.kay_hedef + yon))
        if yeni != self.kay_hedef:
            ses_cal("tik")
            self.kay_hedef = yeni

    def cikis_dikdortgeni(self):
        return pygame.Rect(GENISLIK - 246, 24, 160, 40)

    def ayar_dikdortgeni(self):
        return pygame.Rect(GENISLIK - 70, 24, 44, 40)

    def profil_dikdortgeni(self):
        return pygame.Rect(24, 12, 340, 62)

    # --- işlemler
    def sekme_degistir(self, yeni_mod):
        """Giriş <-> Kayıt sekmesi arasında geçer."""
        if yeni_mod != self.mod:
            ses_cal("tik")
            self.mod = yeni_mod
            self.degerler[1] = self.degerler[2] = ""
            self.odak = min(self.odak, self.kutu_sayisi() - 1)
            self.mesaj = ("", BEYAZ)

    def gonder(self):
        """Gönder düğmesi / ENTER: giriş veya kayıt işlemini yapar."""
        v = self.degerler
        if self.mod == "giris":
            basarili, mesaj, ad = giris_yap(v[0], v[1])
        else:
            basarili, mesaj, ad = kayit_ol(v[0], v[1], v[2])
        if basarili:
            ses_cal("basari")
            self.kullanici_ata(ad)
            AYAR.kullanici_sec(ad)                         # bu kullanıcının dil/tema/tuş ayarlarını yükle
            self.dil_degisti()
            self.durum = "menu"
            self.degerler = ["", "", ""]
            self.mesaj = ("", BEYAZ)
            self.bildirim = (t("bildirim.giris" if self.mod == "giris" else "bildirim.kayit", ad=ad), 3.0, YESIL)
        else:
            ses_cal("hata")
            self.mesaj = (mesaj, KIRMIZI)                  # mesaj bir dil anahtarı; çizerken çevrilir

    def kullanici_ata(self, ad):
        self.kullanici = ad

    def dil_degisti(self):
        """Dil değişince pencere başlığını yeniler (tüm yazılar zaten her karede t() ile çizilir)."""
        pygame.display.set_caption(t("app.baslik"))

    def ayarlar_ac(self, sekme="genel"):
        ses_cal("tik")
        self.ayarlar_ekrani.ac(sekme)
        self.durum = "ayarlar"

    def ayarlardan_don(self):
        self.durum = "menu"

    def oyunu_baslat(self, oyun):
        """Seçilen oyunu ayrı bir işlem olarak açar; oyun kapanınca menüye dönülür."""
        yol = os.path.join(KLASOR, oyun["dosya"])
        if not os.path.exists(yol):
            ses_cal("hata")
            self.bildirim = (t("hata.dosya", dosya=oyun["dosya"]), 4.0, KIRMIZI)
            return
        try:
            baslatici = os.path.join(KLASOR, "oyun_baslatici.py")   # kullanıcının tuş ayarlarını oyuna uygular
            if os.path.exists(baslatici) and not oyun.get("dogrudan"):
                komut = [sys.executable, baslatici, yol, oyun["kimlik"]]
            else:                                                   # 'dogrudan' oyunlar (ör. şeker) kendi kontrollerini kullanır
                komut = [sys.executable, yol]
            ortam = dict(os.environ, OYUN_MERKEZI_KULLANICI=self.kullanici or "")
            self.surec = subprocess.Popen(komut, cwd=KLASOR, env=ortam)
        except OSError as hata:
            ses_cal("hata")
            self.bildirim = (t("hata.baslatilamadi", hata=hata), 4.0, KIRMIZI)
            return
        ses_cal("oyna")
        self.acik_oyun = oyun
        self.durum = "oyun_acik"

    def kapat(self):
        """Açık oyun varsa kapatıp programdan çıkar."""
        if self.surec and self.surec.poll() is None:
            self.surec.terminate()
        pygame.quit()
        sys.exit()

    # --- olaylar
    def olay_isle(self, olay):
        """Tüm pygame olaylarını duruma göre ilgili fonksiyona yönlendirir."""
        if olay.type == pygame.QUIT:
            self.kapat()
        if olay.type == pygame.MOUSEMOTION:
            self.fare = self.mantiksal(olay.pos)
        if olay.type == pygame.KEYDOWN and olay.key == pygame.K_F11:   # tam ekran aç/kapat
            pygame.display.toggle_fullscreen()
            return
        if self.durum == "giris":
            self.giris_olayi(olay)
        elif self.durum == "menu":
            self.menu_olayi(olay)
        elif self.durum == "ayarlar":
            self.ayarlar_ekrani.olay(olay)

    def giris_olayi(self, olay):
        """Giriş/kayıt ekranı: yazı yazma, TAB, ENTER ve tıklamalar."""
        n = self.kutu_sayisi()
        if olay.type == pygame.TEXTINPUT:                  # yazılan karakter (Türkçe karakterler dahil)
            harf = olay.text
            if self.odak == 0:                             # kullanıcı adında sadece harf, rakam ve _ - .
                harf = "".join(c for c in harf if c.isalnum() or c in "_-.")
                if len(self.degerler[0]) < 16:
                    self.degerler[0] += harf[: 16 - len(self.degerler[0])]
            elif len(self.degerler[self.odak]) < 32:
                self.degerler[self.odak] += harf
            self.mesaj = ("", BEYAZ)
        elif olay.type == pygame.KEYDOWN:
            if olay.key == pygame.K_BACKSPACE:
                self.degerler[self.odak] = self.degerler[self.odak][:-1]
            elif olay.key == pygame.K_TAB:
                adim = -1 if olay.mod & pygame.KMOD_SHIFT else 1
                self.odak = (self.odak + adim) % n
            elif olay.key == pygame.K_DOWN:
                self.odak = min(n - 1, self.odak + 1)
            elif olay.key == pygame.K_UP:
                self.odak = max(0, self.odak - 1)
            elif olay.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.odak < n - 1:
                    self.odak += 1                         # son kutuya gelene kadar ENTER sonraki kutuya geçer
                else:
                    self.gonder()
        elif olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
            konum = self.mantiksal(olay.pos)               # pencere koordinatı -> mantıksal koordinat
            yerlesim = self.giris_yerlesimi()
            if yerlesim["sekme_giris"].collidepoint(konum):
                self.sekme_degistir("giris")
            elif yerlesim["sekme_kayit"].collidepoint(konum):
                self.sekme_degistir("kayit")
            elif yerlesim["gonder"].collidepoint(konum):
                self.gonder()                              # sesi (başarı/hata) gonder() kendisi çalar
            elif yerlesim["onay_kutusu"].inflate(160, 10).collidepoint(konum):
                ses_cal("tik")
                self.sifre_goster = not self.sifre_goster
            else:
                for i, kutu in enumerate(yerlesim["kutular"]):
                    if kutu.collidepoint(konum):
                        if self.odak != i:
                            ses_cal("tik")
                        self.odak = i

    def menu_olayi(self, olay):
        """Oyun menüsü: karta tıklayınca oyun açılır, oklar/tekerlek/← → tuşları kartları kaydırır,
        çıkış düğmesi hesaptan çıkarır."""
        if olay.type == pygame.MOUSEWHEEL:                 # fare tekerleği: yukarı = önceki, aşağı = sonraki oyunlar
            dikey = olay.y or olay.x
            if dikey:
                self.kaydir(-1 if dikey > 0 else 1)
            return
        if olay.type == pygame.MOUSEBUTTONDOWN and olay.button == 1:
            konum = self.mantiksal(olay.pos)
            if self.ayar_dikdortgeni().collidepoint(konum):
                self.ayarlar_ac("genel")
                return
            if self.profil_dikdortgeni().collidepoint(konum):
                self.ayarlar_ac("profil")
                return
            if self.cikis_dikdortgeni().collidepoint(konum):
                ses_cal("tik")
                self.durum, self.kullanici = "giris", None
                AYAR.kullanici_sec(None)                   # çıkışta kişisel ayarlar bırakılır, genel dil/tema kalır
                self.dil_degisti()
                self.mod, self.odak = "giris", 0
                self.mesaj = ("cikis.yapildi", TURKUAZ)
                return
            if self.en_fazla_kaydirma() > 0:               # oklar ve sayfa noktaları
                if self.sol_ok_dikdortgeni().collidepoint(konum):
                    self.kaydir(-1)
                    return
                if self.sag_ok_dikdortgeni().collidepoint(konum):
                    self.kaydir(1)
                    return
                for j, nokta in enumerate(self.nokta_dikdortgenleri()):
                    if nokta.inflate(12, 12).collidepoint(konum):
                        if j != self.kay_hedef:
                            ses_cal("tik")
                        self.kay_hedef = j
                        return
            alan = self.kart_alani()
            for i, kart in enumerate(self.kart_dikdortgenleri()[: len(OYUNLAR)]):
                if kart.collidepoint(konum) and alan.collidepoint(konum):
                    self.oyunu_baslat(OYUNLAR[i])
        elif olay.type == pygame.KEYDOWN:
            if olay.key in (pygame.K_LEFT, pygame.K_a):
                self.kaydir(-1)
            elif olay.key in (pygame.K_RIGHT, pygame.K_d):
                self.kaydir(1)
            elif pygame.K_1 <= olay.key <= pygame.K_9:     # 1-9: o sıradaki oyunu doğrudan başlat
                indeks = olay.key - pygame.K_1
                if indeks < len(OYUNLAR):
                    self.oyunu_baslat(OYUNLAR[indeks])

    # --- çizim
    def arka_plan_ciz(self):
        """Seçili temayı pencerenin tamamına çizer (arayüz ortada, arka plan her yöne uzar)."""
        temalar.ciz(AYAR.al("tema"), self.buyuk, self.ofset[0], self.ofset[1], self.bg_zaman)

    def kutu_ciz(self, dikdortgen, etiket, deger, odakta, gizli):
        """Tek bir yazı giriş kutusunu çizer (şifre kutularında noktalar gösterilir)."""
        yazi_yaz(yazi_k, etiket, (150, 170, 210), (dikdortgen.x, dikdortgen.y - 20))
        pygame.draw.rect(tuval, (8, 8, 22), dikdortgen)
        kenar_renk = TURKUAZ if odakta else (70, 80, 120)
        if odakta:
            parlama_ciz(tuval, TURKUAZ, dikdortgen.center, 4)
        pygame.draw.rect(tuval, kenar_renk, dikdortgen, 2)
        gosterilen = ("•" * len(deger)) if (gizli and not self.sifre_goster) else deger
        while gosterilen and yazi_o.size(gosterilen)[0] > dikdortgen.w - 24:   # sığmıyorsa baştan kırp
            gosterilen = gosterilen[1:]
        alan = yazi_yaz(yazi_o, gosterilen, BEYAZ, (dikdortgen.x + 12, dikdortgen.y + 9))
        if odakta and int(self.zaman * 2) % 2 == 0:            # yanıp sönen imleç
            pygame.draw.rect(tuval, TURKUAZ, (alan.right + 2, dikdortgen.y + 8, 2, 24))

    def dugme_ciz(self, dikdortgen, metin, renk, uzerinde):
        """Neon düğme çizer; fare üzerindeyse parlar."""
        parlaklik = 1.0 if uzerinde else 0.75
        pygame.draw.rect(tuval, karart(renk, 0.45 if uzerinde else 0.28), dikdortgen)
        pygame.draw.rect(tuval, karart(renk, parlaklik), dikdortgen, 3)
        if uzerinde:
            parlama_ciz(tuval, renk, dikdortgen.center, dikdortgen.w // 2)
        yazi_yaz(yazi_o, metin, BEYAZ, dikdortgen.center, ortala=True)

    def giris_ciz(self):
        """Giriş / kayıt ekranını çizer."""
        yerlesim = self.giris_yerlesimi()
        kart = yerlesim["kart"]
        panel_ciz(kart, 225)
        pygame.draw.rect(tuval, TURKUAZ, kart, 2)
        yazi_yaz(yazi_b, t("app.baslik"), TURKUAZ, (kart.centerx, kart.y + 42), ortala=True)
        yazi_yaz(yazi_k, t("giris.alt"), (150, 170, 210), (kart.centerx, kart.y + 70), ortala=True)
        for anahtar, etiket, mod in (("sekme_giris", t("sekme.giris"), "giris"), ("sekme_kayit", t("sekme.kayit"), "kayit")):
            dikdortgen = yerlesim[anahtar]
            aktif = self.mod == mod
            pygame.draw.rect(tuval, TURKUAZ if aktif else (24, 24, 50), dikdortgen)
            pygame.draw.rect(tuval, TURKUAZ if aktif else (70, 80, 120), dikdortgen, 2)
            yazi_yaz(yazi_o, etiket, (5, 10, 25) if aktif else (150, 170, 210), dikdortgen.center, ortala=True)
        for i, kutu in enumerate(yerlesim["kutular"]):
            self.kutu_ciz(kutu, self.etiketler()[i], self.degerler[i], self.odak == i, i > 0)
        onay = yerlesim["onay_kutusu"]                         # "Şifreyi göster" kutusu
        pygame.draw.rect(tuval, (70, 80, 120), onay, 2)
        if self.sifre_goster:
            pygame.draw.rect(tuval, TURKUAZ, onay.inflate(-8, -8))
        yazi_yaz(yazi_k, t("sifre.goster"), (150, 170, 210), (onay.right + 10, onay.y + 1))
        metin, renk = self.mesaj
        if metin:
            yazi_yaz(yazi_k, t(metin), renk, yerlesim["mesaj"], ortala=True)
        self.dugme_ciz(yerlesim["gonder"], t("sekme.giris") if self.mod == "giris" else t("sekme.kayit"), YESIL,
                       yerlesim["gonder"].collidepoint(self.fare))
        yazi_yaz(yazi_k, t("ipucu.giris"), (100, 110, 150),
                 (kart.centerx, kart.bottom + 24), ortala=True)

    def ok_ciz(self, dikdortgen, yon):
        """Kart şeridinin yanındaki yön okunu çizer (yon: -1 sol, +1 sağ). Uçtayken sönük görünür."""
        aktif = (self.kay_hedef > 0) if yon < 0 else (self.kay_hedef < self.en_fazla_kaydirma())
        uzerinde = aktif and dikdortgen.collidepoint(self.fare)
        renk = TURKUAZ if aktif else (70, 80, 120)
        self.dugme_ciz(dikdortgen, " ", renk, uzerinde)
        nabiz = math.sin(self.zaman * 5) * 2 if aktif else 0     # aktif ok hafifçe "nabız" atar
        cx, cy = dikdortgen.centerx + yon * nabiz, dikdortgen.centery
        nokta = [(cx - yon * 8, cy - 18), (cx - yon * 8, cy + 18), (cx + yon * 10, cy)]
        pygame.draw.polygon(tuval, BEYAZ if aktif else (100, 110, 150), nokta)

    def menu_ciz(self, gecen):
        """Oyun kartlarının olduğu ana menüyü çizer."""
        parlama_ciz(tuval, ayarlar.AVATAR_RENKLER[AYAR.al("avatar") % ayarlar.AVATAR_SAYISI], (50, 44), 40)
        ayarlar.avatar_ciz(tuval, AYAR.al("avatar"), (50, 44), 24)
        yazi_yaz(yazi_k, t("menu.oyuncu"), (150, 170, 210), (88, 20))
        yazi_yaz(yazi_b, self.kullanici or "", BEYAZ, (88, 36))
        self.dugme_ciz(self.cikis_dikdortgeni(), t("menu.cikis"), KIRMIZI, self.cikis_dikdortgeni().collidepoint(self.fare))
        ayar = self.ayar_dikdortgeni()                          # ayarlar simgesi (dişli, kodla çizilir)
        uzerinde = ayar.collidepoint(self.fare)
        self.dugme_ciz(ayar, " ", TURKUAZ, uzerinde)
        dis_r = 14 + (2 if uzerinde else 0)
        for k in range(8):
            aci = k * math.pi / 4 + self.zaman * (0.8 if uzerinde else 0)
            pygame.draw.line(tuval, BEYAZ, (ayar.centerx + math.cos(aci) * (dis_r - 3), ayar.centery + math.sin(aci) * (dis_r - 3)),
                             (ayar.centerx + math.cos(aci) * (dis_r + 3), ayar.centery + math.sin(aci) * (dis_r + 3)), 4)
        pygame.draw.circle(tuval, BEYAZ, ayar.center, dis_r - 3, 3)
        pygame.draw.circle(tuval, BEYAZ, ayar.center, 4)
        for kayma, renk in ((-3, PEMBE), (3, TURKUAZ)):        # başlıkta renkli gölge (glitch hissi)
            yazi_yaz(yazi_xb, t("app.baslik"), renk, (GENISLIK // 2 + kayma, 120), ortala=True, seffaflik=140)
        yazi_yaz(yazi_xb, t("app.baslik"), BEYAZ, (GENISLIK // 2, 120), ortala=True)
        yazi_yaz(yazi_o, t("menu.sec"), (170, 190, 230), (GENISLIK // 2, 172), ortala=True)

        # kart şeridi: kaydırma animasyonu (yumuşak geçiş)
        self.kay += (self.kay_hedef - self.kay) * min(1, 10 * gecen)
        if abs(self.kay_hedef - self.kay) < 0.002:
            self.kay = float(self.kay_hedef)
        alan = self.kart_alani()
        tuval.set_clip(alan)                                    # kaydırırken taşan kartlar oklara binmesin
        for i, kart0 in enumerate(self.kart_dikdortgenleri()):
            if kart0.right < alan.left or kart0.left > alan.right:   # tamamen görünmeyen kartı çizme
                continue
            oyun_mu = i < len(OYUNLAR)                         # son kart oyun değil, "yakında" yer tutucusu
            fare_uzerinde = (oyun_mu and kart0.collidepoint(self.fare) and alan.collidepoint(self.fare)
                             and self.durum == "menu")
            self.uzerinde[i] += ((1.0 if fare_uzerinde else 0.0) - self.uzerinde[i]) * min(1, 12 * gecen)   # yumuşak geçiş
            oran = self.uzerinde[i]
            kart = kart0.move(0, -int(12 * oran))               # üzerine gelince kart hafifçe yukarı kalkar
            if oyun_mu:
                oyun = OYUNLAR[i]
                renk = oyun["renk"]
                if oran > 0.02:
                    parlama_ciz(tuval, renk, kart.center, 150 + 60 * oran)
                panel_ciz(kart, 235)
                tuval.blit(self.ikonlar[oyun["kimlik"]], (kart.x, kart.y))
                pygame.draw.line(tuval, renk, (kart.x, kart.y + 190), (kart.right, kart.y + 190), 2)
                pygame.draw.rect(tuval, karart(renk, 0.45 + 0.55 * oran), kart, 3 if oran > 0.5 else 2)
                yazi_yaz(yazi_b, oyun_metni(oyun["kimlik"], "baslik"), renk, (kart.centerx, kart.y + 222), ortala=True)
                for j, satir in enumerate(satirlara_bol(oyun_metni(oyun["kimlik"], "aciklama"), yazi_k, kart.w - 40)[:4]):
                    yazi_yaz(yazi_k, satir, (190, 200, 230), (kart.centerx, kart.y + 256 + j * 20), ortala=True)
                if oyun.get("rekor"):                           # oyunun rekor dosyası varsa göster
                    try:
                        en_iyi = open(os.path.join(KLASOR, oyun["rekor"])).read().strip()
                        metin = f"{t('menu.rekor')}: {en_iyi}"
                        gen = yazi_k.size(metin)[0]
                        rozet = pygame.Rect(kart.right - gen - 22, kart.y + 8, gen + 16, 24)
                        panel_ciz(rozet, 200)
                        pygame.draw.rect(tuval, YESIL, rozet, 1)
                        yazi_yaz(yazi_k, metin, YESIL, rozet.center, ortala=True)
                    except Exception:
                        pass
                dugme = pygame.Rect(kart.x + 40, kart.bottom - 58, kart.w - 80, 40)
                self.dugme_ciz(dugme, f"{t('menu.oyna')}  [{i + 1}]", renk, fare_uzerinde)
            else:                                               # "YAKINDA" kartı: kesik çizgili çerçeve
                panel_ciz(kart, 120)
                for x in range(kart.x, kart.right, 16):
                    pygame.draw.line(tuval, (70, 70, 110), (x, kart.y), (min(x + 8, kart.right), kart.y))
                    pygame.draw.line(tuval, (70, 70, 110), (x, kart.bottom), (min(x + 8, kart.right), kart.bottom))
                for y in range(kart.y, kart.bottom, 16):
                    pygame.draw.line(tuval, (70, 70, 110), (kart.x, y), (kart.x, min(y + 8, kart.bottom)))
                    pygame.draw.line(tuval, (70, 70, 110), (kart.right, y), (kart.right, min(y + 8, kart.bottom)))
                yazi_yaz(yazi_xb, "?", (80, 90, 130), (kart.centerx, kart.y + 130), ortala=True)
                yazi_yaz(yazi_b, t("menu.yakinda"), (110, 120, 160), (kart.centerx, kart.y + 222), ortala=True)
                yazi_yaz(yazi_k, t("menu.yeni"), (90, 100, 140), (kart.centerx, kart.y + 262), ortala=True)
        tuval.set_clip(None)

        # yan oklar ve sayfa noktaları (oyun sayısı 3'ü aşınca görünür)
        if self.en_fazla_kaydirma() > 0:
            self.ok_ciz(self.sol_ok_dikdortgeni(), -1)
            self.ok_ciz(self.sag_ok_dikdortgeni(), 1)
            for j, nokta in enumerate(self.nokta_dikdortgenleri()):
                if j == self.kay_hedef:
                    pygame.draw.circle(tuval, TURKUAZ, nokta.center, 7)
                    parlama_ciz(tuval, TURKUAZ, nokta.center, 12)
                else:
                    pygame.draw.circle(tuval, (90, 100, 140), nokta.center, 5, 2)

    def oyun_acik_ciz(self):
        """Oyun çalışırken menünün üstüne bilgi perdesi koyar."""
        perde = pygame.Surface(self.buyuk.get_size(), pygame.SRCALPHA)
        perde.fill((0, 0, 12, 200))
        self.buyuk.blit(perde, (0, 0))
        oyun = self.acik_oyun
        yazi_yaz(yazi_b, t("oyun.acik", oyun=oyun_metni(oyun["kimlik"], "baslik")), oyun["renk"], (GENISLIK // 2, YUKSEKLIK // 2 - 30), ortala=True)
        yazi_yaz(yazi_o, t("oyun.donus"), BEYAZ, (GENISLIK // 2, YUKSEKLIK // 2 + 20), ortala=True)

    def adim(self, gecen):
        """Her karede çağrılır: oyun kapandı mı bakar, ekranı çizer."""
        self.zaman += gecen
        if AYAR.al("animasyon"):
            self.bg_zaman += gecen
        if not self.tuval_hazirla():                            # pencere simge durumunda: çizme
            return
        if self.durum == "oyun_acik" and self.surec and self.surec.poll() is not None:   # oyun kapandı
            cikis_kodu = self.surec.returncode
            self.surec, self.durum = None, "menu"
            if cikis_kodu not in (0, None):
                self.bildirim = (t("hata.kapandi"), 4.0, KIRMIZI)
        self.arka_plan_ciz()
        if self.durum == "giris":
            self.giris_ciz()
        elif self.durum == "ayarlar":
            self.ayarlar_ekrani.ciz(self.bg_zaman)
        else:
            self.menu_ciz(gecen)
            if self.durum == "oyun_acik":
                self.oyun_acik_ciz()
        metin, kalan, renk = self.bildirim                      # alttaki geçici bildirim kutusu
        if kalan > 0:
            self.bildirim = (metin, kalan - gecen, renk)
            kutu = pygame.Rect(0, 0, yazi_o.size(metin)[0] + 40, 44)
            kutu.midbottom = (GENISLIK // 2, YUKSEKLIK - 24)
            panel_ciz(kutu, 235)
            pygame.draw.rect(tuval, renk, kutu, 2)
            yazi_yaz(yazi_o, metin, renk, kutu.center, ortala=True, seffaflik=int(255 * min(1, kalan)))
        if AYAR.al("fps"):
            yazi_yaz(yazi_k, f"FPS {saat.get_fps():.0f}", YESIL, (10, YUKSEKLIK - 24))
        self.pencereye_ciz()                                    # tuvali pencere boyutuna ölçekleyip ekrana koy


def ana():
    """Programın giriş noktası."""
    uygulama = Uygulama()
    while True:
        gecen = min(saat.tick(KARE_HIZI) / 1000, 0.033)         # önceki kareden beri geçen süre (sn)
        for olay in pygame.event.get():
            uygulama.olay_isle(olay)
        uygulama.adim(gecen)
        pygame.display.flip()


if __name__ == "__main__":
    ana()