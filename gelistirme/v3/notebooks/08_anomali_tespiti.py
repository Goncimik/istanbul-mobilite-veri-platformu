from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

BASE = Path("gelistirme/v3")
SONUC = BASE / "sonuclar"
GORSEL = BASE / "gorseller"

cmap = plt.get_cmap("viridis")

RENK = {
    "Normal": cmap(0.35),
    "Uyarı": cmap(0.75),
    "Kritik": cmap(0.98)
}

# 1. Doğrulama ve nihai test tahminleri

val = pd.read_csv(
    SONUC / "12_ml_dogrulama_tahminleri.csv",
    parse_dates=["hedef_zamani"]
)

test = pd.read_csv(
    SONUC / "17_nihai_test_tahminleri.csv",
    parse_dates=["hedef_zamani", "tahmin_zamani"]
)

val = val[val.model == "LightGBM"].copy()
test = test[test.model == "LightGBM"].copy()

assert len(val) == 17845
assert len(test) == 6210

assert val.hedef_zamani.max() < test.hedef_zamani.min()

val["mutlak_hata"] = (
    val["gercek"] - val["tahmin"]
).abs()

# 2. Köprüye özgü eşikler
# Yalnızca doğrulama hatalarından hesaplanır.

esikler = val.groupby("kopru")["mutlak_hata"].agg(
    validation_n="count",
    uyari_esigi=lambda x: x.quantile(0.95),
    kritik_esigi=lambda x: x.quantile(0.99)
).reset_index()

assert (
    esikler.kritik_esigi >= esikler.uyari_esigi
).all()

esikler.to_csv(
    SONUC / "22_anomali_esikleri.csv",
    index=False, encoding="utf-8-sig"
)

# 3. Ayrılmış test dönemine uygula

test = test.merge(
    esikler, on="kopru",
    validate="many_to_one"
)

test["hata"] = test["gercek"] - test["tahmin"]
test["mutlak_hata"] = test["hata"].abs()

test["seviye"] = np.select(
    [
        test.mutlak_hata >= test.kritik_esigi,
        test.mutlak_hata >= test.uyari_esigi
    ],
    ["Kritik", "Uyarı"],
    default="Normal"
)

test["sapma_yonu"] = np.select(
    [test.hata < 0, test.hata > 0],
    ["Beklenenden düşük hız", "Beklenenden yüksek hız"],
    default="Sapma yok"
)

test["anomali"] = test.seviye != "Normal"

anomali = test[test.anomali].copy()

test.to_csv(
    SONUC / "23_anomali_tum_test.csv",
    index=False, encoding="utf-8-sig"
)

anomali.sort_values(
    "mutlak_hata", ascending=False
).to_csv(
    SONUC / "24_anomali_kayitlari.csv",
    index=False, encoding="utf-8-sig"
)

# 4. Köprü bazında özet

ozet = []

for kopru, g in test.groupby("kopru"):

    normal = int((g.seviye == "Normal").sum())
    uyari = int((g.seviye == "Uyarı").sum())
    kritik = int((g.seviye == "Kritik").sum())

    ozet.append({
        "kopru": kopru,
        "toplam": len(g),
        "normal": normal,
        "uyari": uyari,
        "kritik": kritik,
        "anomali": uyari + kritik,
        "anomali_yuzde": 100*(uyari+kritik)/len(g),
        "dusuk_hiz_sapmasi":
            int((g.anomali & (g.hata < 0)).sum()),
        "yuksek_hiz_sapmasi":
            int((g.anomali & (g.hata > 0)).sum())
    })

ozet = pd.DataFrame(ozet)

ozet.to_csv(
    SONUC / "25_anomali_kopru_ozeti.csv",
    index=False, encoding="utf-8-sig"
)

test["gun"] = test.hedef_zamani.dt.date

gunluk = test.groupby(
    ["gun", "kopru"]
).agg(
    gozlem=("anomali", "size"),
    anomali=("anomali", "sum")
).reset_index()

gunluk["anomali_yuzde"] = (
    100*gunluk.anomali/gunluk.gozlem
)

gunluk.to_csv(
    SONUC / "26_anomali_gunluk_ozet.csv",
    index=False, encoding="utf-8-sig"
)

# 5. Viridis grafikleri

plt.rcParams.update({
    "font.size": 10,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False
})

def kaydet(fig, ad):
    fig.savefig(
        GORSEL / ad,
        dpi=220, bbox_inches="tight",
        facecolor="white"
    )
    plt.close(fig)
    print("OLUSTURULDU:", ad)

# Grafik 1: Köprüye özgü anomali eşikleri

fig, ax = plt.subplots(figsize=(11, 6))

y = np.arange(len(esikler))

ax.barh(
    y-0.18, esikler.uyari_esigi,
    height=0.34, color=cmap(0.55),
    label="Uyarı eşiği (%95)"
)

ax.barh(
    y+0.18, esikler.kritik_esigi,
    height=0.34, color=cmap(0.95),
    label="Kritik eşik (%99)"
)

ax.set_yticks(y)
ax.set_yticklabels(esikler.kopru)
ax.invert_yaxis()
ax.set_xlabel("Mutlak tahmin hatası (km/sa)")
ax.set_title("Köprüye Özgü Anomali Eşikleri")
ax.legend()

kaydet(fig, "12_anomali_esikleri.png")

# Grafik 2: Anomali sayıları

fig, ax = plt.subplots(figsize=(11, 6))

ax.barh(
    ozet.kopru, ozet.uyari,
    color=RENK["Uyarı"], label="Uyarı"
)

ax.barh(
    ozet.kopru, ozet.kritik,
    left=ozet.uyari,
    color=RENK["Kritik"], label="Kritik"
)

for j, r in ozet.iterrows():
    ax.text(
        r.anomali+1, j,
        f"{r.anomali} (%{r.anomali_yuzde:.1f})",
        va="center"
    )

ax.set_xlim(0, max(1, ozet.anomali.max()*1.35))
ax.invert_yaxis()
ax.set_xlabel("Anomali olarak işaretlenen gözlem")
ax.set_title("Nihai Test: Köprü Bazında Anomali Sayısı")
ax.legend()

kaydet(fig, "13_anomali_kopru_sayilari.png")

# Grafik 3: Zamansal sapma profilleri

fig, axes = plt.subplots(
    5, 1, figsize=(15, 13),
    sharex=True
)

for ax, (kopru, g) in zip(
    axes, test.groupby("kopru")
):

    normal = g[g.seviye == "Normal"]
    uyari = g[g.seviye == "Uyarı"]
    kritik = g[g.seviye == "Kritik"]

    for ad, alt in [
        ("Normal", normal),
        ("Uyarı", uyari),
        ("Kritik", kritik)
    ]:

        ax.scatter(
            alt.hedef_zamani, alt.hata,
            s=9 if ad == "Normal" else 19,
            alpha=0.5 if ad == "Normal" else 0.9,
            color=RENK[ad],
            edgecolors="none",
            label=ad
        )

    u = g.uyari_esigi.iloc[0]
    k = g.kritik_esigi.iloc[0]

    for yy in [-u, u]:
        ax.axhline(
            yy, color=cmap(0.60),
            linestyle="--", linewidth=1
        )

    for yy in [-k, k]:
        ax.axhline(
            yy, color=cmap(0.95),
            linestyle=":", linewidth=1
        )

    ax.axhline(0, color="gray", linewidth=0.7)
    ax.set_title(kopru, loc="left")
    ax.set_ylabel("Hata (km/sa)")

axes[0].legend(ncol=3)
axes[-1].set_xlabel("Test dönemi: Kasım-Aralık 2024")

fig.suptitle(
    "LightGBM: Zamansal Trafik Sapmaları",
    fontweight="bold"
)

fig.tight_layout()

kaydet(fig, "14_anomali_zaman_profilleri.png")

# 6. Sonuç raporu

print("\n=== KOPRUYE OZGU ESIKLER ===")
print(esikler.to_string(index=False))

print("\n=== ANOMALI OZETI ===")
print(ozet.to_string(index=False))

n = len(test)

print("\n=== GENEL ANOMALI ISTATISTIKLERI ===")

for seviye in ["Normal", "Uyarı", "Kritik"]:

    s = int((test.seviye == seviye).sum())

    print(
        f"{seviye}: {s:,} (%{100*s/n:.2f})"
    )

print(
    f"Toplam anomali: {len(anomali):,} "
    f"(%{100*len(anomali)/n:.2f})"
)

print("\n=== EN BUYUK 10 SAPMA ===")

print(
    anomali.nlargest(10, "mutlak_hata")[[
        "kopru", "hedef_zamani",
        "gercek", "tahmin", "hata", "seviye"
    ]].to_string(index=False)
)

print("\nANOMALI TESPITI TAMAMLANDI.")
print("5 CSV ve 3 PNG dosyasi olusturuldu.")
print("Esikler test verisinden hesaplanmadi.")
print("Anomaliler dogrulanmis trafik olaylari degildir.")
print("V1 ve V2 dosyalari degistirilmedi.")
