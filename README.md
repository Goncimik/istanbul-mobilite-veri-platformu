# İstanbul Mobilite Veri Platformu

[![Yayın](https://github.com/Goncimik/istanbul-mobilite-veri-platformu/actions/workflows/yayin.yml/badge.svg)](https://github.com/Goncimik/istanbul-mobilite-veri-platformu/actions/workflows/yayin.yml)

Geliştirdiğim platform, İstanbul'un 644 milyondan fazla yolculuk kaydını ve trafik verilerini güvenilir, karşılaştırılabilir ve erişilebilir bilgilere dönüştürerek şehir içi hareketliliğin zamansal ve mekânsal farklılıklarını ortaya koymaktadır.

**Canlı panel:** https://goncimik.github.io/istanbul-mobilite-veri-platformu/

Hazırlayan: [Hafize Gonca Cömert](https://www.linkedin.com/in/hafizegoncacomert/), Doktora Araştırmacısı | Sayısal Yöntemler, Veri Bilimi ve Yapay Zekâ

## Neler Var

- Ocak-Mart 2024'ün 644.870.949 yolculuğu ve 2024'ün 19.080.773 trafik ölçümü: hat hat, istasyon istasyon, köprü köprü, saat saat.
- Herkesin kullanabileceği bir panel: hattınızı ya da köprünüzü seçip sakin saatini bulabilir, veri setlerini indirebilirsiniz.
- Gece zinciri: o gecenin verisini alıyor, sınıyor, raporları kuruyor ve paneli yeniden yazıyor. Yedi gecenin kaydıyla çalıştırıldı.
- Panelin tablolarında 17 test. Dosyalardaki yolculuk sayısı ile paneldeki sayı tutmazsa panel yayına çıkmıyor.
- Zincir durunca telefona gelen uyarı ve ne yapılacağını yazan bir [runbook](RUNBOOK.md).

## Mimari

```mermaid
flowchart LR
    A["Aylık dosyalar<br>toplu ulaşım, trafik"] --> B[("Bronze<br>geldiği gibi")]
    G1["Gece gelen veri<br>API ve üç dosya"] --> B
    B --> K{"Kalite<br>sayılar tutuyor mu?"}
    K --> S[("Silver<br>temiz, tekil")]
    S --> G[("Gold<br>sorulara hazır")]
    G --> D{"Denetim<br>testler, GitHub Actions"}
    D --> W["Canlı panel<br>GitHub Pages"]
    K -. "sayı tutmazsa" .-> U["Telegram uyarısı<br>ve runbook"]
```

Tabloların tek tek yolu panelin [Nasıl Yapıldı](https://goncimik.github.io/istanbul-mobilite-veri-platformu/nasil.html#mimari) sayfasında.

| Katman | Araç |
|---|---|
| Depolama | Apache Iceberg tabloları, Apache Polaris kataloğu |
| İşleme | DuckDB, dbt, Apache Spark |
| Olay akışı | Apache Kafka, Spark Structured Streaming |
| Orkestrasyon | Apache Airflow 3 |
| Denetim ve yayın | dbt testleri, GitHub Actions, GitHub Pages |

## Beni En Çok Uğraştıran

Veri akışında API'nin bir sayfayı üç denemede de sağlayamaması nedeniyle süreç kesintiye uğradı. Telegram uyarı sistemini devreye alarak sorunu tespit ettim ve başarılı görevleri tekrarlamadan yalnızca başarısız görevleri yeniden çalıştırarak veri bütünlüğünü korudum.

## Verdiğim Bir Karar

Marmaray'ın Avrupa ve Anadolu yakalarındaki istasyonlarını karşılaştırırken istasyon sayılarının farklı olması nedeniyle toplam geçiş sayısı yerine istasyon başına günlük ortalamayı esas aldım. Bu metodolojik tercihle daha karşılaştırılabilir bir ölçüm elde ettim ve Avrupa yakasında istasyon başına geçiş yoğunluğunun yüzde 33,6 daha yüksek olduğunu ortaya koydum.

## Projenin Gelişimi

Veri mühendisliği altyapısı üzerine ileri veri analitiği,
makine öğrenmesi ve açıklanabilir yapay zekâ yöntemlerini
ekleyerek platformu üç aşamada geliştirdim.

### V2 — İleri Veri Analitiği

İstanbul'un toplu ulaşım ve trafik verilerini karşılaştırmalı
analizlerle inceledim. Köprülerin araç sayısı ve hız ilişkisini,
hatların yoğun saatlere bağımlılığını, istasyonların yolculuk
değişkenliğini ve özel günlerin ulaşım örüntülerini değerlendirdim.

- 7 veri seti ve 1.910.916 kaynak veri satırı.
- 26 başarılı veri kalitesi kontrolü.
- 16 CSV sonuç tablosu ve 20 akademik grafik.
- Etkileşimli analitik arayüzü.

[V2 — İleri Veri Analitiği](gelistirme/v2/README.md)

### V3 — Makine Öğrenmesi ve Açıklanabilir Yapay Zekâ

İstanbul'un beş köprüsünde bir saat sonraki trafik hızını
tahmin etmek için makine öğrenmesi modellerini geliştirdim.
Zamansal doğrulama, model karşılaştırması, SHAP ve
anomali tespiti yöntemlerini uyguladım.

- 39.893 modelleme gözlemi ve 37 işlenmiş özellik.
- 8 tahmin yöntemi ve 150 optimizasyon eğitimi.
- 6.210 bağımsız nihai test gözlemi.
- LightGBM: 1,799 km/sa MAE ve 0,9884 R².
- 26 CSV sonuç tablosu ve 14 akademik grafik.
- Etkileşimli tahmin arayüzü.

[V3 — Makine Öğrenmesi, SHAP ve Anomali Tespiti](gelistirme/v3/README.md)

### Sürümler

| Sürüm | Kapsam | Arşiv etiketi |
|---|---|---|
| V1 | Veri mühendisliği ve veri platformu | `v1.0-bitirme` |
| V2 | İleri veri analitiği | `v2.0-analitik` |
| V3 | Makine öğrenmesi, SHAP ve anomali tespiti | `v3.0-tahmin` |

Üç sürümün özgün araştırma çıktıları korunmuştur.
Analitik ve tahmin bölümleri, V1'in veri altyapısı ve
tasarım diliyle bütünleştirilmiştir.

## Nereden Başlanır

| Dosya | İçerik |
|---|---|
| [panel/dbt/models](panel/dbt/models) | Panelin tabloları |
| [panel/dbt/tests](panel/dbt/tests) | Testler: yolculuk kayboldu mu, bir gün iki kez mi yüklendi? |
| [dags/platform.py](dags/platform.py) | Gece zincirinin bütünü |
| [panel/site](panel/site) | Panelin sayfaları |
| [.github/workflows/yayin.yml](.github/workflows/yayin.yml) | Denetim ve yayın hattı |
| [lab/KURULUM.md](lab/KURULUM.md) | Ortamın kurulması |

## Veri Ve Lisans

Kaynak: İstanbul Büyükşehir Belediyesi Açık Veri Portalı (data.ibb.gov.tr), İBB Açık Veri Lisansı. Veri eğitim için yeniden düzenlendi.

Bu platform Tech Istanbul Data Engineering Bootcamp'in bitirme projesi olarak kuruldu.
