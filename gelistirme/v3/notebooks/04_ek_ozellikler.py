from pathlib import Path
import csv
import duckdb

BASE = Path("gelistirme/v3")
con = duckdb.connect(":memory:")

con.execute(f"""
CREATE VIEW ml AS
SELECT *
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

# Tahmin hedefinin bir gün ve bir hafta önceki
# aynı saatlerine karşılık gelen geçmiş hızlar.

con.execute("""
CREATE TABLE ml_genisletilmis AS
SELECT
    m.*,
    d.hiz AS hiz_lag23,
    w.hiz AS hiz_lag167
FROM ml m
LEFT JOIN trafik d
    ON m.kopru = d.kopru
    AND d.zaman =
        m.tahmin_zamani - INTERVAL '23 hours'
LEFT JOIN trafik w
    ON m.kopru = w.kopru
    AND w.zaman =
        m.tahmin_zamani - INTERVAL '167 hours'
ORDER BY m.tahmin_zamani, m.kopru
""")

n = con.execute("""
SELECT COUNT(*) FROM ml_genisletilmis
""").fetchall()[0][0]

assert n == 39893

tekrar = con.execute("""
SELECT COUNT(*) FROM (
    SELECT kopru, tahmin_zamani
    FROM ml_genisletilmis
    GROUP BY kopru, tahmin_zamani
    HAVING COUNT(*) > 1
)
""").fetchall()[0][0]

assert tekrar == 0

fark = con.execute("""
SELECT COUNT(*) FROM (
    SELECT * FROM ml
    EXCEPT
    SELECT * EXCLUDE (hiz_lag23, hiz_lag167)
    FROM ml_genisletilmis
)
""").fetchall()[0][0]

assert fark == 0

ozet = []

for ad, tip, *_ in con.execute(
    "DESCRIBE ml_genisletilmis"
).fetchall():

    eksik = con.execute(f"""
        SELECT COUNT(*) FROM ml_genisletilmis
        WHERE "{ad}" IS NULL
    """).fetchall()[0][0]

    oran = round(100*eksik/n, 4)
    ozet.append([ad, tip, eksik, oran])

    print(f"{ad:22s} Eksik: {eksik:6d} (%{oran})")

with open(
    BASE / "sonuclar/09_genisletilmis_ozellik_envanteri.csv",
    "w", encoding="utf-8-sig", newline=""
) as f:
    w = csv.writer(f)
    w.writerow([
        "degisken","veri_tipi",
        "eksik_sayi","eksik_yuzde"
    ])
    w.writerows(ozet)

con.execute(f"""
COPY ml_genisletilmis TO
'{BASE / "veri/kopru_ml_model_verisi.parquet"}'
(FORMAT PARQUET, COMPRESSION ZSTD)
""")

print("\n=== GENISLETILMIS ML VERISI HAZIR ===")
print(f"Gozlem: {n:,}")
print(f"Sutun: {len(ozet)}")
print("Onceki veri seti korundu.")
print("Yeni ozellikler eklendi.")

