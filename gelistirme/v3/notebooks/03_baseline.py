from pathlib import Path
import csv
import math
import statistics
import duckdb

BASE = Path("gelistirme/v3")
con = duckdb.connect(":memory:")

con.execute(f"""
CREATE VIEW ml AS
SELECT *,
    CASE
        WHEN hafta_gunu <= 5 THEN 'Hafta ici'
        WHEN hafta_gunu = 6 THEN 'Cumartesi'
        ELSE 'Pazar'
    END AS gun_turu
FROM read_parquet(
    '{BASE / "veri/kopru_ml_verisi.parquet"}'
)
""")

con.execute("""
CREATE VIEW trafik AS
SELECT *,
    CAST(gun AS TIMESTAMP)
    + saat * INTERVAL '1 hour' AS zaman
FROM read_parquet(
    'panel/site/veri/koprulerin_saatlik_trafigi.parquet'
)
""")

MODELLER = [
    "B1_Persistence",
    "B2_Daily_Seasonal_Naive",
    "B3_Weekly_Seasonal_Naive",
    "B4_Historical_Conditional_Median"
]

def tahminler(baslangic, sinir, son):
    return con.execute("""
    WITH egitim AS (
        SELECT * FROM ml
        WHERE hedef_zamani >= CAST(? AS TIMESTAMP)
          AND hedef_zamani < CAST(? AS TIMESTAMP)
    ),
    grup AS (
        SELECT
            kopru, saat, gun_turu,
            MEDIAN(hedef_hiz) AS medyan
        FROM egitim
        GROUP BY kopru, saat, gun_turu
    ),
    kopru_medyan AS (
        SELECT kopru,
            MEDIAN(hedef_hiz) AS medyan
        FROM egitim
        GROUP BY kopru
    ),
    dogrulama AS (
        SELECT * FROM ml
        WHERE hedef_zamani >= CAST(? AS TIMESTAMP)
          AND hedef_zamani < CAST(? AS TIMESTAMP)
    )
    SELECT
        v.kopru,
        v.hedef_zamani,
        v.hedef_hiz,

        v.hiz_mevcut AS b1,

        COALESCE(d.hiz, v.hiz_mevcut) AS b2,

        COALESCE(w.hiz, v.hiz_mevcut) AS b3,

        COALESCE(
            g.medyan, k.medyan, v.hiz_mevcut
        ) AS b4,

        CASE WHEN d.hiz IS NULL
            THEN 1 ELSE 0 END AS b2_fallback,

        CASE WHEN w.hiz IS NULL
            THEN 1 ELSE 0 END AS b3_fallback,

        CASE WHEN g.medyan IS NULL
            THEN 1 ELSE 0 END AS b4_fallback

    FROM dogrulama v

    LEFT JOIN trafik d
        ON v.kopru = d.kopru
        AND d.zaman =
            v.hedef_zamani - INTERVAL '24 hours'

    LEFT JOIN trafik w
        ON v.kopru = w.kopru
        AND w.zaman =
            v.hedef_zamani - INTERVAL '168 hours'

    LEFT JOIN grup g
        ON v.kopru = g.kopru
        AND v.saat = g.saat
        AND v.gun_turu = g.gun_turu

    LEFT JOIN kopru_medyan k
        ON v.kopru = k.kopru

    ORDER BY v.hedef_zamani, v.kopru
    """, [baslangic, sinir, sinir, son]).fetchall()

def metrikler(gercek, tahmin):
    hata = [a-b for a,b in zip(gercek,tahmin)]
    mutlak = [abs(x) for x in hata]

    mae = statistics.mean(mutlak)
    rmse = math.sqrt(statistics.mean(
        [x*x for x in hata]
    ))

    medae = statistics.median(mutlak)

    ort = statistics.mean(gercek)
    sst = sum((x-ort)**2 for x in gercek)
    sse = sum(x*x for x in hata)
    r2 = 1 - sse/sst if sst > 0 else None

    return mae, rmse, r2, medae

def kaydet(ad, baslik, satirlar):
    with open(
        BASE / "sonuclar" / ad,
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        w = csv.writer(f)
        w.writerow(baslik)
        w.writerows(satirlar)

with open(
    BASE / "sonuclar/02_zamansal_ayrim.csv",
    encoding="utf-8-sig"
) as f:
    katlar = [
        r for r in csv.DictReader(f)
        if r["degerlendirme_turu"] == "validation"
    ]

assert len(katlar) == 5

sonuclar = []
kopru_sonuclari = []
tahmin_kayitlari = []
fallback_raporu = []

for kat in katlar:

    ad = kat["kat"]
    son = kat["degerlendirme_bitis_haric"]

    # Nihai test dönemi kesinlikle kullanılmaz.
    assert son <= "2024-11-01"

    veri = tahminler(
        kat["egitim_baslangic"],
        kat["degerlendirme_baslangic"],
        son
    )

    assert len(veri) == int(kat["degerlendirme_n"])

    print(f"\n=== {ad} | N={len(veri):,} ===")

    for i, model in enumerate(MODELLER):

        gercek = [r[2] for r in veri]
        tahmin = [r[3+i] for r in veri]

        assert all(
            x is not None and math.isfinite(x)
            for x in tahmin
        )

        mae, rmse, r2, medae = metrikler(
            gercek, tahmin
        )

        sonuclar.append([
            ad, model, len(veri),
            mae, rmse, r2, medae
        ])

        print(
            f"{model:35s} "
            f"MAE={mae:.4f} "
            f"RMSE={rmse:.4f} "
            f"R2={r2:.4f} "
            f"MedAE={medae:.4f}"
        )

        flags = [
            0 if i == 0 else r[6+i]
            for r in veri
        ]

        fallback_raporu.append([
            ad, model, len(veri),
            sum(flags),
            100*sum(flags)/len(veri)
        ])

        for r, flag in zip(veri, flags):
            tahmin_kayitlari.append([
                ad, model, r[0], r[1],
                r[2], r[3+i], flag
            ])

        for kopru in sorted(set(r[0] for r in veri)):
            alt = [r for r in veri if r[0] == kopru]

            m = metrikler(
                [r[2] for r in alt],
                [r[3+i] for r in alt]
            )

            kopru_sonuclari.append([
                ad, model, kopru, len(alt), *m
            ])

# Beş katın eşit ağırlıklı ortalama performansı

ozet = []

for model in MODELLER:
    rows = [r for r in sonuclar if r[1] == model]

    sonuc = [model]

    for j in range(3, 7):
        degerler = [
            r[j] for r in rows
            if r[j] is not None
        ]
        sonuc.extend([
            statistics.mean(degerler),
            statistics.stdev(degerler)
            if len(degerler) > 1 else 0
        ])

    ozet.append(sonuc)

ozet.sort(key=lambda r: r[1])

kaydet(
    "04_baseline_kat_performansi.csv",
    ["kat","model","n","mae","rmse","r2","medae"],
    sonuclar
)

kaydet(
    "05_baseline_ortalama_performans.csv",
    [
        "model","mae_ort","mae_std",
        "rmse_ort","rmse_std",
        "r2_ort","r2_std",
        "medae_ort","medae_std"
    ],
    ozet
)

kaydet(
    "06_baseline_kopru_performansi.csv",
    ["kat","model","kopru","n","mae","rmse","r2","medae"],
    kopru_sonuclari
)

kaydet(
    "07_baseline_dogrulama_tahminleri.csv",
    [
        "kat","model","kopru","hedef_zamani",
        "gercek","tahmin","fallback"
    ],
    tahmin_kayitlari
)

kaydet(
    "08_baseline_fallback_raporu.csv",
    ["kat","model","n","fallback_n","fallback_yuzde"],
    fallback_raporu
)

print("\n=== ORTALAMA MAE SIRALAMASI ===")

for i, r in enumerate(ozet, 1):
    print(
        f"{i}. {r[0]} | "
        f"MAE={r[1]:.4f} +/- {r[2]:.4f} | "
        f"RMSE={r[3]:.4f} | "
        f"R2={r[5]:.4f} | "
        f"MedAE={r[7]:.4f}"
    )

print("\nEn basarili B1-B4 referansi:", ozet[0][0])
print("4 model x 5 kat = 20 degerlendirme tamamlandi.")
print("5 CSV sonuc dosyasi olusturuldu.")
print("Nihai test verisi degerlendirilmedi.")
print("V1 ve V2 dosyalari degistirilmedi.")
