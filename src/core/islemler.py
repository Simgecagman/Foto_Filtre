"""ÇEKİRDEK — saf görüntü işlemleri.

Her fonksiyon bir numpy dizisi (yükseklik, genişlik, 3) alır ve yine bir numpy
dizisi döndürür. Pencere/buton bilmez → tek başına test edilebilir.
"""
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
