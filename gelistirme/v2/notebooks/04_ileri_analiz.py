from pathlib import Path
import csv
import duckdb

KAYNAK = Path("panel/site/veri")
CIKTI = Path("gelistirme/v2/sonuclar")

con = duckdb.connect(":memory:")

for ad in [
    "koprulerin_saatlik_trafigi",
    "hatlarin_saatlik_yolculugu",
    "istasyonlarin_saatlik_yolculugu",
    "hatlarin_gunluk_yolculugu",
    "hatlar",
    "takvim"
]:
    con.execute(f"""
        CREATE VIEW {ad} AS
        SELECT * FROM read_parquet(
            '{KAYNAK / (ad + ".parquet")}'
        )
    """)

def analiz(ad, sql, limit=10):
    cur = con.execute(sql)
    baslik = [c[0] for c in cur.description]
    satirlar = cur.fetchall()

    with open(CIKTI / ad, "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(baslik)
        w.writerows(satirlar)

    print(f"\n{'=' * 65}")
    print(f"{ad} | {len(satirlar)} satir")
    print(baslik)

    for r in satirlar[:limit]:
        print(r)

# 1. Köprü korelasyonunun saat ve gün türüne göre
#    gruplama etkisinden arındırılması

analiz("11_kopru_korelasyon_kosullu.csv", """
    WITH veri AS (
        SELECT k.*, t.gun_turu
        FROM koprulerin_saatlik_trafigi k
        JOIN takvim t USING(gun)
    ),
    artik AS (
        SELECT *,
            arac - avg(arac) OVER (
                PARTITION BY kopru, saat, gun_turu
            ) AS arac_artik,
            hiz - avg(hiz) OVER (
                PARTITION BY kopru, saat, gun_turu
            ) AS hiz_artik
        FROM veri
    )
    SELECT kopru, count(*) AS n,
           round(corr(arac, hiz), 4) AS ham_r,
           round(corr(arac_artik, hiz_artik), 4)
               AS kosullu_r
    FROM artik
    GROUP BY kopru
    ORDER BY kopru
""")

analiz("12_kopru_korelasyon_gun_turu.csv", """
    SELECT k.kopru, t.gun_turu, count(*) AS n,
           round(corr(k.arac, k.hiz), 4) AS pearson_r
    FROM koprulerin_saatlik_trafigi k
    JOIN takvim t USING(gun)
    GROUP BY k.kopru, t.gun_turu
    ORDER BY k.kopru, t.gun_turu
""", 15)

# 2. Hat bazında yoğun saat bağımlılığı

analiz("13_hat_yogun_saat_bagimliligi.csv", """
    SELECT h.hat, d.ad, d.alt_tur,
           count(DISTINCT h.gun) AS gozlenen_gun,
           sum(h.yolculuk) AS toplam_yolculuk,
           coalesce(sum(h.yolculuk) FILTER (
               WHERE h.saat BETWEEN 7 AND 9
                  OR h.saat BETWEEN 16 AND 18
           ), 0) AS yogun_saat_yolculuk,
           round(
               100.0 * coalesce(sum(h.yolculuk) FILTER (
                   WHERE h.saat BETWEEN 7 AND 9
                      OR h.saat BETWEEN 16 AND 18
               ), 0) /
               nullif(sum(h.yolculuk), 0), 2
           ) AS yogun_saat_payi
    FROM hatlarin_saatlik_yolculugu h
    JOIN hatlar d USING(hat)
    GROUP BY h.hat, d.ad, d.alt_tur
    ORDER BY toplam_yolculuk DESC
""")

# 3. İstasyonların günlük değişkenliği

analiz("14_istasyon_degisk enligi.csv".replace(" ", ""), """
    WITH gunluk AS (
        SELECT hat, istasyon, gun,
               sum(yolculuk) AS y
        FROM istasyonlarin_saatlik_yolculugu
        GROUP BY hat, istasyon, gun
    )
    SELECT hat, istasyon,
           count(*) AS gozlenen_gun,
           round(avg(y), 2) AS ortalama_yolculuk,
           round(stddev_samp(y), 2) AS standart_sapma,
           round(
               100 * stddev_samp(y) /
               nullif(avg(y), 0), 2
           ) AS cv_yuzde
    FROM gunluk
    GROUP BY hat, istasyon
    ORDER BY cv_yuzde DESC NULLS LAST
""")

# 4. Özel günler ve olağan günler

analiz("15_ozel_gun_analizi.csv", """
    WITH gunluk AS (
        SELECT gun, sum(yolculuk) AS y
        FROM hatlarin_gunluk_yolculugu
        GROUP BY gun
    )
    SELECT coalesce(t.ozel_gun, 'Olağan') AS donem,
           t.gun_turu,
           count(*) AS gun_sayisi,
           round(avg(g.y), 2) AS gunluk_ortalama,
           min(g.y) AS minimum,
           max(g.y) AS maksimum
    FROM gunluk g
    JOIN takvim t USING(gun)
    GROUP BY donem, t.gun_turu
    ORDER BY donem, t.gun_turu
""", 30)

# 5. Köprülerin trafik profilleri

analiz("16_kopru_trafik_profilleri.csv", """
    SELECT kopru,
           count(*) AS saatlik_gozlem,
           count(DISTINCT gun) AS gozlenen_gun,
           round(100.0 * count(*) / (366 * 24), 2)
               AS yillik_saat_kapsam_yuzde,
           round(avg(arac), 2) AS ortalama_arac,
           round(avg(hiz), 2) AS ortalama_hiz,
           round(median(hiz), 2) AS medyan_hiz,
           round(stddev_samp(hiz), 2) AS hiz_std,
           min(hiz) AS minimum_hiz,
           max(hiz) AS maksimum_hiz
    FROM koprulerin_saatlik_trafigi
    GROUP BY kopru
    ORDER BY ortalama_hiz DESC
""")

con.close()

print("\nILERI ANALIZ TAMAMLANDI")
print("6 CSV sonuc dosyasi olusturuldu.")
