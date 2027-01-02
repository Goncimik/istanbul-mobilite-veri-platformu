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

# Tarih aralıklarının bitiş sınırı dahil değildir.

KATLAR = [
    ("Kat_1", "2024-01-01", "2024-06-01", "2024-07-01"),
    ("Kat_2", "2024-01-01", "2024-07-01", "2024-08-01"),
    ("Kat_3", "2024-01-01", "2024-08-01", "2024-09-01"),
    ("Kat_4", "2024-01-01", "2024-09-01", "2024-10-01"),
    ("Kat_5", "2024-01-01", "2024-10-01", "2024-11-01"),
    ("Nihai", "2024-01-01", "2024-11-01", "2025-01-01")
]

def donem(baslangic, bitis):
    return con.execute("""
        SELECT
            COUNT(*),
            MIN(hedef_zamani),
            MAX(hedef_zamani),
            COUNT(DISTINCT kopru)
        FROM ml
        WHERE hedef_zamani >= CAST(? AS TIMESTAMP)
          AND hedef_zamani < CAST(? AS TIMESTAMP)
    """, [baslangic, bitis]).fetchall()[0]

ozet = []
detay = []

print("\n=== GENISLEYEN PENCERE DOGRULAMASI ===")

for ad, bas, sinir, son in KATLAR:

    egitim = donem(bas, sinir)
    degerlendirme = donem(sinir, son)

    assert egitim[0] > 0
    assert degerlendirme[0] > 0
    assert egitim[2] < degerlendirme[1]
    assert egitim[3] == 5
    assert degerlendirme[3] == 5

    tur = "test" if ad == "Nihai" else "validation"

    print(f"\n{ad}")
    print(f"  Egitim: {egitim[0]:,} gozlem")
    print(f"  Tarihler: {egitim[1]} - {egitim[2]}")
    print(f"  {tur}: {degerlendirme[0]:,} gozlem")
    print(f"  Tarihler: {degerlendirme[1]} - {degerlendirme[2]}")
    print("  Zamansal ayrim: GECTI")
    print("  Bes kopru kapsami: GECTI")

    ozet.append([
        ad, bas, sinir, sinir, son,
        egitim[0], degerlendirme[0], tur
    ])

    for bolum, ilk, son_tarih in [
        ("train", bas, sinir),
        (tur, sinir, son)
    ]:
        satirlar = con.execute("""
            SELECT kopru, COUNT(*)
            FROM ml
            WHERE hedef_zamani >= CAST(? AS TIMESTAMP)
              AND hedef_zamani < CAST(? AS TIMESTAMP)
            GROUP BY kopru
            ORDER BY kopru
        """, [ilk, son_tarih]).fetchall()

        for kopru, n in satirlar:
            detay.append([ad, bolum, kopru, n])

# Nihai eğitim ve test toplamı ana veriyle eşit olmalı.

toplam = con.execute(
    "SELECT COUNT(*) FROM ml"
).fetchall()[0][0]

nihai_egitim = ozet[-1][5]
nihai_test = ozet[-1][6]

assert nihai_egitim + nihai_test == toplam

def kaydet(ad, baslik, satirlar):
    with open(
        BASE / "sonuclar" / ad,
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        w = csv.writer(f)
        w.writerow(baslik)
        w.writerows(satirlar)

kaydet(
    "02_zamansal_ayrim.csv",
    [
        "kat", "egitim_baslangic", "egitim_bitis_haric",
        "degerlendirme_baslangic", "degerlendirme_bitis_haric",
        "egitim_n", "degerlendirme_n", "degerlendirme_turu"
    ],
    ozet
)

kaydet(
    "03_kopru_bazli_kat_kapsami.csv",
    ["kat", "bolum", "kopru", "gozlem"],
    detay
)

print("\n=== NIHAI VERI AYRIMI ===")
print(f"Toplam: {toplam:,}")
print(f"Egitim: {nihai_egitim:,} (%{100*nihai_egitim/toplam:.2f})")
print(f"Test: {nihai_test:,} (%{100*nihai_test/toplam:.2f})")

print("\n5 dogrulama kati hazir.")
print("Nihai test donemi ayrildi.")
print("Eksik veri doldurma yapilmadi.")
print("Model egitilmedi.")
print("ZAMANSAL AYRIM TAMAMLANDI.")
