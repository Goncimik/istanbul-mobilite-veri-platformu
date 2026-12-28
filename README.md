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
