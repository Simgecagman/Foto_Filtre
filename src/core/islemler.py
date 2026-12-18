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
