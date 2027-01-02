from pathlib import Path
import time
import json
import duckdb
import pandas as pd
import numpy as np
from sklearn.model_selection import ParameterSampler

from v3_model_utils import (
    SEED, Preprocessor, model_olustur, metrikler
)

BASE = Path("gelistirme/v3")
SONUC = BASE / "sonuclar"
BASLA = time.perf_counter()

con = duckdb.connect(":memory:")

# Nihai test verisi optimizasyon sürecine alınmaz.

df = con.execute(f"""
    SELECT *
    FROM read_parquet(
        '{BASE / "veri/kopru_ml_model_verisi.parquet"}'
    )
    WHERE hedef_zamani < TIMESTAMP '2024-11-01'
    ORDER BY hedef_zamani, kopru
""").fetchdf()

assert len(df) == 33683

katlar = pd.read_csv(
    SONUC / "02_zamansal_ayrim.csv"
)

katlar = katlar[
    katlar["degerlendirme_turu"] == "validation"
]

assert len(katlar) == 5

# Her kat için ön işleme yalnızca eğitim verisine uydurulur.

hazir_katlar = []

for _, k in katlar.iterrows():

    bas = pd.Timestamp(k["egitim_baslangic"])
    sinir = pd.Timestamp(k["degerlendirme_baslangic"])
    son = pd.Timestamp(k["degerlendirme_bitis_haric"])

    tr = df[
        (df.hedef_zamani >= bas) &
        (df.hedef_zamani < sinir)
    ].copy()

    va = df[
        (df.hedef_zamani >= sinir) &
        (df.hedef_zamani < son)
    ].copy()

    assert len(tr) == k["egitim_n"]
    assert len(va) == k["degerlendirme_n"]
    assert tr.hedef_zamani.max() < va.hedef_zamani.min()

    pp = Preprocessor().fit(tr)

    xtr = pp.transform(tr)
    xva = pp.transform(va)

    assert list(xtr.columns) == list(xva.columns)

    hazir_katlar.append((
        k["kat"],
        xtr, tr["hedef_hiz"],
        xva, va
    ))

    print(
        f"{k['kat']}: {len(tr):,} egitim, "
        f"{len(va):,} validation, "
        f"{xtr.shape[1]} islenmis ozellik",
        flush=True
    )

# Hiperparametre arama uzayları

ARALIKLAR = {
    "RandomForest": {
        "n_estimators": [100, 180, 250],
        "max_depth": [8, 12, 16, None],
        "min_samples_leaf": [3, 6, 12],
        "max_features": [0.7, 1.0]
    },

    "XGBoost": {
        "n_estimators": [150, 250, 350],
        "max_depth": [3, 5, 7],
        "learning_rate": [0.03, 0.06, 0.1],
        "subsample": [0.8, 1.0],
        "colsample_bytree": [0.8, 1.0]
    },

    "LightGBM": {
        "n_estimators": [150, 250, 350],
        "num_leaves": [15, 31, 63],
        "learning_rate": [0.03, 0.06, 0.1],
        "min_child_samples": [15, 30, 60],
        "colsample_bytree": [0.8, 1.0]
    }
}

ADAYLAR = {
    "B5_Ridge": [
        {"alpha": a}
        for a in [0.01, 0.1, 1, 10, 100, 1000]
    ]
}

for model, aralik in ARALIKLAR.items():
    ADAYLAR[model] = list(
        ParameterSampler(
            aralik,
            n_iter=8,
            random_state=SEED
        )
    )

assert sum(map(len, ADAYLAR.values())) == 30

tum_katlar = []
aday_ozetleri = []
en_iyi_parametreler = {}
en_iyi_tahminler = []
sayac = 0

for ad, kombinasyonlar in ADAYLAR.items():

    print(f"\n=== {ad} ===", flush=True)

    en_iyi_skor = float("inf")
    en_iyi_kayit = None

    for aday, param in enumerate(kombinasyonlar, 1):

        kat_sonuclari = []
        aday_tahminler = []

        for kat, xtr, ytr, xva, va in hazir_katlar:

            t0 = time.perf_counter()
            model = model_olustur(ad, param)
            model.fit(xtr, ytr)

            p = model.predict(xva)
            assert np.isfinite(p).all()

            y = va["hedef_hiz"]
            m = metrikler(y, p)

            kayit = {
                "model": ad,
                "aday": aday,
                "kat": kat,
                "n": len(y),
                **m,
                "egitim_saniye": time.perf_counter()-t0,
                "parametreler": json.dumps(param)
            }

            kat_sonuclari.append(kayit)
            tum_katlar.append(kayit)

            tahmin = va[[
                "kopru", "hedef_zamani", "hedef_hiz"
            ]].copy()

            tahmin = tahmin.rename(
                columns={"hedef_hiz": "gercek"}
            )

            tahmin["tahmin"] = p
            tahmin["model"] = ad
            tahmin["aday"] = aday
            tahmin["kat"] = kat

            aday_tahminler.append(tahmin)

            sayac += 1

            print(
                f"[{sayac}/150] {ad} "
                f"Aday {aday} {kat} "
                f"MAE={m['mae']:.4f}",
                flush=True
            )

        d = pd.DataFrame(kat_sonuclari)

        ozet = {
            "model": ad,
            "aday": aday,
            "parametreler": json.dumps(param)
        }

        for m in ["mae", "rmse", "r2", "medae"]:
            ozet[m+"_ort"] = d[m].mean()
            ozet[m+"_std"] = d[m].std()

        aday_ozetleri.append(ozet)

        if ozet["mae_ort"] < en_iyi_skor:
            en_iyi_skor = ozet["mae_ort"]

            en_iyi_kayit = {
                "model": ad,
                "aday": aday,
                "parametreler": param,
                "mae_ort": en_iyi_skor
            }

            en_iyi_df = pd.concat(
                aday_tahminler, ignore_index=True
            )

        # Ara sonuçlar her adaydan sonra kaydedilir.

        pd.DataFrame(tum_katlar).to_csv(
            SONUC / "10_ml_tum_kat_sonuclari.csv",
            index=False, encoding="utf-8-sig"
        )

        pd.DataFrame(aday_ozetleri).to_csv(
            SONUC / "11_ml_optimizasyon_sonuclari.csv",
            index=False, encoding="utf-8-sig"
        )

    en_iyi_parametreler[ad] = en_iyi_kayit
    en_iyi_tahminler.append(en_iyi_df)

    print(
        f"EN IYI {ad}: {en_iyi_kayit}",
        flush=True
    )

assert sayac == 150

# Seçilen parametreleri ve doğrulama tahminlerini kaydet.

with open(
    BASE / "modeller/en_iyi_parametreler.json",
    "w", encoding="utf-8"
) as f:
    json.dump(
        en_iyi_parametreler, f,
        indent=2, ensure_ascii=False
    )

tahminler = pd.concat(
    en_iyi_tahminler, ignore_index=True
)

tahminler.to_csv(
    SONUC / "12_ml_dogrulama_tahminleri.csv",
    index=False, encoding="utf-8-sig"
)

ozet = pd.DataFrame(aday_ozetleri)

en_iyiler = (
    ozet.sort_values("mae_ort")
    .groupby("model", as_index=False)
    .first()
    .sort_values("mae_ort")
)

en_iyiler.to_csv(
    SONUC / "13_ml_en_iyi_modeller.csv",
    index=False, encoding="utf-8-sig"
)

# Köprü bazında performans

kopru_sonuclari = []

for (model, kat, kopru), g in tahminler.groupby(
    ["model", "kat", "kopru"]
):
    kopru_sonuclari.append({
        "model": model,
        "kat": kat,
        "kopru": kopru,
        "n": len(g),
        **metrikler(g["gercek"], g["tahmin"])
    })

pd.DataFrame(kopru_sonuclari).to_csv(
    SONUC / "14_ml_kopru_performansi.csv",
    index=False, encoding="utf-8-sig"
)

print("\n=== EN IYI ML MODELLERI ===")

print(en_iyiler[[
    "model", "mae_ort", "mae_std",
    "rmse_ort", "r2_ort", "medae_ort"
]].to_string(index=False))

print(
    f"\nToplam sure: "
    f"{(time.perf_counter()-BASLA)/60:.2f} dakika"
)

print("150 MODEL EGITIMI TAMAMLANDI.")
print("Nihai test verisi kullanilmadi.")
print("V1 ve V2 kaynaklari degistirilmedi.")
