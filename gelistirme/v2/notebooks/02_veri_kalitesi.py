from pathlib import Path
import csv
from datetime import date, timedelta
import duckdb

KAYNAK = Path("panel/site/veri")
CIKTI = Path("gelistirme/v2/sonuclar")
con = duckdb.connect(":memory:")

ANAHTARLAR = {
    "hatlar": ["hat"],
    "hatlarin_gunluk_yolculugu": ["hat", "gun"],
    "hatlarin_saatlik_yolculugu": ["hat", "gun", "saat"],
    "istasyonlarin_saatlik_yolculugu":
        ["hat", "istasyon", "gun", "saat"],
    "koprulerin_saatlik_trafigi": ["kopru", "gun", "saat"],
    "trafik_haritasi_noktalari": ["nokta", "gun_turu", "saat"],
    "takvim": ["gun"]
}

kalite = []
kapsama = []
eksik_tarihler = []

def kaydet(ad, baslik, satirlar):
    with open(CIKTI / ad, "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(baslik)
        w.writerows(satirlar)

def sorgu(sql):
    return con.execute(sql).fetchall()

for ad, anahtar in ANAHTARLAR.items():
    dosya = KAYNAK / f"{ad}.parquet"

    con.execute(f"""
        CREATE OR REPLACE VIEW veri AS
        SELECT * FROM read_parquet('{dosya}')
    """)

    kolonlar = [r[0] for r in sorgu("DESCRIBE veri")]
    n = sorgu("SELECT count(*) FROM veri")[0][0]

    ayni_satir = n - sorgu("""
        SELECT count(*) FROM (SELECT DISTINCT * FROM veri)
    """)[0][0]

    anahtar_sql = ", ".join(anahtar)

    ayni_anahtar = n - sorgu(f"""
        SELECT count(*) FROM
        (SELECT DISTINCT {anahtar_sql} FROM veri)
    """)[0][0]

    kontroller = [
        ("Tekrarlanan tam satir", ayni_satir),
        ("Tekrarlanan anahtar", ayni_anahtar)
    ]

    if "saat" in kolonlar:
        gecersiz = sorgu("""
            SELECT count(*) FROM veri
            WHERE saat < 0 OR saat > 23
        """)[0][0]
        kontroller.append(("Gecersiz saat", gecersiz))

    for kolon in ["yolculuk", "arac", "hiz"]:
        if kolon in kolonlar:
            negatif = sorgu(f"""
                SELECT count(*) FROM veri
                WHERE {kolon} < 0
            """)[0][0]
            kontroller.append((f"Negatif {kolon}", negatif))

    print(f"\n{ad}: {n:,} satir")

    for kontrol, sorun in kontroller:
        durum = "GECTI" if sorun == 0 else "INCELENECEK"
        kalite.append([ad, kontrol, sorun, durum])
        print(f"  {kontrol}: {sorun:,} | {durum}")

    if "gun" in kolonlar:

        ilk = date(2024, 1, 1)
        son = (
            date(2024, 12, 31)
            if ad in ["takvim", "koprulerin_saatlik_trafigi"]
            else date(2024, 3, 31)
        )

        beklenen = {
            ilk + timedelta(days=i)
            for i in range((son - ilk).days + 1)
        }

        mevcut = {
            r[0] for r in sorgu("SELECT DISTINCT gun FROM veri")
        }

        eksikler = sorted(beklenen - mevcut)

        for gun in eksikler:
            eksik_tarihler.append([ad, gun])

        print(f"  Tarih kapsami: {len(mevcut & beklenen)}/{len(beklenen)} gun")
        print(f"  Kaydi olmayan gun: {len(eksikler)}")

        varlik = [k for k in anahtar if k not in ("gun", "saat")]

        if varlik:
            grup = ", ".join(varlik)
            olcum = (
                "count(DISTINCT (gun, saat))"
                if "saat" in kolonlar
                else "count(DISTINCT gun)"
            )

            satirlar = sorgu(f"""
                SELECT {grup}, min(gun), max(gun),
                       count(DISTINCT gun), {olcum}
                FROM veri GROUP BY {grup}
            """)

            for r in satirlar:
                varlik_adi = " / ".join(map(str, r[:-4]))
                bas, bit, gun_sayisi, gozlem = r[-4:]

                aktif_gun = (bit - bas).days + 1
                teorik = aktif_gun * (
                    24 if "saat" in kolonlar else 1
                )

                kapsama.append([
                    ad, varlik_adi, bas, bit,
                    aktif_gun, gun_sayisi, gozlem, teorik,
                    round(100 * gun_sayisi / aktif_gun, 4),
                    round(100 * gozlem / teorik, 4)
                ])

kaydet(
    "03_veri_kalitesi.csv",
    ["veri_seti", "kontrol", "sorun_sayisi", "durum"],
    kalite
)

kaydet(
    "04_kapsama_analizi.csv",
    ["veri_seti", "varlik", "ilk_gun", "son_gun",
     "aktif_donem_gun", "gozlenen_gun", "gozlem",
     "teorik_gozlem", "gun_kapsama_yuzde",
     "teorik_zaman_kapsama_yuzde"],
    kapsama
)

kaydet(
    "05_kaydi_olmayan_tarihler.csv",
    ["veri_seti", "tarih"],
    eksik_tarihler
)

con.close()

print("\nVERI KALITESI ANALIZI TAMAMLANDI")
print(f"Toplam kontrol: {len(kalite)}")
print(f"Gecen kontrol: {sum(r[3] == 'GECTI' for r in kalite)}")
print(f"Incelenecek kontrol: {sum(r[3] != 'GECTI' for r in kalite)}")
print("Uc CSV dosyasi olusturuldu.")
