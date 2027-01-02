from pathlib import Path
import csv
import duckdb

KAYNAK = Path("panel/site/veri")
CIKTI = Path("gelistirme/v2/sonuclar")
GORSEL = Path("gelistirme/v2/gorseller")
con = duckdb.connect(":memory:")

def sorgu(sql):
    return con.execute(sql).fetchall()

def ac(ad):
    con.execute(f"""
        CREATE OR REPLACE VIEW veri AS
        SELECT * FROM read_parquet(
            '{KAYNAK / (ad + ".parquet")}'
        )
    """)

def kaydet(ad, baslik, satirlar):
    with open(CIKTI / ad, "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(baslik)
        w.writerows(satirlar)

# 1. Tanımlayıcı istatistikler

SETLER = {
    "hatlar": ["yolculuk"],
    "hatlarin_gunluk_yolculugu": ["yolculuk"],
    "hatlarin_saatlik_yolculugu": ["yolculuk"],
    "istasyonlarin_saatlik_yolculugu": ["yolculuk"],
    "koprulerin_saatlik_trafigi": ["arac", "hiz"],
    "trafik_haritasi_noktalari": ["arac", "hiz"]
}

istatistikler = []

for set_adi, kolonlar in SETLER.items():
    ac(set_adi)

    for k in kolonlar:
        s = sorgu(f"""
            SELECT count({k}),
                   avg({k}),
                   stddev_samp({k}),
                   min({k}),
                   quantile_cont({k}, 0.25),
                   median({k}),
                   quantile_cont({k}, 0.75),
                   max({k})
            FROM veri
        """)[0]

        s = [
            round(x, 4) if isinstance(x, float) else x
            for x in s
        ]

        istatistikler.append([set_adi, k, *s])

        print(f"\n{set_adi} | {k}")
        print(f"  N: {s[0]:,}")
        print(f"  Ortalama: {s[1]}")
        print(f"  Medyan: {s[5]}")
        print(f"  Std. sapma: {s[2]}")
        print(f"  Min-Max: {s[3]} - {s[7]}")

kaydet(
    "06_tanimlayici_istatistikler.csv",
    ["veri_seti", "degisken", "n", "ortalama",
     "standart_sapma", "minimum", "q1",
     "medyan", "q3", "maksimum"],
    istatistikler
)

# 2. Köprü bazında Pearson korelasyonu

ac("koprulerin_saatlik_trafigi")

korelasyon = sorgu("""
    SELECT kopru, count(*),
           round(corr(arac, hiz), 4)
    FROM veri
    GROUP BY kopru
    ORDER BY kopru
""")

kaydet(
    "07_kopru_korelasyon.csv",
    ["kopru", "n", "pearson_r"],
    korelasyon
)

print("\nKOPRU KORELASYONLARI")
for r in korelasyon:
    print(r)

# 3. Grafiklerin kaynak verilerini hazırlama

kopru_saat = sorgu("""
    SELECT kopru, saat,
           round(avg(hiz), 4)
    FROM veri
    GROUP BY kopru, saat
    ORDER BY kopru, saat
""")

kaydet(
    "08_kopru_saatlik_ortalama.csv",
    ["kopru", "saat", "ortalama_hiz"],
    kopru_saat
)

ac("hatlarin_gunluk_yolculugu")

gunluk = sorgu("""
    SELECT gun, sum(yolculuk)
    FROM veri
    GROUP BY gun
    ORDER BY gun
""")

kaydet(
    "09_sehir_gunluk_yolculuk.csv",
    ["gun", "yolculuk"],
    gunluk
)

ac("hatlarin_saatlik_yolculugu")

saatlik = sorgu("""
    SELECT saat,
           sum(yolculuk) /
           (SELECT count(DISTINCT gun) FROM veri)
    FROM veri
    GROUP BY saat
    ORDER BY saat
""")

kaydet(
    "10_sehir_saatlik_yolculuk.csv",
    ["saat", "ortalama_yolculuk"],
    saatlik
)

con.close()

# 4. Viridis paleti ile grafikler

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.ticker import FuncFormatter
except ImportError:
    print("\nCSV analizleri tamamlandı.")
    print("Matplotlib bulunamadı. Grafikler henüz üretilmedi.")
    raise SystemExit(0)

plt.style.use("default")
plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold"
})

cmap = plt.get_cmap("viridis")
milyon = FuncFormatter(lambda x, _: f"{x/1e6:.1f} M")

# Grafik 1: Günlük toplam yolculuk

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(
    [r[0] for r in gunluk],
    [r[1] for r in gunluk],
    color=cmap(0.55), linewidth=2
)
ax.set_title("İstanbul'da Günlük Toplu Ulaşım Yolculukları")
ax.set_ylabel("Yolculuk sayısı")
ax.yaxis.set_major_formatter(milyon)
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
ax.grid(alpha=0.2)
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(GORSEL / "01_gunluk_yolculuk.png", dpi=300)
plt.close(fig)

# Grafik 2: Saatlik ortalama yolculuk

fig, ax = plt.subplots(figsize=(12, 5))
degerler = [r[1] for r in saatlik]
renkler = [cmap(v / max(degerler)) for v in degerler]

ax.bar(
    [r[0] for r in saatlik],
    degerler,
    color=renkler
)
ax.set_title("Saatlere Göre Günlük Ortalama Yolculuk")
ax.set_xlabel("Saat")
ax.set_ylabel("Ortalama yolculuk")
ax.set_xticks(range(24))
ax.yaxis.set_major_formatter(milyon)
fig.tight_layout()
fig.savefig(GORSEL / "02_saatlik_yolculuk.png", dpi=300)
plt.close(fig)

# Grafik 3: Köprülerin hız ısı haritası

kopruler = sorted({r[0] for r in kopru_saat})
deger = {(r[0], r[1]): r[2] for r in kopru_saat}

matris = [
    [deger.get((k, s), float("nan")) for s in range(24)]
    for k in kopruler
]

fig, ax = plt.subplots(figsize=(13, 5))
im = ax.imshow(matris, cmap="viridis", aspect="auto")
ax.set_yticks(range(len(kopruler)), kopruler)
ax.set_xticks(range(24))
ax.set_xlabel("Saat")
ax.set_title("Köprülerin Saatlik Ortalama Trafik Hızı")
fig.colorbar(im, ax=ax, label="Hız (km/sa)")
fig.tight_layout()
fig.savefig(GORSEL / "03_kopru_hiz_haritasi.png", dpi=300)
plt.close(fig)

print("\nANALIZ TAMAMLANDI")
print("5 CSV ve 3 PNG dosyası oluşturuldu.")
