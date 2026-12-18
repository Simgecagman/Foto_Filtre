# Foto Filtre

Python ile yazdığım küçük bir masaüstü fotoğraf düzenleyici. Fotoğrafı açıp butonlarla filtre uygulayabiliyor, üstüne kendi damganı basabiliyor ve sonucu kaydedebiliyorsun.

Python ile Programlama dersinin "Mini Foto Filtre" atölyesi için yaptım. Derste gösterilen filtrelerin üstüne Sobel kenar bulma, canlı histogram ve boya kovası da ekledim.

![Uygulama ekranı](docs/uygulama.png)

## Özellikler

| Grup | İşlemler |
|---|---|
| Renk / değer | Gri tonlama, parlaklık (+/−), negatif, eşikleme, sepya |
| Hazır filtreler (Pillow) | Bulanıklaştırma, kenar bulma, keskinleştirme |
| Geometri | 90° döndürme, yatay aynalama |
| Damga | Fotoğrafın köşesine yarı saydam yazı (ör. `© Simge`) |
| Canlı ayar | Parlaklık kaydırıcısı (sürükledikçe anında güncellenir) |
| Sobel | 3×3 çekirdekle konvolüsyon yapan kenar bulma |
| Histogram | Parlaklık dağılımı grafiği, her değişiklikte güncellenir |
| Boya kovası | Tıklanan noktadan benzer renkteki komşu pikselleri boyar (BFS) |
| Dosya | Aç, sıfırla, kaydet (PNG / JPG / BMP) |

![Filtre örnekleri](docs/filtreler.png)

## Kurulum ve çalıştırma

```bash
pip install -r requirements.txt
python main.py
```

Tkinter Python ile birlikte geliyor, ayrıca kurmaya gerek yok. Program açılınca `ornek/manzara.png` görünüyor. **📂 Aç** butonuyla istediğin fotoğrafı açabilirsin (`ornek/tepe.jpg` da deneme için var).

## Proje yapısı

```
foto_filtre/
├── main.py                 # giriş noktası, sadece arayüzü başlatır
├── requirements.txt
├── src/
│   ├── core/islemler.py    # ÇEKİRDEK: bütün filtreler (numpy)
│   └── gui/uygulama.py     # ARAYÜZ: Tkinter penceresi
├── ornek/                  # deneme fotoğrafları
└── docs/                   # README görselleri
```

Çekirdek ile arayüzü bilerek ayırdım. `islemler.py` içindeki her fonksiyon numpy dizisi alıp numpy dizisi döndürüyor, pencere ya da butonla ilgili hiçbir şey bilmiyor. Bu yüzden yeni bir filtre eklemek iki adım: önce `islemler.py`'ye fonksiyonu yazıyorsun, sonra `uygulama.py`'ye bir buton satırı ekliyorsun.

## Nasıl çalışıyor?

- **Fotoğraf = sayı ızgarası.** Her piksel 0–255 arası üç sayı (R, G, B). Fotoğraf `(yükseklik, genişlik, 3)` boyutlu bir numpy dizisi olarak tutuluyor ve filtreler bu sayılar üzerinde hesap yapıyor.
- **Gri tonlama**, düz ortalama yerine ağırlıklı ortalama kullanıyor: `0.299·R + 0.587·G + 0.114·B`.
- **Parlaklık** hesabı önce `int16`'da yapılıp sonra `np.clip` ile 0–255 aralığına sıkıştırılıyor. Böyle yapılmazsa 250 + 20 taşıp siyaha döner.
- **Döndürme ve aynalama** piksel değerlerini değiştirmiyor, sadece yerlerini değiştiriyor (`np.rot90`, `np.fliplr`).
- **Damga**, ayrı ve şeffaf bir katmana çiziliyor, sonra `alpha_composite` ile fotoğrafın üstüne bindiriliyor.
- **Sobel**, fotoğrafın 9 kaydırılmış kopyasını çekirdek ağırlıklarıyla toplayarak konvolüsyon yapıyor. Böylece yatay (gx) ve dikey (gy) değişim hesaplanıyor; kenar gücü `√(gx² + gy²)`.
- **Boya kovası** özyineleme yerine kuyruk (`deque`) ve "ziyaret edildi" matrisiyle çalışan bir BFS. Özyinelemeli versiyon büyük bölgelerde Python'un özyineleme sınırına takılıp çöküyor. Kuyruğa tek tek piksel yerine yatay şeritler koyduğum için 12 MP'lik bir fotoğraf da birkaç saniyede boyanıyor.

## Kullanılanlar

Python 3 · NumPy · Pillow · Tkinter
