"""ÇEKİRDEK — saf görüntü işlemleri.

Her fonksiyon bir numpy dizisi (yükseklik, genişlik, 3) alır ve yine bir numpy
dizisi döndürür. Pencere/buton bilmez → tek başına test edilebilir.
"""
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


# ====================================================================
# TEMEL: fotoğraf <-> numpy
# ====================================================================
def yukle(yol: str) -> np.ndarray:
    """Dosyadan oku, RGB'ye çevir, numpy dizisi döndür."""
    return np.array(Image.open(yol).convert("RGB"))


def kaydet(d: np.ndarray, yol: str) -> None:
    """numpy dizisini dosyaya yaz."""
    Image.fromarray(d.astype(np.uint8)).save(yol)


# ====================================================================
# RENK / DEĞER FİLTRELERİ (piksel değerleri değişir)
# ====================================================================
def gri(d: np.ndarray) -> np.ndarray:
    """Gri tonlama. Göz yeşili en çok, maviyi en az görür; bu yüzden
    ağırlıklı ortalama: 0.299·R + 0.587·G + 0.114·B."""
    g = 0.299 * d[:, :, 0] + 0.587 * d[:, :, 1] + 0.114 * d[:, :, 2]
    g = g.astype(np.uint8)
    return np.stack([g, g, g], axis=2)   # üç kanala kopyala (gri de RGB'dir)


def parlaklik(d: np.ndarray, miktar: int) -> np.ndarray:
    """Her piksele 'miktar' ekle/çıkar. 0–255 dışına taşmayı 'clip' önler
    (yoksa 260 değeri 4'e döner = beyaz yerine siyah noktalar)."""
    sonuc = d.astype(np.int16) + miktar
    return np.clip(sonuc, 0, 255).astype(np.uint8)


def negatif(d: np.ndarray) -> np.ndarray:
    """Negatif: her değeri 255'ten çıkar. Siyah↔beyaz, renkler tersine döner."""
    return (255 - d).astype(np.uint8)


def esik(d: np.ndarray, t: int = 128) -> np.ndarray:
    """Eşikleme: önce gri yap, sonra her piksel t'den büyükse BEYAZ değilse SİYAH.
    Fotoğrafı saf siyah-beyaza indirger (ara ton yok)."""
    g = gri(d)[:, :, 0]
    bw = np.where(g >= t, 255, 0).astype(np.uint8)
    return np.stack([bw, bw, bw], axis=2)


def sepya(d: np.ndarray) -> np.ndarray:
    """Sepya (eski fotoğraf tonu): her kanalı üç kanalın ağırlıklı toplamıyla
    yeniden hesapla. Bir 'renk karıştırma' örneği."""
    r, g, b = d[:, :, 0], d[:, :, 1], d[:, :, 2]
    yr = 0.393 * r + 0.769 * g + 0.189 * b
    yg = 0.349 * r + 0.686 * g + 0.168 * b
    yb = 0.272 * r + 0.534 * g + 0.131 * b
    out = np.stack([yr, yg, yb], axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)


# ====================================================================
# HAZIR FİLTRELER (Pillow)
# ====================================================================
def bulanik(d: np.ndarray, yaricap: float = 3) -> np.ndarray:
    """Bulanıklaştırma (Gauss). Her piksel komşularının ortalamasına kayar;
    Pillow bu matematiği bizim için yapar."""
    im = Image.fromarray(d).filter(ImageFilter.GaussianBlur(yaricap))
    return np.array(im)


def kenar(d: np.ndarray) -> np.ndarray:
    """Kenar bulma: komşu pikseller arasındaki ani değişimleri işaretler.
    Pillow'un FIND_EDGES filtresiyle; sonuç tek kanalı üçe kopyalanır."""
    im = Image.fromarray(d).convert("L").filter(ImageFilter.FIND_EDGES)
    k = np.array(im).astype(np.uint8)
    return np.stack([k, k, k], axis=2)


def keskinlestir(d: np.ndarray) -> np.ndarray:
    """Keskinleştirme. Bulanığın TERSİ: komşu pikseller arası farkları artırır,
    böylece kenarlar/ayrıntılar daha net görünür. Zor matematiği yine Pillow
    yapar (ImageFilter.SHARPEN) — tek satırda çağırırız."""
    im = Image.fromarray(d).filter(ImageFilter.SHARPEN)
    return np.array(im)


# ====================================================================
# DAMGA (yarı saydam yazı)
# ====================================================================
def _yazi_tipi(boyut: int):
    """Türkçe harf ve © işaretini düzgün çizen bir yazı tipi bul."""
    for ad in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(ad, boyut)
        except OSError:
            continue
    return ImageFont.load_default(size=boyut)   # Pillow ≥ 10.1


def damga(d: np.ndarray, metin: str = "© Simge") -> np.ndarray:
    """Fotoğrafın sağ alt köşesine yarı saydam şerit + beyaz yazı bas."""
    im = Image.fromarray(d).convert("RGBA")
    gen, yuk = im.size

    # 1) ayrı, tamamen ŞEFFAF bir katman
    katman = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ciz = ImageDraw.Draw(katman)

    # yazı boyu fotoğrafın boyutuna göre (küçük fotoda küçük, büyükte büyük)
    font = _yazi_tipi(max(12, min(gen, yuk) // 12))
    sol, ust, sag, alt = ciz.textbbox((0, 0), metin, font=font)
    yazi_g, yazi_y = sag - sol, alt - ust
    bosluk = max(4, yazi_y // 3)      # şeridin yazı etrafındaki payı
    kenar_payi = max(6, min(gen, yuk) // 40)

    x2, y2 = gen - kenar_payi, yuk - kenar_payi
    x1, y1 = x2 - yazi_g - 2 * bosluk, y2 - yazi_y - 2 * bosluk

    # 2) katmana yarı saydam şerit + beyaz yazı
    ciz.rectangle([x1, y1, x2, y2], fill=(0, 0, 0, 110))
    ciz.text((x1 + bosluk - sol, y1 + bosluk - ust), metin,
             font=font, fill=(255, 255, 255, 235))

    # 3) iki katmanı üst üste bindir
    return np.array(Image.alpha_composite(im, katman).convert("RGB"))


# ====================================================================
# GEOMETRİK İŞLEMLER (değer değil, piksellerin YERİ değişir)
# ====================================================================
def dondur(d: np.ndarray) -> np.ndarray:
    """90° saat yönünde döndür. np.rot90 varsayılan olarak sola döndürür;
    k=-1 ile sağa döndürürüz. .copy() diziyi bitişik yapar (Pillow için)."""
    return np.rot90(d, k=-1).copy()


def aynala(d: np.ndarray) -> np.ndarray:
    """Yatay aynalama (sağ-sol ters çevir). Piksel değerleri değişmez,
    sadece her satır ters çevrilir."""
    return np.fliplr(d).copy()


# ====================================================================
# SAYFA 31 — 1) KENAR BULMA (SOBEL) · konvolüsyon
# ====================================================================
SOBEL_X = np.array([[-1, 0, 1],
                    [-2, 0, 2],
                    [-1, 0, 1]], dtype=np.float32)   # yatay değişim (dikey kenarlar)
SOBEL_Y = SOBEL_X.T                                   # dikey değişim (yatay kenarlar)


def konvolusyon(g: np.ndarray, cekirdek: np.ndarray) -> np.ndarray:
    """Tek kanallı görüntü üzerinde 3×3 çekirdek (kernel) gezdir.

    Her çıktı pikseli = komşu 9 pikselin çekirdekteki ağırlıklarla toplamı.
    Piksel piksel iç içe döngü yerine, 9 KAYDIRILMIŞ kopyayı toplarız:
    (i, j) kaydırması = her pikselin (i-1, j-1) komşusu. Sonuç aynı, çok hızlı.
    Bulanık (hepsi 1/9) ve keskinleştir (ortası büyük) de aynı mantıktır.
    """
    g = g.astype(np.float32)
    p = np.pad(g, 1, mode="edge")          # kenarlarda komşu eksik kalmasın
    yuk, gen = g.shape
    sonuc = np.zeros_like(g)
    for i in range(3):                     # çekirdeğin satırı
        for j in range(3):                 # çekirdeğin sütunu
            sonuc += cekirdek[i, j] * p[i:i + yuk, j:j + gen]   # kayan pencere
    return sonuc


def sobel(d: np.ndarray) -> np.ndarray:
    """Sobel kenar bulma: gx (yatay türev) ve gy (dikey türev) hesapla,
    kenar gücü = √(gx² + gy²). En güçlü kenar beyaz (255) olacak şekilde ölçekle."""
    g = gri(d)[:, :, 0]
    gx = konvolusyon(g, SOBEL_X)
    gy = konvolusyon(g, SOBEL_Y)
    guc = np.sqrt(gx ** 2 + gy ** 2)
    en_buyuk = guc.max()
    if en_buyuk > 0:
        guc = guc / en_buyuk * 255
    k = guc.astype(np.uint8)
    return np.stack([k, k, k], axis=2)


# ====================================================================
# SAYFA 31 — 2) HİSTOGRAM · veri analizi
# ====================================================================
def histogram(d: np.ndarray) -> np.ndarray:
    """Parlaklık dağılımı: 0..255 her parlaklık değerinden kaç piksel var?
    256 elemanlı bir sayım dizisi döndürür (frekans sayma)."""
    g = gri(d)[:, :, 0]
    sayilar, _ = np.histogram(g, bins=256, range=(0, 256))
    return sayilar


# ====================================================================
# SAYFA 31 — 3) BOYA KOVASI / SİHİRLİ DEĞNEK · graf gezinme (BFS)
# ====================================================================
def boya_kovasi(d: np.ndarray, x: int, y: int,
                renk=(231, 76, 60), tolerans: int = 40) -> np.ndarray:
    """Tıklanan (x, y) pikselinden başlayıp, rengi başlangıç rengine
    'tolerans' kadar yakın olan KOMŞU pikselleri yayılarak boya.

    Neden özyineleme (recursion) değil? Büyük bir bölge yüz binlerce piksel
    olabilir; her piksel için kendini çağıran fonksiyon Python'un özyineleme
    sınırını (~1000) aşar ve ÇÖKER. Bu yüzden iteratif BFS: bir KUYRUK (deque)
    ve bir ZİYARET EDİLDİ matrisi kullanırız.
    """
    yuk, gen = d.shape[:2]
    if not (0 <= x < gen and 0 <= y < yuk):
        return d.copy()

    # Hangi pikseller renk olarak "yeterince yakın"? (numpy ile tek seferde)
    # Yakınlık = üç kanaldan en büyük fark ≤ tolerans
    baslangic = d[y, x].astype(np.int16)
    fark = np.abs(d.astype(np.int16) - baslangic).max(axis=2)
    uygun = fark <= tolerans                       # True/False matrisi

    ziyaret = np.zeros((yuk, gen), dtype=bool)     # ziyaret edildi matrisi
    kuyruk = deque([(y, x)])

    # Hız için kuyruğa tek tek piksel değil, YATAY ŞERİT tohumları koyarız
    # ("scanline" BFS). Fikir aynı: kuyruktan al → komşulara yayıl → ziyaret et.
    # Piksel piksel BFS 12 MP fotoğrafta ~45 sn sürüyordu; bu ~1 sn.
    while kuyruk:
        cy, cx = kuyruk.popleft()                  # kuyruğun başından al (BFS)
        satir = uygun[cy] & ~ziyaret[cy]           # bu satırda boyanabilecekler
        if not satir[cx]:
            continue                               # zaten ziyaret edilmiş

        # 1) tohumdan sola ve sağa, boyanabilir olduğu sürece uzan
        engel = np.flatnonzero(~satir[:cx + 1])
        sol = engel[-1] + 1 if engel.size else 0
        engel = np.flatnonzero(~satir[cx:])
        sag = cx + engel[0] - 1 if engel.size else gen - 1
        ziyaret[cy, sol:sag + 1] = True            # şeridi ziyaret et

        # 2) üst ve alt komşu satırlarda bu şeride değen yeni şeritleri kuyruğa ekle
        for ny in (cy - 1, cy + 1):
            if 0 <= ny < yuk:
                aday = uygun[ny, sol:sag + 1] & ~ziyaret[ny, sol:sag + 1]
                onceki = np.concatenate(([False], aday[:-1]))
                for bas in np.flatnonzero(aday & ~onceki):   # her şeridin başı
                    kuyruk.append((ny, sol + int(bas)))

    sonuc = d.copy()
    sonuc[ziyaret] = renk          # ziyaret edilen her piksel = boyanacak bölge
    return sonuc
