from pathlib import Path
import json
import duckdb
import joblib
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from v3_model_utils import (
    Preprocessor, model_olustur, metrikler
)

BASE = Path("gelistirme/v3")
SONUC = BASE / "sonuclar"
GORSEL = BASE / "gorseller"
MODEL = BASE / "modeller"

ANA_MODEL = "LightGBM"
REFERANS = "B4_Historical_Conditional_Median"

con = duckdb.connect(":memory:")

df = con.execute(f"""
    SELECT *
    FROM read_parquet(
        '{BASE / "veri/kopru_ml_model_verisi.parquet"}'
    )
    ORDER BY hedef_zamani, kopru
""").fetchdf()

sinir = pd.Timestamp("2024-11-01")

tr = df[df.hedef_zamani < sinir].copy()
te = df[df.hedef_zamani >= sinir].copy()

assert len(tr) == 33683
assert len(te) == 6210
assert tr.hedef_zamani.max() < te.hedef_zamani.min()

print("Egitim:", len(tr))
print("Test:", len(te))

# 1. Ön işleme yalnızca eğitim verisine uydurulur.

pp = Preprocessor().fit(tr)

xtr = pp.transform(tr)
xte = pp.transform(te)

ytr = tr["hedef_hiz"]
yte = te["hedef_hiz"]

joblib.dump(
    pp, MODEL / "on_isleme.joblib",
    compress=3
)

with open(
    MODEL / "en_iyi_parametreler.json",
    encoding="utf-8"
) as f:
    parametreler = json.load(f)

performans = []
kopru_performansi = []
tahminler = []

def degerlendir(ad, p):

    p = np.asarray(p, dtype=float)

    assert len(p) == len(te)
    assert np.isfinite(p).all()

    m = metrikler(yte, p)

    d = te[[
        "kopru", "tahmin_zamani", "hedef_zamani",
        "hedef_hiz"
    ]].copy()

    d = d.rename(
        columns={"hedef_hiz": "gercek"}
    )

    d["model"] = ad
    d["tahmin"] = p
    d["hata"] = d["gercek"] - d["tahmin"]
    d["mutlak_hata"] = d["hata"].abs()

    makro_mae = []

    for kopru, g in d.groupby("kopru"):

        km = metrikler(
            g["gercek"], g["tahmin"]
        )

        makro_mae.append(km["mae"])

        kopru_performansi.append({
            "model": ad,
            "kopru": kopru,
            "n": len(g),
            **km
        })

    performans.append({
        "model": ad,
        "n": len(d),
        **m,
        "makro_mae": np.mean(makro_mae),
        "dogrulamada_secilen": ad == ANA_MODEL
    })

    tahminler.append(d)

    print(
        f"{ad:35s} "
        f"MAE={m['mae']:.4f} "
        f"RMSE={m['rmse']:.4f} "
        f"R2={m['r2']:.4f} "
        f"MedAE={m['medae']:.4f}",
        flush=True
    )

print("\n=== REFERANS MODELLER ===")

# 2. Baseline modeller

degerlendir(
    "B1_Persistence",
    te["hiz_mevcut"]
)

degerlendir(
    "B2_Daily_Seasonal_Naive",
    te["hiz_lag23"].fillna(te["hiz_mevcut"])
)

degerlendir(
    "B3_Weekly_Seasonal_Naive",
    te["hiz_lag167"].fillna(te["hiz_mevcut"])
)

# Köprü, saat ve gün türü medyanı:
# yalnızca Ocak-Ekim verisi.

def gun_turu(s):
    return np.where(
        s <= 5, "Hafta ici",
        np.where(s == 6, "Cumartesi", "Pazar")
    )

tr["gun_turu"] = gun_turu(tr["hafta_gunu"])
te["gun_turu"] = gun_turu(te["hafta_gunu"])

grup = tr.groupby([
    "kopru", "saat", "gun_turu"
])["hedef_hiz"].median()

kopru_medyan = tr.groupby(
    "kopru"
)["hedef_hiz"].median()

b4 = []

for r in te.itertuples():
    v = grup.get(
        (r.kopru, r.saat, r.gun_turu),
        np.nan
    )

    if pd.isna(v):
        v = kopru_medyan.get(
            r.kopru, r.hiz_mevcut
        )

    if pd.isna(v):
        v = r.hiz_mevcut

    b4.append(v)

degerlendir(REFERANS, b4)

joblib.dump(
    {
        "grup_medyan": grup,
        "kopru_medyan": kopru_medyan
    },
    MODEL / "historical_median.joblib",
    compress=3
)

# 3. Sabit hiperparametrelerle nihai model eğitimi

print("\n=== NIHAI ML MODELLERI ===")

for ad, bilgi in parametreler.items():

    model = model_olustur(
        ad, bilgi["parametreler"]
    )

    model.fit(xtr, ytr)

    p = model.predict(xte)

    degerlendir(ad, p)

    joblib.dump(
        model,
        MODEL / f"{ad}.joblib",
        compress=3
    )

# 4. Nihai performans tabloları

tablo = pd.DataFrame(performans)

assert len(tablo) == 8

b4_mae = tablo.loc[
    tablo.model == REFERANS, "mae"
].iloc[0]

tablo["b4_mae_iyilesme_yuzde"] = (
    100 * (b4_mae - tablo["mae"]) / b4_mae
)

tablo = tablo.sort_values("mae")

kopru_tablo = pd.DataFrame(kopru_performansi)
pred = pd.concat(tahminler, ignore_index=True)

assert len(pred) == 8 * 6210

tablo.to_csv(
    SONUC / "15_nihai_test_performansi.csv",
    index=False, encoding="utf-8-sig"
)

kopru_tablo.to_csv(
    SONUC / "16_nihai_test_kopru_performansi.csv",
    index=False, encoding="utf-8-sig"
)

pred.to_csv(
    SONUC / "17_nihai_test_tahminleri.csv",
    index=False, encoding="utf-8-sig"
)

# Doğrulama ile test sonuçlarının karşılaştırılması

bval = pd.read_csv(
    SONUC / "05_baseline_ortalama_performans.csv"
)

mval = pd.read_csv(
    SONUC / "13_ml_en_iyi_modeller.csv"
)

val = pd.concat(
    [bval, mval], ignore_index=True
)

karsilastir = val[[
    "model", "mae_ort", "mae_std",
    "rmse_ort", "r2_ort", "medae_ort"
]].merge(
    tablo, on="model",
    validate="one_to_one"
)

karsilastir.to_csv(
    SONUC / "18_validation_test_karsilastirmasi.csv",
    index=False, encoding="utf-8-sig"
)

# 5. Viridis görselleştirmeleri

cmap = plt.get_cmap("viridis")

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

# Grafik 1: Nihai model karşılaştırması

fig, ax = plt.subplots(figsize=(11, 6))

renk = cmap(
    np.linspace(0.85, 0.15, len(tablo))
)

bars = ax.barh(
    tablo["model"], tablo["mae"],
    color=renk
)

ax.invert_yaxis()
ax.bar_label(bars, fmt="%.3f", padding=5)
ax.set_xlim(0, tablo.mae.max()*1.18)
ax.set_xlabel("MAE (km/sa)")
ax.set_title("Nihai Test: Sekiz Modelin Karşılaştırılması")

kaydet(fig, "01_nihai_model_karsilastirmasi.png")

# Grafik 2: Köprü bazında MAE

pivot = kopru_tablo.pivot(
    index="kopru", columns="model", values="mae"
)

pivot = pivot[tablo["model"].tolist()]

fig, ax = plt.subplots(figsize=(13, 6))

im = ax.imshow(pivot.values, cmap="viridis_r")

ax.set_xticks(range(len(pivot.columns)))
ax.set_xticklabels(
    pivot.columns, rotation=40, ha="right"
)

ax.set_yticks(range(len(pivot.index)))
ax.set_yticklabels(pivot.index)

min_v = pivot.values.min()
max_v = pivot.values.max()

for i in range(len(pivot.index)):
    for j in range(len(pivot.columns)):
        v = pivot.iloc[i, j]

        color = (
            "white"
            if v > (min_v+max_v)/2
            else "black"
        )

        ax.text(
            j, i, f"{v:.2f}",
            ha="center", va="center",
            color=color
        )

fig.colorbar(im, ax=ax, label="MAE (km/sa)")
ax.set_title("Köprü Bazında Nihai Test Performansı")

kaydet(fig, "02_kopru_model_mae.png")

# Grafik 3: Ana model gerçek-tahmin ilişkisi

ana = pred[pred.model == ANA_MODEL]

fig, axes = plt.subplots(
    2, 3, figsize=(14, 9)
)

for i, (kopru, g) in enumerate(
    ana.groupby("kopru")
):

    ax = axes.flat[i]
    ax.scatter(
        g["gercek"], g["tahmin"],
        s=10, alpha=0.6,
        color=cmap(0.2+i*0.15)
    )

    lo = min(g.gercek.min(), g.tahmin.min())
    hi = max(g.gercek.max(), g.tahmin.max())

    ax.plot([lo, hi], [lo, hi], "--", color="gray")

    ax.set_title(kopru)
    ax.set_xlabel("Gerçek hız (km/sa)")
    ax.set_ylabel("Tahmin (km/sa)")
    ax.set_aspect("equal", adjustable="box")

axes.flat[-1].axis("off")

fig.suptitle(
    "LightGBM: Gerçek ve Tahmin Edilen Trafik Hızı",
    fontweight="bold"
)

fig.tight_layout()

kaydet(fig, "03_gercek_tahmin.png")

# Grafik 4: Artık dağılımı

fig, ax = plt.subplots(figsize=(10, 5))

ax.hist(
    ana["hata"], bins=45,
    color=cmap(0.65),
    edgecolor="white"
)

ax.axvline(0, color="black", linestyle="--")
ax.set_xlabel("Gerçek - tahmin (km/sa)")
ax.set_ylabel("Gözlem sayısı")
ax.set_title("LightGBM: Nihai Test Artık Dağılımı")

kaydet(fig, "04_artik_dagilimi.png")

# Grafik 5: İlk yedi takvim gününün saatlik tahminleri
# Eksik saatlerde çizgiler birleştirilmez.

ilk = ana.hedef_zamani.min().normalize()

zaman = pd.date_range(
    ilk, periods=7*24, freq="h"
)

fig, axes = plt.subplots(
    5, 1, figsize=(14, 12),
    sharex=True
)

for ax, (kopru, g) in zip(
    axes, ana.groupby("kopru")
):

    g = g.set_index("hedef_zamani").reindex(zaman)

    ax.plot(
        zaman, g["gercek"],
        color=cmap(0.25), label="Gerçek"
    )

    ax.plot(
        zaman, g["tahmin"],
        color=cmap(0.80), label="Tahmin",
        linestyle="--"
    )

    ax.set_title(kopru, loc="left")
    ax.set_ylabel("km/sa")

axes[0].legend()
axes[-1].set_xlabel("Tarih")

fig.suptitle(
    "LightGBM: Bir Saat İleri Tahminler",
    fontweight="bold"
)

fig.tight_layout()

kaydet(fig, "05_saatlik_tahmin_profilleri.png")

# 6. Sonuçlar

print("\n=== NIHAI TEST SONUCLARI ===")

print(tablo[[
    "model", "mae", "rmse", "r2",
    "medae", "makro_mae",
    "b4_mae_iyilesme_yuzde"
]].to_string(index=False))

print("\nDogrulamada secilen ana model:", ANA_MODEL)
print("Testte en dusuk MAE:", tablo.iloc[0]["model"])

print("\n=== LIGHTGBM KOPRU PERFORMANSI ===")

print(
    kopru_tablo[
        kopru_tablo.model == ANA_MODEL
    ].to_string(index=False)
)

print("\n8 MODEL NIHAI TESTI TAMAMLANDI.")
print("4 egitilmis ML modeli kaydedildi.")
print("4 CSV ve 5 PNG olusturuldu.")
print("Test verisiyle hiperparametre secilmedi.")
print("V1 ve V2 degistirilmedi.")
