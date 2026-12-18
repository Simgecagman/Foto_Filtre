"""ARAYÜZ — Tkinter penceresi.

Butona basınca çekirdekteki (src/core/islemler.py) filtreyi çağırır ve sonucu
gösterir. Filtrelerin nasıl çalıştığını bilmez; sadece çağırır.
"""
import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

import numpy as np
from PIL import Image, ImageTk

from src.core import islemler as F

# --- renkler (koyu tema) ---------------------------------------------
ARKA = "#1b2230"
BUTON = "#2a3547"
BUTON_UST = "#36445a"
VURGU = "#2f6fa8"
YAZI = "#e6ebf2"
SOLUK = "#9aa6b8"

# görüntünün ekranda kaplayabileceği en büyük alan (büyük fotolar küçültülür)
GORUNTU_G, GORUNTU_Y = 560, 400
HIST_G, HIST_Y = 256, 130

PROJE_KOKU = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ORNEK_FOTO = os.path.join(PROJE_KOKU, "ornek", "manzara.png")


class Uygulama:
    def __init__(self, kok: tk.Tk):
        self.kok = kok
        kok.title("Mini Foto Filtre")
        kok.configure(bg=ARKA)
        kok.resizable(False, False)

        self.olcek = 1.0              # ekrandaki görüntü / gerçek görüntü oranı
        self.kova_acik = False        # boya kovası modu açık mı?
        self.kova_rengi = (231, 76, 60)

        self._ust_bolum()             # görüntü + sağ panel (histogram, kova)
        self._buton_cubugu([
            ("📂 Aç", self.ac), ("↩ Sıfırla", self.sifirla),
            ("↻ Döndür", lambda: self.uygula(F.dondur)),
            ("⇄ Aynala", lambda: self.uygula(F.aynala)),
            ("💾 Kaydet", self.kaydet)])
        self._buton_cubugu([
            ("Gri", lambda: self.uygula(F.gri)),
            ("Parlak +", lambda: self.uygula(lambda d: F.parlaklik(d, 40))),
            ("Karart −", lambda: self.uygula(lambda d: F.parlaklik(d, -40))),
            ("Negatif", lambda: self.uygula(F.negatif))])
        self._buton_cubugu([
            ("Eşikle", lambda: self.uygula(lambda d: F.esik(d, 128))),
            ("Sepya", lambda: self.uygula(F.sepya)),
            ("Bulanık", lambda: self.uygula(lambda d: F.bulanik(d, 3))),
            ("Kenar", lambda: self.uygula(F.kenar)),
            ("Sobel", lambda: self.uygula(F.sobel)),
            ("Keskinleştir", lambda: self.uygula(F.keskinlestir))])
        self._damga_satiri()
        self._kaydirici_satiri()

        self.durum = tk.Label(kok, text="", bg=ARKA, fg=SOLUK, anchor="w",
                              font=("Segoe UI", 9))
        self.durum.pack(fill="x", padx=12, pady=(2, 10))

        self._ilk_fotoyu_yukle()

    # ------------------------------------------------------------------
    # Pencere parçaları
    # ------------------------------------------------------------------
    def _ust_bolum(self):
        ust = tk.Frame(self.kok, bg=ARKA)
        ust.pack(padx=12, pady=(12, 6))

        # sol: görüntü alanı (sabit boyutlu çerçeve → döndürünce pencere zıplamasın)
        alan = tk.Frame(ust, width=GORUNTU_G, height=GORUNTU_Y, bg="#111722")
        alan.pack(side="left")
        alan.pack_propagate(False)
        self.resim_etiketi = tk.Label(alan, bg="#111722", bd=0,
                                      highlightthickness=0, padx=0, pady=0)
        self.resim_etiketi.place(relx=0.5, rely=0.5, anchor="center")
        self.resim_etiketi.bind("<Button-1>", self.resme_tiklandi)

        # sağ: histogram + boya kovası
        sag = tk.Frame(ust, bg=ARKA)
        sag.pack(side="left", fill="y", padx=(12, 0))

        tk.Label(sag, text="HİSTOGRAM", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(sag, text="Parlaklık dağılımı (0 = siyah, 255 = beyaz)",
                 bg=ARKA, fg=SOLUK, font=("Segoe UI", 8)).pack(anchor="w")
        self.hist_tuval = tk.Canvas(sag, width=HIST_G, height=HIST_Y,
                                    bg="#111722", highlightthickness=0)
        self.hist_tuval.pack(pady=(4, 2))
        self.hist_bilgi = tk.Label(sag, text="", bg=ARKA, fg=SOLUK,
                                   font=("Segoe UI", 8))
        self.hist_bilgi.pack(anchor="w")

        tk.Label(sag, text="BOYA KOVASI", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(18, 4))
        self.kova_butonu = self._buton(sag, "🪣 Kova: KAPALI", self.kova_degistir)
        self.kova_butonu.pack(fill="x")

        renk_satiri = tk.Frame(sag, bg=ARKA)
        renk_satiri.pack(fill="x", pady=(6, 0))
        tk.Label(renk_satiri, text="Renk:", bg=ARKA, fg=YAZI,
                 font=("Segoe UI", 9)).pack(side="left")
        self.renk_kutusu = tk.Button(renk_satiri, width=4, relief="flat",
                                     bg=self._hex(self.kova_rengi),
                                     activebackground=self._hex(self.kova_rengi),
                                     command=self.renk_sec, cursor="hand2")
        self.renk_kutusu.pack(side="left", padx=6)
        self._buton(renk_satiri, "Renk seç", self.renk_sec).pack(side="left")

        tk.Label(sag, text="Tolerans (renk benzerliği)", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(8, 0))
        self.tolerans = tk.Scale(sag, from_=0, to=150, orient="horizontal",
                                 bg=ARKA, fg=YAZI, troughcolor="#111722",
                                 highlightthickness=0, length=HIST_G)
        self.tolerans.set(30)
        self.tolerans.pack(anchor="w")
        tk.Label(sag, text="Kovayı aç, sonra fotoğrafta bir yere tıkla.",
                 bg=ARKA, fg=SOLUK, font=("Segoe UI", 8)).pack(anchor="w")

    def _buton(self, ebeveyn, metin, komut, vurgu=False):
        renk = VURGU if vurgu else BUTON
        return tk.Button(ebeveyn, text=metin, command=komut, bg=renk, fg=YAZI,
                         activebackground=BUTON_UST, activeforeground=YAZI,
                         relief="flat", bd=0, padx=10, pady=6, cursor="hand2",
                         font=("Segoe UI", 9))

    def _buton_cubugu(self, liste):
        """(metin, komut) listesinden yan yana bir buton satırı kur."""
        cerceve = tk.Frame(self.kok, bg=ARKA)
        cerceve.pack(pady=3)
        for metin, komut in liste:
            self._buton(cerceve, metin, komut).pack(side="left", padx=3)

    def _damga_satiri(self):
        cerceve = tk.Frame(self.kok, bg=ARKA)
        cerceve.pack(pady=(8, 3))
        self.damga_metni = tk.Entry(cerceve, width=24, bg="#111722", fg=YAZI,
                                    insertbackground=YAZI, relief="flat",
                                    font=("Segoe UI", 10))
        self.damga_metni.insert(0, "© Simge")
        self.damga_metni.pack(side="left", ipady=5, padx=3)
        self._buton(cerceve, "Damga Ekle", self.damgala, vurgu=True).pack(side="left", padx=3)

    def _kaydirici_satiri(self):
        cerceve = tk.Frame(self.kok, bg=ARKA)
        cerceve.pack(pady=(4, 0))
        tk.Label(cerceve, text="Parlaklık", bg=ARKA, fg=SOLUK,
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 8), anchor="s", pady=6)
        # kaydırıcı: her hareketinde command çağrılır
        self.kaydirici = tk.Scale(cerceve, from_=-100, to=100, orient="horizontal",
                                  length=420, command=self.kaydir, bg=ARKA, fg=YAZI,
                                  troughcolor="#111722", highlightthickness=0)
        self.kaydirici.pack(side="left")

    # ------------------------------------------------------------------
    # Görüntüyü gösterme
    # ------------------------------------------------------------------
    def goster(self):
        im = Image.fromarray(self.dizi)                     # numpy -> PIL
        gen, yuk = im.size
        # büyük fotoğraf alana sığsın diye SADECE EKRANDA küçült
        self.olcek = min(1.0, GORUNTU_G / gen, GORUNTU_Y / yuk)
        if self.olcek < 1.0:
            im = im.resize((max(1, int(gen * self.olcek)), max(1, int(yuk * self.olcek))),
                           Image.LANCZOS)
        # ÖNEMLİ TUZAK: self.tk_resim'de saklamazsak Python siler → boş alan!
        self.tk_resim = ImageTk.PhotoImage(im)
        self.resim_etiketi.config(image=self.tk_resim)
        self.histogram_ciz(np.array(im))

    def histogram_ciz(self, d):
        """Parlaklık histogramını küçük bir çubuk grafikte göster.
        (Hız için ekrandaki önizleme üzerinden sayılır; dağılım aynıdır.)"""
        sayilar = F.histogram(d)
        t = self.hist_tuval
        t.delete("all")
        en_cok = sayilar.max()
        if en_cok == 0:
            return
        for deger, adet in enumerate(sayilar):
            h = adet / en_cok * (HIST_Y - 4)
            renk = "#%02x%02x%02x" % (deger, deger, deger)
            t.create_line(deger, HIST_Y, deger, HIST_Y - h,
                          fill=renk if deger > 40 else "#3a4760")
        ortalama = float((sayilar * np.arange(256)).sum() / sayilar.sum())
        self.hist_bilgi.config(text=f"Ortalama parlaklık: {ortalama:.0f}")

    def durum_yaz(self, ek=""):
        yuk, gen = self.dizi.shape[:2]
        metin = f"Açıldı: {self.dosya_adi}  ·  {gen}×{yuk} piksel"
        if ek:
            metin += f"  ·  {ek}"
        self.durum.config(text=metin)

    # ------------------------------------------------------------------
    # Olaylar (butonlar, kaydırıcı, tıklama)
    # ------------------------------------------------------------------
    def uygula(self, fn):
        """Bir filtreyi güncel görüntüye uygula, sonucu göster."""
        self.dizi = fn(self.dizi)       # çekirdeği çağır
        self._tabani_guncelle()
        self.goster()                   # sonucu göster
        self.durum_yaz()

    def _tabani_guncelle(self):
        """Yeni filtre/damga sonrası: taban = şimdiki hâl, kaydırıcı 0'a döner."""
        self.taban = self.dizi.copy()
        self._son_deger = 0             # 0'a dönüş yeniden hesap yaptırmasın
        self.kaydirici.set(0)

    def kaydir(self, deger):
        """Tabana 'deger' kadar parlaklık ekle → ANINDA göster (birikmez)."""
        deger = int(deger)
        if not hasattr(self, "taban") or deger == getattr(self, "_son_deger", None):
            return
        self._son_deger = deger
        self.dizi = F.parlaklik(self.taban, deger)
        self.goster()

    def damgala(self):
        metin = self.damga_metni.get().strip()     # kutudaki yazı
        if not metin:
            return
        self.uygula(lambda d: F.damga(d, metin))

    def kova_degistir(self):
        self.kova_acik = not self.kova_acik
        if self.kova_acik:
            self.kova_butonu.config(text="🪣 Kova: AÇIK", bg=VURGU)
            self.resim_etiketi.config(cursor="crosshair")
        else:
            self.kova_butonu.config(text="🪣 Kova: KAPALI", bg=BUTON)
            self.resim_etiketi.config(cursor="")

    def renk_sec(self):
        secim = colorchooser.askcolor(color=self._hex(self.kova_rengi),
                                      title="Boya kovası rengi")
        if secim and secim[0]:
            self.kova_rengi = tuple(int(c) for c in secim[0])
            h = self._hex(self.kova_rengi)
            self.renk_kutusu.config(bg=h, activebackground=h)

    def resme_tiklandi(self, olay):
        if not self.kova_acik:
            return
        # ekrandaki koordinat → gerçek fotoğraftaki piksel
        x = int(olay.x / self.olcek)
        y = int(olay.y / self.olcek)
        self.durum_yaz("Boyanıyor…")
        self.kok.config(cursor="watch")
        self.kok.update_idletasks()
        try:
            self.uygula(lambda d: F.boya_kovasi(d, x, y, self.kova_rengi,
                                                 int(self.tolerans.get())))
        finally:
            self.kok.config(cursor="")

    # ------------------------------------------------------------------
    # Dosya işlemleri
    # ------------------------------------------------------------------
    def _ilk_fotoyu_yukle(self):
        if os.path.exists(ORNEK_FOTO):
            self._fotoyu_ac(ORNEK_FOTO)
        else:
            self.orijinal = np.full((240, 320, 3), 60, dtype=np.uint8)
            self.dizi = self.orijinal.copy()
            self.dosya_adi = "(fotoğraf yok)"
            self._tabani_guncelle()
            self.goster()
            self.durum.config(text="Örnek foto bulunamadı — 📂 Aç ile bir fotoğraf seç.")

    def _fotoyu_ac(self, yol):
        self.orijinal = F.yukle(yol)
        self.dizi = self.orijinal.copy()
        self.dosya_adi = os.path.basename(yol)
        self._tabani_guncelle()
        self.goster()
        self.durum_yaz()

    def ac(self):                       # dosya seçme penceresi
        yol = filedialog.askopenfilename(
            title="Fotoğraf seç",
            filetypes=[("Resim dosyaları", "*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tif *.tiff"),
                       ("Tüm dosyalar", "*.*")])
        if not yol:
            return
        try:
            self._fotoyu_ac(yol)
        except Exception as hata:
            messagebox.showerror("Açılamadı", f"Bu dosya resim olarak açılamadı:\n{hata}")

    def sifirla(self):                  # orijinale dön
        self.dizi = self.orijinal.copy()
        self._tabani_guncelle()
        self.goster()
        self.durum_yaz()

    def kaydet(self):                   # dosyaya yaz
        yol = filedialog.asksaveasfilename(
            title="Kaydet", defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg *.jpeg"), ("BMP", "*.bmp")])
        if not yol:
            return
        try:
            F.kaydet(self.dizi, yol)
            self.durum_yaz(f"Kaydedildi: {os.path.basename(yol)}")
        except Exception as hata:
            messagebox.showerror("Kaydedilemedi", str(hata))

    @staticmethod
    def _hex(rgb):
        return "#%02x%02x%02x" % tuple(rgb)


def calistir():
    kok = tk.Tk()
    Uygulama(kok)       # pencereyi kur
    kok.mainloop()      # olay döngüsü
