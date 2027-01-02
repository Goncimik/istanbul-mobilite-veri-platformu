from pathlib import Path
import csv
import duckdb

SEED = 42
BASE = Path("gelistirme/v3")
KAYNAK = Path("panel/site/veri")
con = duckdb.connect(":memory:")

# 1. Kaynak veriler

con.execute(f"""
CREATE VIEW trafik AS
SELECT *,
    CAST(gun AS TIMESTAMP)
    + saat * INTERVAL '1 hour' AS zaman
FROM read_parquet(
    '{KAYNAK / "koprulerin_saatlik_trafigi.parquet"}'
)
""")

con.execute(f"""
CREATE VIEW takvim AS
SELECT *
FROM read_parquet('{KAYNAK / "takvim.parquet"}')
""")

# 2. Zaman pencereleri
# Mevcut saat dahil, yalnızca geçmiş ölçümler

con.execute("""
CREATE VIEW gecmis AS
SELECT *,
    CASE WHEN COUNT(hiz) OVER w3 = 3
        THEN AVG(hiz) OVER w3
    END AS hiz_ort_3s,
    CASE WHEN COUNT(hiz) OVER w6 = 6
        THEN AVG(hiz) OVER w6
    END AS hiz_ort_6s
FROM trafik
WINDOW
    w3 AS (
        PARTITION BY kopru ORDER BY zaman
        RANGE BETWEEN INTERVAL '2 hours' PRECEDING
        AND CURRENT ROW
    ),
    w6 AS (
        PARTITION BY kopru ORDER BY zaman
        RANGE BETWEEN INTERVAL '5 hours' PRECEDING
        AND CURRENT ROW
    )
""")

# 3. Özellikler ve bir saat sonraki hedef
# INNER JOIN: yalnızca gerçekten gözlenen hedefler

con.execute("""
CREATE TABLE ml_veri AS
SELECT
    t.kopru,
    t.zaman AS tahmin_zamani,
    y.zaman AS hedef_zamani,

    t.hiz AS hiz_mevcut,
    t.arac AS arac_mevcut,

    l1.hiz AS hiz_lag1,
    l3.hiz AS hiz_lag3,
    l24.hiz AS hiz_lag24,
    l168.hiz AS hiz_lag168,

    l1.arac AS arac_lag1,
    l3.arac AS arac_lag3,
    l24.arac AS arac_lag24,
    l168.arac AS arac_lag168,

    t.hiz_ort_3s,
    t.hiz_ort_6s,

    EXTRACT(HOUR FROM y.zaman) AS saat,
    EXTRACT(ISODOW FROM y.zaman) AS hafta_gunu,
    EXTRACT(MONTH FROM y.zaman) AS ay,

    CASE
        WHEN EXTRACT(ISODOW FROM y.zaman) IN (6, 7)
        THEN 1 ELSE 0
    END AS hafta_sonu,

    CAST(k.resmi_tatil AS INTEGER) AS resmi_tatil,

    CASE
        WHEN EXTRACT(HOUR FROM y.zaman)
            IN (7, 8, 9, 16, 17, 18)
        THEN 1 ELSE 0
    END AS yogun_saat,

    y.hiz AS hedef_hiz

FROM gecmis t

INNER JOIN trafik y
    ON t.kopru = y.kopru
    AND y.zaman = t.zaman + INTERVAL '1 hour'

LEFT JOIN trafik l1
    ON t.kopru = l1.kopru
    AND l1.zaman = t.zaman - INTERVAL '1 hour'

LEFT JOIN trafik l3
    ON t.kopru = l3.kopru
    AND l3.zaman = t.zaman - INTERVAL '3 hours'

LEFT JOIN trafik l24
    ON t.kopru = l24.kopru
    AND l24.zaman = t.zaman - INTERVAL '24 hours'

LEFT JOIN trafik l168
    ON t.kopru = l168.kopru
    AND l168.zaman = t.zaman - INTERVAL '168 hours'

LEFT JOIN takvim k
    ON CAST(y.zaman AS DATE) = k.gun

ORDER BY t.zaman, t.kopru
""")

# 4. Kalite kontrolleri

n = con.execute(
    "SELECT COUNT(*) FROM ml_veri"
).fetchall()[0][0]

assert n == 39893, f"Beklenmeyen satir sayisi: {n}"

kontroller = {
    "Eksik hedef": """
        SELECT COUNT(*) FROM ml_veri
        WHERE hedef_hiz IS NULL
    """,
    "Yanlis tahmin ufku": """
        SELECT COUNT(*) FROM ml_veri
        WHERE hedef_zamani - tahmin_zamani
              != INTERVAL '1 hour'
    """,
    "Tekrarlanan anahtar": """
        SELECT COUNT(*) FROM (
            SELECT kopru, tahmin_zamani
            FROM ml_veri
            GROUP BY kopru, tahmin_zamani
            HAVING COUNT(*) > 1
        )
    """,
    "Negatif hedef hiz": """
        SELECT COUNT(*) FROM ml_veri
        WHERE hedef_hiz < 0
    """,
    "Eksik tatil bilgisi": """
        SELECT COUNT(*) FROM ml_veri
        WHERE resmi_tatil IS NULL
    """
}

print("\n=== KALITE KONTROLLERI ===")

for ad, sql in kontroller.items():
    sonuc = con.execute(sql).fetchall()[0][0]
    print(f"{ad}: {sonuc}")
    assert sonuc == 0, ad

# 5. Özellik envanteri ve eksik veri raporu

print("\n=== OZELLIK ENVANTERI ===")

kolonlar = con.execute(
    "DESCRIBE ml_veri"
).fetchall()

envanter = []

for kolon in kolonlar:
    ad, tip = kolon[:2]

    eksik = con.execute(f"""
        SELECT COUNT(*) FROM ml_veri
        WHERE "{ad}" IS NULL
    """).fetchall()[0][0]

    oran = round(100 * eksik / n, 4)
    envanter.append((ad, tip, eksik, oran))

    print(
        f"{ad:22s} {tip:15s} "
        f"Eksik: {eksik:6d} (%{oran})"
    )

with open(
    BASE / "sonuclar/01_ml_ozellik_envanteri.csv",
    "w", encoding="utf-8-sig", newline=""
) as f:
    w = csv.writer(f)
    w.writerow([
        "degisken", "veri_tipi",
        "eksik_sayi", "eksik_yuzde"
    ])
    w.writerows(envanter)

# 6. Veri setini ayrı klasöre kaydet

hedef = BASE / "veri/kopru_ml_verisi.parquet"

con.execute(f"""
COPY ml_veri TO '{hedef}'
(FORMAT PARQUET, COMPRESSION ZSTD)
""")

print("\n=== KOPRU BAZINDA ML GOZLEMLERI ===")

for row in con.execute("""
    SELECT kopru, COUNT(*)
    FROM ml_veri
    GROUP BY kopru
    ORDER BY kopru
""").fetchall():
    print(row)

print("\n=== ML VERI SETI HAZIR ===")
print(f"Toplam gozlem: {n:,}")
print(f"Toplam sutun: {len(kolonlar)}")
print(f"Veri dosyasi: {hedef}")
print("Tahmin ufku: 1 saat")
print("Eksik hedefler doldurulmadi.")
print("V1 ve V2 kaynaklari degistirilmedi.")
