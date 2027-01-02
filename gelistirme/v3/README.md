# İstanbul Mobilite Veri Platformu — V3

## Makine Öğrenmesi, Açıklanabilir Yapay Zekâ ve Anomali Tespiti

V1'de geliştirdiğim veri mühendisliği altyapısını ve V2'de
gerçekleştirdiğim ileri veri analitiğini makine öğrenmesi
yöntemleriyle genişleterek İstanbul'un beş köprüsündeki
bir saat sonraki ortalama trafik hızını modelledim.

**Hazırlayan:** [Hafize Gonca Cömert](https://www.linkedin.com/in/hafizegoncacomert/), Doktora Araştırmacısı | Sayısal Yöntemler, Veri Bilimi ve Yapay Zekâ

**Arşiv sürümü:** `v3.0-tahmin`

## Neler Var

- 5 köprü ve 40.083 kaynak trafik gözlemi.
- 39.893 modelleme gözlemi.
- 37 işlenmiş model özelliği.
- 4 makine öğrenmesi modeli ve 4 referans yöntem.
- 5 genişleyen pencere ile zamansal doğrulama.
- 150 hiperparametre optimizasyon eğitimi.
- 6.210 bağımsız nihai test gözlemi.
- SHAP ile açıklanabilir yapay zekâ.
- Köprüye özgü anomali eşikleri.
- 26 CSV sonuç tablosu ve 14 akademik grafik.
- Etkileşimli tahmin web arayüzü.

## Makine Öğrenmesi Akışı

```mermaid
flowchart TD
    A["V1<br>Veri mühendisliği"] --> B["V2<br>İleri veri analitiği"]
    B --> C["Özellik mühendisliği"]
    C --> D["Zamansal veri ayrımı"]
    D --> E["Referans yöntemler"]
    D --> F["Makine öğrenmesi"]
    F --> G["Hiperparametre optimizasyonu"]
    E --> H["Model karşılaştırması"]
    G --> H
    H --> I["LightGBM seçimi"]
    I --> J["Bağımsız nihai test"]
    J --> K["SHAP analizi"]
    J --> L["Anomali analizi"]
    J --> M["Etkileşimli tahmin paneli"]
    K --> M
    L --> M
```

| Aşama | Araç |
|---|---|
| Veri sorgulama | DuckDB |
| Veri işleme | Python, Pandas, NumPy |
| Makine öğrenmesi | Scikit-learn, XGBoost, LightGBM |
| Açıklanabilir yapay zekâ | SHAP |
| Akademik görselleştirme | Matplotlib, Viridis |
| Etkileşimli grafikler | Chart.js |
| Web arayüzü | HTML, CSS, JavaScript |
| Sürüm kontrolü | Git, GitHub |

## Beni En Çok Uğraştıran

Trafik verilerinin zamana bağlı yapısı nedeniyle rastgele
eğitim ve test ayrımı, gelecekteki bilgilerin geçmiş
gözlemlere sızmasına neden olabilirdi.

Bu nedenle özelliklerin zamansal sıralamasını korudum,
gecikmeli değişkenleri gerçek zaman aralıklarına göre
oluşturdum ve ön işleme parametrelerini yalnızca eğitim
verisinden öğrendim.

Model seçimini beş genişleyen zamansal doğrulama penceresi
üzerinden gerçekleştirdim.

## Verdiğim Bir Karar

Makine öğrenmesi modellerini yalnızca kendi aralarında
karşılaştırmak yerine dört referans tahmin yöntemini de
değerlendirmeye dahil ettim.

Nihai test dönemini hiperparametre optimizasyonundan
ayrı tuttum. Doğrulama sonuçlarına göre LightGBM modelini
seçtim ve seçilen modelin performansını Kasım–Aralık 2024
dönemine ait 6.210 bağımsız test gözlemiyle değerlendirdim.

Böylece model başarısını hem klasik referans yöntemlere
hem de diğer makine öğrenmesi modellerine karşı
karşılaştırmalı olarak inceleyebildim.

## Araştırma Tasarımı

| Gösterge | Değer |
|---|---|
| Veri dönemi | 2024 |
| Tahmin ufku | 1 saat |
| Hedef değişken | Ortalama trafik hızı (km/sa) |
| Modelleme gözlemi | 39.893 |
| Nihai eğitim gözlemi | 33.683 |
| Nihai test gözlemi | 6.210 |
| Nihai test dönemi | Kasım–Aralık 2024 |
| Zamansal doğrulama katı | 5 |
| İşlenmiş özellik | 37 |
| Rastgelelik tohumu | SEED 42 |

## Model Performansı

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| LightGBM | 1,799 | 2,555 | 0,9884 |
| XGBoost | 1,805 | 2,559 | 0,9884 |
| Random Forest | 1,835 | 2,608 | 0,9880 |
| Ridge Regression | 2,052 | 2,875 | 0,9854 |
| Tarihsel koşullu medyan | 2,324 | 3,373 | 0,9799 |
| Haftalık Naive | 2,689 | 3,968 | 0,9721 |
| Persistence | 2,855 | 3,936 | 0,9726 |
| Günlük Naive | 3,221 | 4,747 | 0,9601 |

MAE ve RMSE birimi km/sa'dir.

LightGBM, nihai testte en başarılı referans yönteme göre
MAE değerinde %22,58 iyileşme sağlamıştır.

Modeller arasındaki performans farklarının istatistiksel
anlamlılığı test edilmemiştir.

![Nihai model karşılaştırması](gorseller/01_nihai_model_karsilastirmasi.png)

## Açıklanabilir Yapay Zekâ — SHAP

LightGBM modelinin 6.210 test gözlemi üzerindeki
tahminlerini SHAP yöntemiyle inceledim.

| Özellik | Göreli SHAP önemi |
|---|---:|
| Yavuz Sultan Selim Köprüsü göstergesi | %46,19 |
| Mevcut trafik hızı | %26,67 |
| 167 saat gecikmeli hız | %8,43 |
| 23 saat gecikmeli hız | %7,82 |

Genel değişken öneminin yanı sıra köprü bazında
ve tekil tahmin düzeyinde açıklamalar oluşturdum.

SHAP katkıları nedensel etki olarak yorumlanamaz.

![SHAP değişken önemi](gorseller/06_shap_global_importance.png)

## Anomali Tespiti

Köprüye özgü anomali eşiklerini zamansal doğrulama
tahminlerinin mutlak hatalarının 95. ve 99. yüzdeliklerinden
hesapladım.

| Seviye | Gözlem | Oran |
|---|---:|---:|
| Normal | 5.802 | %93,43 |
| Uyarı | 312 | %5,02 |
| Kritik | 96 | %1,55 |
| Toplam anomali | 408 | %6,57 |

Bu sapmalar doğrulanmış trafik kazaları veya arızalar
değil, model tahmin hatalarına dayalı olağan dışı
gözlemlerdir.

## Nereden Başlanır

| Dosya | İçerik |
|---|---|
| [01_feature_engineering.py](notebooks/01_feature_engineering.py) | Özellik mühendisliği |
| [02_zamansal_ayrim.py](notebooks/02_zamansal_ayrim.py) | Zamansal veri ayrımı |
| [03_baseline.py](notebooks/03_baseline.py) | Referans tahmin yöntemleri |
| [04_ek_ozellikler.py](notebooks/04_ek_ozellikler.py) | Ek özellik mühendisliği |
| [05_model_optimizasyonu.py](notebooks/05_model_optimizasyonu.py) | Hiperparametre optimizasyonu |
| [06_nihai_test.py](notebooks/06_nihai_test.py) | Bağımsız nihai test |
| [07_shap_analizi.py](notebooks/07_shap_analizi.py) | Açıklanabilir yapay zekâ |
| [08_anomali_tespiti.py](notebooks/08_anomali_tespiti.py) | Anomali eşikleri ve sapmalar |
| [09_panel_hazirla.py](notebooks/09_panel_hazirla.py) | Web verilerinin hazırlanması |
| [v3_model_utils.py](notebooks/v3_model_utils.py) | Ortak modelleme fonksiyonları |
| [sonuclar](sonuclar/) | 26 CSV sonuç tablosu |
| [gorseller](gorseller/) | 14 akademik grafik |
| [modeller](modeller/) | Eğitilmiş modeller |
| [veri](veri/) | Modelleme verileri |
| [raporlar](raporlar/) | Akademik araştırma raporu |
| [requirements.txt](requirements.txt) | Kütüphane sürümleri |

## Tekrar Üretilebilirlik

Kaynak trafik ve takvim Parquet dosyaları
`panel/site/veri/` dizinindedir.

Analizler depo kök dizininden, numaralandırılmış Python
dosyalarının sırasına göre çalıştırılacak şekilde
hazırlanmıştır.

Kütüphane sürümleri requirements.txt dosyasında,
rastgelelik tohumu ve zamansal veri ayrımı ise
analiz kodlarında kayıtlıdır.

Özgün araştırma sürümü `v3.0-tahmin` etiketiyle
korunmaktadır. Tam tekrar üretim için ayrı bir çalışma
kopyası kullanılması önerilir.

## Veri ve Lisans

Kaynak: [İstanbul Büyükşehir Belediyesi Açık Veri Portalı](https://data.ibb.gov.tr/),
İBB Açık Veri Lisansı.

Trafik verileri 2024 yılına aittir.

## Sınırlılıklar

- Eksik hedef değerleri doldurulmamıştır.
- Nihai test verisi hiperparametre seçiminde kullanılmamıştır.
- Genel R² değeri köprüler arasındaki hız farklılıklarından etkilenebilir.
- Anomali eşikleri bağımsız bir kalibrasyon döneminden gelmemektedir.
- SHAP açıklamaları nedensellik kanıtı değildir.
- Tahminler gerçek zamanlı değildir.
- Farklı yıllara genellenebilirlik kanıtlanmamıştır.

---

[İstanbul Mobilite Veri Platformu](https://goncimik.github.io/istanbul-mobilite-veri-platformu/)

V3, Tech Istanbul Data Engineering Bootcamp kapsamında
geliştirilen V1 platformunun makine öğrenmesi ve
açıklanabilir yapay zekâ uzantısıdır.
