from pathlib import Path
import json
import shutil
import pandas as pd

BASE = Path("gelistirme/v3")
SONUC = BASE / "sonuclar"
HEDEF = Path("panel/site/tahmin")

HEDEF.mkdir(parents=True, exist_ok=True)
(HEDEF / "sonuclar").mkdir(exist_ok=True)

def oku(ad):
    return pd.read_csv(SONUC / ad)

def kayit(df):
    return json.loads(df.to_json(
        orient="records",
        date_format="iso",
        double_precision=12
    ))

test = oku("15_nihai_test_performansi.csv")
kopru = oku("16_nihai_test_kopru_performansi.csv")
pred = oku("17_nihai_test_tahminleri.csv")
anomali = oku("23_anomali_tum_test.csv")

for df in [pred, anomali]:
    df["zaman"] = pd.to_datetime(
        df["hedef_zamani"]
    ).dt.strftime("%Y-%m-%dT%H:00")

profiller = {}

for (k, m), g in pred.groupby(["kopru", "model"]):
    profiller.setdefault(k, {})[m] = kayit(
        g[["zaman", "gercek", "tahmin", "hata"]]
    )

veri = {
    "performans": kayit(test),
    "kopru_performansi": kayit(kopru),
    "karsilastirma": kayit(
        oku("18_validation_test_karsilastirmasi.csv")
    ),
    "profiller": profiller,
    "shap": kayit(oku("19_shap_global_onem.csv")),
    "shap_kopru": kayit(oku("20_shap_kopru_onem.csv")),
    "shap_tekil": kayit(oku("21_shap_tekil_tahmin.csv")),
    "esikler": kayit(oku("22_anomali_esikleri.csv")),
    "anomali": kayit(anomali[[
        "kopru", "zaman", "gercek", "tahmin",
        "hata", "mutlak_hata", "seviye", "sapma_yonu"
    ]]),
    "dosyalar": [
        p.name for p in sorted(SONUC.glob("*.csv"))
    ]
}

assert len(test) == 8
assert len(pred) == 49680
assert len(anomali) == 6210
assert len(veri["dosyalar"]) == 26

for p in SONUC.glob("*.csv"):
    shutil.copy2(p, HEDEF / "sonuclar" / p.name)

(HEDEF / "veri.json").write_text(
    json.dumps(veri, ensure_ascii=False, allow_nan=False),
    encoding="utf-8"
)

print("WEB VERISI HAZIR")
print("Model sayisi:", len(test))
print("Tahmin kaydi:", len(pred))
print("CSV dosyasi:", len(veri["dosyalar"]))
