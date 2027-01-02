from pathlib import Path
import duckdb
import joblib
import shap
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

BASE = Path("gelistirme/v3")
SONUC = BASE / "sonuclar"
GORSEL = BASE / "gorseller"
MODEL = BASE / "modeller"

SEED = 42
cmap = plt.get_cmap("viridis")

plt.rcParams.update({
    "font.size": 10,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False
})

# 1. Sabit model ve test verisi

model = joblib.load(MODEL / "LightGBM.joblib")
pp = joblib.load(MODEL / "on_isleme.joblib")

con = duckdb.connect(":memory:")

test = con.execute(f"""
SELECT *
FROM read_parquet(
    '{BASE / "veri/kopru_ml_model_verisi.parquet"}'
)
WHERE hedef_zamani >= TIMESTAMP '2024-11-01'
ORDER BY hedef_zamani, kopru
""").fetchdf()

x = pp.transform(test)
p = model.predict(x)

assert len(x) == 6210
assert x.shape[1] == 37

# Önceki nihai test tahminleriyle uyum

onceki = pd.read_csv(
    SONUC / "17_nihai_test_tahminleri.csv",
    parse_dates=["hedef_zamani"]
)

onceki = onceki[
    onceki.model == "LightGBM"
].sort_values(["hedef_zamani", "kopru"])

assert list(onceki.kopru) == list(test.kopru)

assert np.array_equal(
    onceki.hedef_zamani.to_numpy(),
    test.hedef_zamani.to_numpy()
)

assert np.allclose(onceki.tahmin, p)

# 2. TreeSHAP: LightGBM yerleşik katkı hesabı

katkilar = model.predict(
    x, pred_contrib=True
)

sv = np.asarray(katkilar[:, :-1])
base = np.asarray(katkilar[:, -1])

assert sv.shape == x.shape

# SHAP toplamsallık kontrolü:
# Baz tahmin + tüm SHAP katkıları = Model tahmini

shap_tahmin = base + sv.sum(axis=1)

fark = np.max(np.abs(shap_tahmin-p))

assert np.allclose(
    shap_tahmin, p, atol=1e-6
)

print("\n=== SHAP KALITE KONTROLU ===")
print("Test gozlemi:", len(x))
print("Islenmis ozellik:", x.shape[1])
print("En buyuk toplamsallik farki:", fark)
print("SHAP toplamsalligi: GECTI")

expl = shap.Explanation(
    values=sv,
    base_values=base,
    data=x.to_numpy(),
    feature_names=list(x.columns)
)

# 3. Genel değişken önemi

global_shap = pd.DataFrame({
    "degisken": x.columns,
    "ortalama_mutlak_shap": np.abs(sv).mean(axis=0),
    "ortalama_shap": sv.mean(axis=0)
}).sort_values(
    "ortalama_mutlak_shap",
    ascending=False
)

global_shap["onem_yuzde"] = (
    100 * global_shap["ortalama_mutlak_shap"]
    / global_shap["ortalama_mutlak_shap"].sum()
)

global_shap.to_csv(
    SONUC / "19_shap_global_onem.csv",
    index=False, encoding="utf-8-sig"
)

def kaydet(fig, ad):
    fig.savefig(
        GORSEL / ad,
        dpi=220, bbox_inches="tight",
        facecolor="white"
    )
    plt.close(fig)
    print("OLUSTURULDU:", ad, flush=True)

top = global_shap.head(15)

fig, ax = plt.subplots(figsize=(10, 7))

bars = ax.barh(
    top.degisken,
    top.ortalama_mutlak_shap,
    color=cmap(np.linspace(0.85, 0.2, len(top)))
)

ax.invert_yaxis()
ax.bar_label(bars, fmt="%.3f", padding=4)

ax.set_xlim(
    0, top.ortalama_mutlak_shap.max()*1.2
)

ax.set_xlabel("Ortalama |SHAP| (km/sa)")
ax.set_title("LightGBM: Global SHAP Değişken Önemi")

kaydet(fig, "06_shap_global_importance.png")

# 4. SHAP beeswarm

shap.plots.beeswarm(
    expl,
    max_display=15,
    color=cmap,
    show=False,
    plot_size=(11, 8)
)

fig = plt.gcf()
plt.title("LightGBM: SHAP Katkı Dağılımı")

kaydet(fig, "07_shap_beeswarm.png")

# 5. En önemli iki değişkenin dependence analizi

fig, axes = plt.subplots(
    1, 2, figsize=(14, 5)
)

for ax, ad in zip(
    axes, global_shap.degisken.head(2)
):

    j = list(x.columns).index(ad)

    sc = ax.scatter(
        x[ad], sv[:, j],
        c=x["hiz_mevcut"],
        cmap="viridis",
        s=10, alpha=0.6
    )

    ax.axhline(
        0, color="gray", linestyle="--"
    )

    ax.set_title(ad)
    ax.set_xlabel("İşlenmiş özellik değeri")
    ax.set_ylabel("SHAP katkısı (km/sa)")

    fig.colorbar(
        sc, ax=ax,
        label="Mevcut hız (km/sa)"
    )

fig.tight_layout()

kaydet(fig, "08_shap_dependence.png")

# 6. Köprü bazında SHAP

kopru_sonuclari = []

for kopru in sorted(test.kopru.unique()):

    mask = (test.kopru == kopru).to_numpy()

    for j, ad in enumerate(x.columns):

        kopru_sonuclari.append({
            "kopru": kopru,
            "degisken": ad,
            "n": mask.sum(),
            "ortalama_mutlak_shap":
                np.abs(sv[mask, j]).mean(),
            "ortalama_shap":
                sv[mask, j].mean()
        })

ks = pd.DataFrame(kopru_sonuclari)

ks.to_csv(
    SONUC / "20_shap_kopru_onem.csv",
    index=False, encoding="utf-8-sig"
)

fig, axes = plt.subplots(
    2, 3, figsize=(16, 10)
)

for ax, (kopru, g) in zip(
    axes.flat, ks.groupby("kopru")
):

    g = g.nlargest(
        8, "ortalama_mutlak_shap"
    )

    ax.barh(
        g.degisken,
        g.ortalama_mutlak_shap,
        color=cmap(np.linspace(0.85, 0.25, len(g)))
    )

    ax.invert_yaxis()
    ax.set_title(kopru, fontsize=10)
    ax.set_xlabel("Ortalama |SHAP|")

axes.flat[-1].axis("off")

fig.suptitle(
    "Köprülere Göre SHAP Değişken Önemleri",
    fontweight="bold"
)

fig.tight_layout()

kaydet(fig, "09_shap_kopru_bazli.png")

# 7. Tekil tahmin açıklaması
# Medyan mutlak hataya en yakın gözlem seçilir.

hata = np.abs(
    test.hedef_hiz.to_numpy() - p
)

i = int(
    np.argmin(np.abs(hata-np.median(hata)))
)

idx = np.argsort(-np.abs(sv[i]))[:8]

adlar = [x.columns[j] for j in idx]

degerler = [float(sv[i, j]) for j in idx]

adlar.append("Diğer özellikler")

degerler.append(
    float(sv[i].sum()-sum(degerler))
)

local = pd.DataFrame({
    "degisken": adlar,
    "shap_katkisi": degerler
})

local["kopru"] = test.iloc[i].kopru
local["hedef_zamani"] = test.iloc[i].hedef_zamani
local["gercek_hiz"] = test.iloc[i].hedef_hiz
local["tahmin_hiz"] = p[i]
local["baz_tahmin"] = base[i]

local.to_csv(
    SONUC / "21_shap_tekil_tahmin.csv",
    index=False, encoding="utf-8-sig"
)

# Viridis waterfall

fig, ax = plt.subplots(figsize=(11, 7))

bas = float(base[i])

for j, (ad, katki) in enumerate(
    zip(adlar, degerler)
):

    son = bas + katki

    ax.barh(
        j, abs(katki),
        left=min(bas, son),
        color=cmap(0.8 if katki >= 0 else 0.15)
    )

    ax.text(
        (bas+son)/2, j,
        f"{katki:+.2f}",
        ha="center", va="center",
        fontsize=9, color="black"
        if katki >= 0 else "white"
    )

    if j < len(adlar)-1:
        ax.plot(
            [son, son], [j, j+1],
            color="gray", linestyle=":"
        )

    bas = son

ax.set_yticks(range(len(adlar)))
ax.set_yticklabels(adlar)
ax.invert_yaxis()

ax.axvline(
    base[i],
    color="gray", linestyle="--",
    label=f"Baz tahmin: {base[i]:.2f}"
)

ax.axvline(
    p[i], color=cmap(0.5),
    linewidth=2,
    label=f"Model tahmini: {p[i]:.2f}"
)

ax.set_xlabel("Tahmin edilen hız (km/sa)")

ax.set_title(
    f"SHAP Waterfall: {test.iloc[i].kopru}\n"
    f"Gerçek: {test.iloc[i].hedef_hiz:.2f} | "
    f"Tahmin: {p[i]:.2f} km/sa"
)

ax.legend(loc="best")

kaydet(fig, "10_shap_waterfall.png")

# 8. Köprüler arası özellik önem ısı haritası

pv = ks.pivot(
    index="kopru",
    columns="degisken",
    values="ortalama_mutlak_shap"
)

pv = pv[global_shap.degisken.head(12).tolist()]

fig, ax = plt.subplots(figsize=(14, 6))

im = ax.imshow(pv.values, cmap="viridis")

ax.set_xticks(range(len(pv.columns)))
ax.set_xticklabels(
    pv.columns, rotation=45, ha="right"
)

ax.set_yticks(range(len(pv.index)))
ax.set_yticklabels(pv.index)

for a in range(len(pv.index)):
    for b in range(len(pv.columns)):
        v = pv.iloc[a, b]
        ax.text(
            b, a, f"{v:.2f}",
            ha="center", va="center",
            fontsize=8,
            color="white"
            if v < pv.values.max()*0.55
            else "black"
        )

fig.colorbar(
    im, ax=ax,
    label="Ortalama |SHAP| (km/sa)"
)

ax.set_title("Köprüler Arası SHAP Önem Karşılaştırması")

fig.tight_layout()

kaydet(fig, "11_shap_kopru_heatmap.png")

# 9. Tüm SHAP katkılarını yeniden kullanılabilir
# Parquet dosyası olarak sakla.

shap_veri = pd.DataFrame(
    sv, columns=list(x.columns)
)

shap_veri.insert(0, "kopru", test.kopru.to_numpy())
shap_veri.insert(
    1, "hedef_zamani",
    test.hedef_zamani.to_numpy()
)

shap_veri["baz_tahmin"] = base
shap_veri["tahmin"] = p
shap_veri["gercek_hiz"] = test.hedef_hiz.to_numpy()

shap_veri.to_parquet(
    BASE / "veri/shap_test_katkilari.parquet",
    index=False
)

print("\n=== EN ONEMLI 15 OZELLIK ===")
print(global_shap.head(15).to_string(index=False))

print("\n=== TEKIL TAHMIN ===")
print("Kopru:", test.iloc[i].kopru)
print("Gercek hiz:", test.iloc[i].hedef_hiz)
print("Tahmin:", p[i])
print("Baz tahmin:", base[i])

print("\nSHAP ANALIZI TAMAMLANDI.")
print("6210 test gozlemi aciklandi.")
print("6 PNG, 3 CSV ve 1 Parquet olusturuldu.")
print("Model yeniden egitilmedi.")
print("V1 ve V2 dosyalari degistirilmedi.")
