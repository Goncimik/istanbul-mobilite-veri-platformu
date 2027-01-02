from pathlib import Path
import csv
import hashlib
import duckdb

KAYNAK = Path("panel/site/veri")
CIKTI = Path("gelistirme/v2/sonuclar")
CIKTI.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(":memory:")
envanter = []
degiskenler = []

dosyalar = sorted(KAYNAK.glob("*.parquet"))
assert len(dosyalar) == 7, "Beklenen 7 Parquet dosyası bulunamadı."

for dosya in dosyalar:
    tablo = con.read_parquet(str(dosya))
    n = tablo.count("*").fetchall()[0][0]
    kolonlar = tablo.columns
    tipler = tablo.types

    sha256 = hashlib.sha256(dosya.read_bytes()).hexdigest()

    envanter.append([
        dosya.name, n, len(kolonlar),
        dosya.stat().st_size, sha256
    ])

    print(f"\n{'=' * 65}")
    print(f"VERİ SETİ: {dosya.stem}")
    print(f"Satır: {n:,} | Sütun: {len(kolonlar)}")
    print("-" * 65)

    for kolon, tip in zip(kolonlar, tipler):
        ad = '"' + kolon.replace('"', '""') + '"'
        eksik = tablo.aggregate(
            f"count(*) - count({ad})"
        ).fetchall()[0][0]

        oran = round(100 * eksik / n, 4) if n else 0

        degiskenler.append([
            dosya.stem, kolon, str(tip), eksik, oran
        ])

        print(
            f"{kolon:<20} {str(tip):<12} "
            f"Eksik: {eksik:>8,} (%{oran:.4f})"
        )

with open(CIKTI / "01_veri_envanteri.csv", "w",
          newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow([
        "veri_seti", "satir_sayisi", "sutun_sayisi",
        "boyut_byte", "sha256"
    ])
    w.writerows(envanter)

with open(CIKTI / "02_eksik_veri_analizi.csv", "w",
          newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow([
        "veri_seti", "degisken", "veri_tipi",
        "eksik_sayisi", "eksik_yuzdesi"
    ])
    w.writerows(degiskenler)

con.close()

print(f"\n{'=' * 65}")
print(f"İncelenen veri seti: {len(envanter)}")
print(f"Toplam satır: {sum(x[1] for x in envanter):,}")
print("Analiz tamamlandı. İki CSV çıktı dosyası oluşturuldu.")
