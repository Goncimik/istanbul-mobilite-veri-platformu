# İstanbul Mobilite Veri Platformu — Kurulum

## Çalışma Ortamı

Platform GitHub Codespaces ve Dev Container ortamında
çalışacak şekilde hazırlanmıştır.

Ortam yapılandırması:

- 2 CPU
- 8 GB bellek
- 32 GB depolama

[Dev Container yapılandırması](../.devcontainer/devcontainer.json)

## Lab Servisleri

Aşağıdaki komutlar depo kök dizininden çalıştırılır.

| Komut | İşlem |
|---|---|
| `make ilk-kurulum` | İlk ortam kurulumunu gerçekleştirir |
| `make baslat` | PostgreSQL ve Polaris servislerini başlatır |
| `make durum` | Servislerin durumunu gösterir |
| `make kontrol` | Çalışma ortamını denetler |
| `make veri` | Lab veri setlerini indirir ve doğrular |
| `make sql` | DuckDB çalışma ortamını açar |
| `make spark` | PySpark çalışma ortamını açar |
| `make kafka-baslat` | Kafka servisini başlatır |
| `make kafka-durdur` | Kafka servisini durdurur |
| `make durdur` | Lab servislerini durdurur |

Codespace oluşturulurken ilk kurulum, başlatılırken ise
servislerin açılması Dev Container yapılandırması
tarafından otomatik olarak gerçekleştirilir.

## Web Paneli

Mevcut web panelini önizlemek için:

    bash panel/onizle.sh

Terminalde gösterilen önizleme bağlantısı açılır.
Dosya değişikliklerinden sonra sayfa yenilenir.

## Yayın Öncesi Denetim

    bash panel/denetle.sh

GitHub Actions denetiminden geçen ana branch sürümü
GitHub Pages üzerinden yayımlanır.

## Geliştirme Sürümleri

- [V2 — İleri Veri Analitiği](../gelistirme/v2/README.md)
- [V3 — Makine Öğrenmesi ve Tahmin](../gelistirme/v3/README.md)

Python analiz ortamlarının bağımlılıkları ilgili
sürümlerin requirements.txt dosyalarında belirtilmiştir.

## Güvenlik

Yerel ortam değişkenleri ve kişisel erişim bilgileri
GitHub deposuna eklenmemelidir.

## İlgili Belgeler

- [Makefile](../Makefile)
- [Lab servisleri](servis.sh)
- [Oturum 10 çalışma dosyası](../oturumlar/10/OKU-BENI.md)
- [Runbook](../RUNBOOK.md)
- [Ana README](../README.md)
