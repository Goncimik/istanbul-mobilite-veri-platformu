from pathlib import Path
import csv
import subprocess
import sys
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path("gelistirme/v2")
KOD = BASE / "notebooks"
GORSEL = BASE / "gorseller"
SONUC = BASE / "sonuclar"
cmap = plt.get_cmap("viridis")

def oku(ad):
    with open(SONUC / ad, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def guncelle(dosya, eski, yeni):
    s = dosya.read_text(encoding="utf-8")
    if yeni in s:
        return
    if eski not in s:
        raise ValueError(f"Beklenen kod bulunamadi: {dosya}")
    dosya.write_text(s.replace(eski, yeni, 1), encoding="utf-8")

# 1. Türkçe yazım düzeltmesi ve CSV sonuçları

guncelle(
    KOD / "04_ileri_analiz.py",
    "'Olagan'",
    "'Olağan'"
)

for ad in ["04_ileri_analiz.py", "05_gorseller_rapor.py"]:
    subprocess.run(
        [sys.executable, str(KOD / ad)],
        check=True, stdout=subprocess.DEVNULL
    )

# 2. Cumartesi ve Pazar grafikleri

ozel = oku("15_ozel_gun_analizi.csv")

for gun, dosya in [
    ("Cumartesi", "09_ozel_gun_cumartesi.png"),
    ("Pazar", "10_ozel_gun_pazar.png")
]:
    r = sorted(
        [x for x in ozel if x["gun_turu"] == gun],
        key=lambda x: float(x["gunluk_ortalama"]),
        reverse=True
    )

    v = [float(x["gunluk_ortalama"]) / 1e6 for x in r]

    fig, ax = plt.subplots(figsize=(11, 6))
    b = ax.bar(
        [f'{x["donem"]}\n(n={x["gun_sayisi"]})' for x in r],
        v,
        color=cmap(np.linspace(.85, .15, len(r)))
    )
    ax.bar_label(b, fmt="%.2f", padding=4)
    ax.set_ylim(0, 10)
    ax.set_ylabel("Günlük ortalama yolculuk (milyon)")
    ax.set_title(
        f"Olağan ve Özel Günlerde {gun} Yolculukları",
        fontweight="bold"
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(
        .02, .02,
        "Kaynak: İBB Açık Veri Portalı | Ocak-Mart 2024 | n: gün sayısı",
        fontsize=9
    )
    fig.tight_layout(rect=[0, .06, 1, 1])
    fig.savefig(GORSEL / dosya, dpi=300)
    plt.close(fig)

# 3. Seçilen köprünün vurgulandığı korelasyon grafikleri

k = oku("11_kopru_korelasyon_kosullu.csv")
isimler = [r["kopru"] for r in k]
y = np.arange(len(k))

for i in range(len(k)):
    fig, ax = plt.subplots(figsize=(12, 6))

    b1 = ax.barh(
        y-.18, [float(r["ham_r"]) for r in k],
        height=.32, color=cmap(.20),
        label="Ham korelasyon"
    )
    b2 = ax.barh(
        y+.18, [float(r["kosullu_r"]) for r in k],
        height=.32, color=cmap(.70),
        label="Düzeltilmiş korelasyon"
    )

    for j in range(len(k)):
        if j != i:
            b1[j].set_alpha(.28)
            b2[j].set_alpha(.28)

    ax.bar_label(b1, fmt="%.3f", padding=3, fontsize=9)
    ax.bar_label(b2, fmt="%.3f", padding=3, fontsize=9)
    ax.set_yticks(y, isimler)
    ax.invert_yaxis()
    ax.axvline(0, color="#777777", linewidth=1)
    ax.set_xlim(-1, 1)
    ax.set_xlabel("Pearson korelasyon katsayısı")
    ax.set_title("Seçilen Köprü: " + isimler[i],
                 fontweight="bold")
    ax.legend(loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(.02, .02,
             "Kaynak: İBB Açık Veri Portalı | 2024",
             fontsize=9)
    fig.tight_layout(rect=[0, .06, 1, 1])
    fig.savefig(GORSEL / f"korelasyon_sec_{i}.png", dpi=300)
    plt.close(fig)

# 4. Seçilen köprünün vurgulandığı trafik profilleri

p = oku("16_kopru_trafik_profilleri.csv")
isimler = [r["kopru"] for r in p]

for i in range(len(p)):
    renkler = [
        cmap(.75) if j == i else "#c9d5d3"
        for j in range(len(p))
    ]

    fig, axes = plt.subplots(
        1, 2, figsize=(15, 6), sharey=True
    )

    b1 = axes[0].barh(
        isimler,
        [float(r["ortalama_hiz"]) for r in p],
        color=renkler
    )
    b2 = axes[1].barh(
        isimler,
        [float(r["ortalama_arac"]) for r in p],
        color=renkler
    )

    axes[0].invert_yaxis()
    axes[0].bar_label(b1, fmt="%.2f", padding=4)
    axes[1].bar_label(b2, fmt="%.2f", padding=4)
    axes[0].set_xlim(0, 110)
    axes[1].set_xlim(0, 260)
    axes[0].set_title("Ortalama hız")
    axes[1].set_title("Ortalama araç sayısı")
    axes[0].set_xlabel("km/sa")
    axes[1].set_xlabel("Ölçüm noktaları ortalaması")

    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        "Seçilen Köprü: " + isimler[i],
        fontweight="bold"
    )
    fig.text(.02, .02,
             "Kaynak: İBB Açık Veri Portalı | 2024",
             fontsize=9)
    fig.tight_layout(rect=[0, .06, 1, .94])
    fig.savefig(GORSEL / f"profil_sec_{i}.png", dpi=300)
    plt.close(fig)

# 5. Filtreleri ilgili grafiklere bağlama

panel = KOD / "06_panel_hazirla.py"

for eski, yeni in [
    (
        'src="gorseller/04_kopru_korelasyon_karsilastirmasi.png"',
        'id="korelasyonGrafik" src="gorseller/04_kopru_korelasyon_karsilastirmasi.png"'
    ),
    (
        'src="gorseller/07_ozel_gun_yolculuk.png"',
        'id="ozelGrafik" src="gorseller/07_ozel_gun_yolculuk.png"'
    ),
    (
        'src="gorseller/08_kopru_trafik_profilleri.png"',
        'id="profilGrafik" src="gorseller/08_kopru_trafik_profilleri.png"'
    ),
    (
        'const r=K.find(x=>x.id===$("kopruSec").value);',
        '''const r=K.find(x=>x.id===$("kopruSec").value);
 $("korelasyonGrafik").src="gorseller/korelasyon_sec_"+K.indexOf(r)+".png";'''
    ),
    (
        'const tbody=$("gunTablo");',
        '''const tbody=$("gunTablo");
 const grafikler={
   "Hafta içi":"07_ozel_gun_yolculuk.png",
   "Cumartesi":"09_ozel_gun_cumartesi.png",
   "Pazar":"10_ozel_gun_pazar.png"
 };
 $("ozelGrafik").src="gorseller/"+grafikler[$("gunSec").value];
 $("ozelGrafik").alt=$("gunSec").value+" yolculuk karşılaştırması";'''
    ),
    (
        'const r=P.find(x=>x.id===$("profilSec").value);',
        '''const r=P.find(x=>x.id===$("profilSec").value);
 $("profilGrafik").src="gorseller/profil_sec_"+P.indexOf(r)+".png";'''
    ),
    (
        'Toplam yolculuk: ${fmt(r.toplam_yolculuk,0)}',
        'Toplam yolculuk: ${fmt(r.toplam_yolculuk,0)} | Gözlenen gün: ${r.gozlenen_gun}/91'
    ),
    (
        'Kaynaktaki hat kodları kullanılmıştır.',
        'Genel karşılaştırma: en çok yolculuk yapılan 10 kaynak hat kodu. Seçilen hattın ayrıntısı yukarıdadır.'
    ),
    (
        'Grafik yalnızca 91 gün gözlenen istasyonları karşılaştırır.',
        'Genel karşılaştırma: grafik yalnızca 91 gün gözlenen istasyonları gösterir. Seçilen istasyonun ayrıntısı yukarıdadır.'
    ),
    (
        'Köprü verisi gün kapsamı',
        'En az bir köprü kaydı bulunan gün'
    ),
    (
        '<p class="muted">Araştırmacı: Hafize Gonca Cömert</p>',
        '''<p class="muted">Araştırmacı: Hafize Gonca Cömert</p>
<p class="muted">V2 · Sabit veri sürümü · Toplu ulaşım: Ocak–Mart 2024 · Trafik: 2024</p>'''
    ),
    (
        'print("8 grafik ve 16 CSV analiz dosyası eklendi.")',
        'print("20 grafik ve 16 CSV analiz dosyası eklendi.")'
    )
]:
    guncelle(panel, eski, yeni)

subprocess.run([sys.executable, str(panel)], check=True)

print("\nV2 DUZELTMELERI TAMAMLANDI")
print("V1 dosyaları değiştirilmedi.")
