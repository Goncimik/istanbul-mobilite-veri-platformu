from pathlib import Path
import csv
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path("gelistirme/v2")
SONUC = BASE / "sonuclar"
GORSEL = BASE / "gorseller"
RAPOR = BASE / "raporlar"

cmap = plt.get_cmap("viridis")

plt.rcParams.update({
    "font.size": 11,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False
})

def oku(ad):
    with open(SONUC / ad, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def sayi(x, h=2):
    return f"{float(x):.{h}f}".replace(".", ",")

def kaydet(fig, ad, notlar):
    fig.text(
        0.02, 0.02,
        "Kaynak: İBB Açık Veri Portalı | " + notlar,
        fontsize=9, color="#555555"
    )
    fig.tight_layout(rect=[0, 0.07, 1, 1])
    fig.savefig(GORSEL / ad, dpi=300)
    plt.close(fig)
    print(f"OLUSTURULDU: {ad}")

# 1. Ham ve düzeltilmiş korelasyon

k = oku("11_kopru_korelasyon_kosullu.csv")
isimler = [r["kopru"] for r in k]
y = np.arange(len(k))

fig, ax = plt.subplots(figsize=(12, 6))

b1 = ax.barh(
    y - 0.18, [float(r["ham_r"]) for r in k],
    height=0.32, label="Ham korelasyon",
    color=cmap(0.20)
)
b2 = ax.barh(
    y + 0.18, [float(r["kosullu_r"]) for r in k],
    height=0.32, label="Düzeltilmiş korelasyon",
    color=cmap(0.70)
)

ax.bar_label(b1, fmt="%.3f", padding=3, fontsize=9)
ax.bar_label(b2, fmt="%.3f", padding=3, fontsize=9)
ax.set_yticks(y, isimler)
ax.invert_yaxis()
ax.axvline(0, color="#777777", linewidth=1)
ax.set_xlim(-1, 1)
ax.set_xlabel("Pearson korelasyon katsayısı")
ax.set_title("Köprülerde Ham ve Düzeltilmiş Korelasyon")
ax.legend(loc="lower right")

kaydet(
    fig, "04_kopru_korelasyon_karsilastirmasi.png",
    "2024 | Saat ve gün türüne göre düzeltme"
)

# 2. Yoğun saatlere bağımlılık

h = oku("13_hat_yogun_saat_bagimliligi.csv")[:10]
h = sorted(
    h, key=lambda r: float(r["yogun_saat_payi"])
)

fig, ax = plt.subplots(figsize=(11, 6))
v = [float(r["yogun_saat_payi"]) for r in h]

b = ax.barh(
    [r["hat"] for r in h], v,
    color=cmap(np.linspace(0.20, 0.90, len(h)))
)

ax.bar_label(b, fmt="%.2f%%", padding=4)
ax.set_xlim(0, 100)
ax.set_xlabel("Yoğun saat yolculuk payı (%)")
ax.set_title("En Çok Yolculuk Yapılan 10 Kaynak Hat Kodu")

kaydet(
    fig, "05_hat_yogun_saat_payi.png",
    "Ocak-Mart 2024 | 07-09 ve 16-18 saat dilimleri"
)

# 3. Tam dönem gözlenen istasyonların değişkenliği

ist = [
    r for r in oku("14_istasyon_degiskenligi.csv")
    if int(r["gozlenen_gun"]) == 91 and r["cv_yuzde"]
]

ist = sorted(
    ist, key=lambda r: float(r["cv_yuzde"]),
    reverse=True
)[:10][::-1]

fig, ax = plt.subplots(figsize=(12, 7))

v = [float(r["cv_yuzde"]) for r in ist]
etiketler = [
    f'{r["hat"]} - {r["istasyon"]}'
    for r in ist
]

b = ax.barh(
    etiketler, v,
    color=cmap(np.linspace(0.2, 0.9, len(v)))
)

ax.bar_label(b, fmt="%.2f%%", padding=4)
ax.set_xlim(0, max(v) * 1.18)
ax.set_xlabel("Varyasyon katsayısı (%)")
ax.set_title("Günlük Yolculuğu En Değişken 10 İstasyon")

kaydet(
    fig, "06_istasyon_degiskenligi.png",
    "Ocak-Mart 2024 | 91 gün gözlenen istasyonlar"
)

# 4. Özel günlerde hafta içi ortalama yolculuk

ozel = [
    r for r in oku("15_ozel_gun_analizi.csv")
    if r["gun_turu"] == "Hafta içi"
]

ozel = sorted(
    ozel, key=lambda r: float(r["gunluk_ortalama"]),
    reverse=True
)

fig, ax = plt.subplots(figsize=(11, 6))
v = [float(r["gunluk_ortalama"]) / 1e6 for r in ozel]

b = ax.bar(
    [
        f'{r["donem"]}\n(n={r["gun_sayisi"]})'
        for r in ozel
    ],
    v, color=cmap(np.linspace(0.85, 0.15, len(v)))
)

ax.bar_label(b, fmt="%.2f", padding=4)
ax.set_ylim(0, max(v) * 1.18)
ax.set_ylabel("Günlük ortalama yolculuk (milyon)")
ax.set_title("Olağan ve Özel Günlerde Hafta İçi Yolculuk")

kaydet(
    fig, "07_ozel_gun_yolculuk.png",
    "Ocak-Mart 2024 | n: gözlenen gün sayısı"
)

# 5. Köprü hız ve araç profilleri

p = oku("16_kopru_trafik_profilleri.csv")
isimler = [r["kopru"] for r in p]
renkler = cmap(np.linspace(0.15, 0.85, len(p)))

fig, axes = plt.subplots(
    1, 2, figsize=(15, 6), sharey=True
)

b1 = axes[0].barh(
    isimler, [float(r["ortalama_hiz"]) for r in p],
    color=renkler
)
b2 = axes[1].barh(
    isimler, [float(r["ortalama_arac"]) for r in p],
    color=renkler
)

axes[0].invert_yaxis()
axes[0].bar_label(b1, fmt="%.2f", padding=4)
axes[1].bar_label(b2, fmt="%.2f", padding=4)
axes[0].set_xlim(0, 110)
axes[1].set_xlim(0, 260)

axes[0].set_title("Ortalama hız")
axes[0].set_xlabel("km/sa")
axes[1].set_title("Ortalama araç sayısı")
axes[1].set_xlabel("Ölçüm noktaları ortalaması")

fig.suptitle(
    "İstanbul Köprülerinin Karşılaştırmalı Trafik Profilleri",
    fontsize=15, fontweight="bold"
)

kaydet(
    fig, "08_kopru_trafik_profilleri.png",
    "2024 | Gözlenen saatler üzerinden hesaplanmıştır"
)

# 6. Araştırma raporu

yss = next(
    r for r in k if "Yavuz Sultan Selim" in r["kopru"]
)

rapor = f"""# İstanbul Mobilite Veri Platformu – V2

## İleri Veri Analitiği Raporu

**Araştırmacı:** Hafize Gonca Cömert

## Veri ve yöntem

İBB Açık Veri Portalı kaynaklı yedi Parquet veri seti
kullanılmıştır. Toplu ulaşım verileri Ocak-Mart 2024,
trafik verileri 2024 dönemine aittir.

Orijinal kaynak dosyalar değiştirilmemiştir.
Analiz DuckDB ve Python ile gerçekleştirilmiştir.

## Veri kalitesi

26 tekrar ve değer geçerliliği kontrolü başarılıdır.
Köprü trafik verileri 366 günün 343'ünü kapsamaktadır.
Eksik tarihler doldurulmamıştır.

## Özgün bulgu

Yavuz Sultan Selim Köprüsü'nde araç sayısı ile hızın
ham Pearson korelasyonu {sayi(yss["ham_r"], 4)} iken,
saat ve gün türüne göre grup ortalamaları çıkarıldığında
{sayi(yss["kosullu_r"], 4)} olarak hesaplanmıştır.

Bu yön değişimi zamansal örüntülerin korelasyon
yorumundaki önemini göstermektedir.
Nedensel etki olarak yorumlanamaz.

## Diğer analizler

- Hatların yoğun saatlere bağımlılığı
- İstasyonların günlük yolculuk değişkenliği
- Özel ve olağan günlerin karşılaştırılması
- Köprülerin hız ve araç profilleri

Yoğun saatler 07.00-09.59 ve 16.00-18.59 olarak
tanımlanmıştır.

İstasyon karşılaştırması grafiğinde tam 91 günlük
gözleme sahip istasyonlar kullanılmıştır.

## Sınırlılıklar

- Tarih ve saat kapsamı tüm varlıklarda eşit değildir.
- Ölçüm noktalarındaki araç ortalamaları toplam köprü
  geçişi olarak yorumlanmamalıdır.
- Özel gün gruplarının gözlem sayıları farklıdır.
- Bulgular betimseldir.
- Trafik ve yolculuk verileri gerçek zamanlı değildir.

## Tekrar üretilebilirlik

Analiz kodları notebooks klasöründe,
tablolar sonuclar klasöründe,
Viridis grafikleri gorseller klasöründedir.
Kütüphane sürümleri requirements.txt dosyasındadır.
"""

(RAPOR / "V2_Analitik_Bulgular.md").write_text(
    rapor, encoding="utf-8"
)

print("\nV2 GRAFIKLERI VE RAPOR HAZIR")
print("5 yeni PNG ve 1 Markdown raporu oluşturuldu.")
