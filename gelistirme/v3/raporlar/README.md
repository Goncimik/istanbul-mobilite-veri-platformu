# İstanbul Mobilite Veri Platformu — V3

## Makine Öğrenmesi, SHAP ve Anomali Tespiti

**Araştırmacı:** Hafize Gonca Cömert

### 1. Araştırmanın amacı

İstanbul'un beş köprüsünde bir saat sonraki ortalama
trafik hızının tahmin edilmesi, model performanslarının
karşılaştırılması ve olağan dışı tahmin hatalarının incelenmesi.

### 2. Veri ve araştırma tasarımı

- Kaynak: İBB Açık Veri Portalı
- Veri dönemi: 2024
- Kaynak gözlem: 40.083
- Modelleme gözlemi: 39.893
- Köprü sayısı: 5
- İşlenmiş özellik sayısı: 37
- Tahmin ufku: 1 saat
- Rastgelelik tohumu: 42
- Zamansal doğrulama: 5 genişleyen pencere
- Model optimizasyonu: 150 eğitim
- Nihai eğitim: 33.683 gözlem
- Bağımsız nihai test: 6.210 gözlem
- Test dönemi: Kasım–Aralık 2024

### 3. Nihai model performansları

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| LightGBM | 1,799 | 2,555 | 0,9884 |
| XGBoost | 1,805 | 2,559 | 0,9884 |
| Random Forest | 1,835 | 2,608 | 0,9880 |
| Ridge | 2,052 | 2,875 | 0,9854 |
| Tarihsel koşullu medyan | 2,324 | 3,373 | 0,9799 |
| Haftalık mevsimsel referans | 2,689 | 3,968 | 0,9721 |
| Persistence | 2,855 | 3,936 | 0,9726 |
| Günlük mevsimsel referans | 3,221 | 4,747 | 0,9601 |

MAE ve RMSE birimi km/sa'dir.

Doğrulama sonuçlarıyla seçilen LightGBM modeli,
nihai testte de en düşük MAE değerine ulaşmıştır.
En başarılı klasik referansa göre MAE iyileşmesi %22,58'dir.
Modeller arasındaki farkın istatistiksel anlamlılığı test edilmemiştir.

### 4. LightGBM köprü performansları

| Köprü | MAE | R² |
|---|---:|---:|
| Galata | 1,059 | 0,9164 |
| Haliç | 1,617 | 0,9507 |
| Yavuz Sultan Selim | 1,832 | 0,7461 |
| Fatih Sultan Mehmet | 2,173 | 0,8849 |
| 15 Temmuz Şehitler | 2,314 | 0,8801 |

### 5. Açıklanabilir yapay zekâ

SHAP analizi 6.210 test gözlemi üzerinde uygulanmıştır.

| Özellik | Göreli SHAP önemi |
|---|---:|
| Yavuz Sultan Selim Köprüsü göstergesi | %46,19 |
| Mevcut hız | %26,67 |
| 167 saat gecikmeli hız | %8,43 |
| 23 saat gecikmeli hız | %7,82 |

SHAP katkıları nedensel etkiler olarak yorumlanamaz.

### 6. Anomali tespiti

Köprüye özgü eşikler doğrulama hatalarının
95. ve 99. yüzdeliklerinden hesaplanmıştır.

| Seviye | Gözlem | Oran |
|---|---:|---:|
| Normal | 5.802 | %93,43 |
| Uyarı | 312 | %5,02 |
| Kritik | 96 | %1,55 |
| Toplam anomali | 408 | %6,57 |

Anomaliler doğrulanmış kaza veya arıza kayıtları değildir.

### 7. Araştırma çıktıları

- [Python analiz kodları](../notebooks/)
- [Analiz sonuçları — 26 CSV](../sonuclar/)
- [Akademik grafikler — 14 PNG](../gorseller/)
- [Eğitilmiş modeller](../modeller/)
- [Modelleme verileri](../veri/)
- [Python bağımlılıkları](../requirements.txt)
- [Etkileşimli web paneli](../../../panel/site/tahmin/index.html)

Akademik grafiklerde Viridis, web arayüzünde ise
V1 platformunun orijinal renk paleti kullanılmıştır.

### 8. Sınırlılıklar

- Eksik hedef değerleri doldurulmamıştır.
- Zaman sıralı eğitim ve test ayrımı korunmuştur.
- Nihai test verisi hiperparametre seçiminde kullanılmamıştır.
- Genel R² köprüler arasındaki seviye farklarından etkilenebilir.
- Anomali eşikleri bağımsız bir kalibrasyon döneminden gelmemektedir.
- Sonuçlar gerçek zamanlı tahmin değildir.
- Farklı yıllara genellenebilirlik kanıtlanmamıştır.
- V1 ve V2 analizleri korunmuştur.
