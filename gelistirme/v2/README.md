# İstanbul Mobilite Veri Platformu — V2

## İleri Veri Analitiği

V1'de geliştirdiğim veri mühendisliği altyapısını ileri veri
analitiği yöntemleriyle genişleterek İstanbul'un toplu ulaşım
ve trafik örüntülerini karşılaştırmalı olarak inceledim.

**Hazırlayan:** [Hafize Gonca Cömert](https://www.linkedin.com/in/hafizegoncacomert/), Doktora Araştırmacısı | Sayısal Yöntemler, Veri Bilimi ve Yapay Zekâ

**Arşiv sürümü:** `v2.0-analitik`

## Neler Var

- 7 Parquet veri seti ve 1.910.916 kaynak veri satırı.
- 26 başarılı veri kalitesi kontrolü.
- Köprülerin araç sayısı ve hız ilişkisi.
- Ham ve düzeltilmiş Pearson korelasyonları.
- Hatların yoğun saatlere bağımlılığı.
- İstasyonların günlük yolculuk değişkenliği.
- Olağan günler, Ramazan ve yarıyıl tatili karşılaştırmaları.
- Köprülerin karşılaştırmalı trafik profilleri.
- 16 CSV sonuç tablosu ve 20 akademik grafik.
- Etkileşimli analitik web arayüzü.

## Analiz Akışı

```mermaid
flowchart LR
    A["V1<br>Veri altyapısı"] --> B["Veri envanteri"]
    B --> C["Veri kalitesi<br>ve kapsam"]
    C --> D["Tanımlayıcı<br>istatistikler"]
    D --> E["İleri analitik"]
    E --> F["Akademik grafikler<br>ve raporlar"]
    E --> G["Etkileşimli<br>analitik panel"]
```

| Aşama | Araç |
|---|---|
| Veri sorgulama | DuckDB |
| Veri analizi | Python, NumPy |
| Akademik görselleştirme | Matplotlib, Viridis |
| Etkileşimli grafikler | Chart.js |
| Web arayüzü | HTML, CSS, JavaScript |
| Sürüm kontrolü | Git, GitHub |

## Beni En Çok Uğraştıran

Veri kapsamının bütün hatlarda, istasyonlarda ve köprülerde
aynı olmaması, karşılaştırılabilir sonuçlar elde etmek
açısından önemli bir metodolojik sorun oluşturuyordu.

Köprü trafik verilerinde 366 günün 343'ünde en az bir köprü
kaydı bulunduğunu belirledim. Eksik günleri doldurmak yerine
veri kapsamını ayrıca raporladım.

## Verdiğim Bir Karar

Köprülerdeki araç sayısı ve trafik hızı arasındaki ilişkiyi
yalnızca ham korelasyonlarla değerlendirmek yerine saat
ve gün türüne göre grup ortalamalarını çıkararak
düzeltilmiş korelasyonları da hesapladım.

Bu yaklaşım sonucunda Yavuz Sultan Selim Köprüsü'nde
0,1228 olan ham Pearson korelasyonunun -0,1447 olarak
değiştiğini belirledim.

Bu bulgu zamansal örüntülerin korelasyon yorumundaki
önemini göstermektedir; nedensel etki olarak yorumlanamaz.

## Temel Bulgular

| Köprü | Ham Pearson r | Düzeltilmiş Pearson r |
|---|---:|---:|
| 15 Temmuz Şehitler | -0,4787 | -0,0837 |
| Fatih Sultan Mehmet | -0,5794 | -0,1666 |
| Galata | -0,7277 | -0,2629 |
| Haliç | -0,7476 | -0,3824 |
| Yavuz Sultan Selim | 0,1228 | -0,1447 |

Analizlerin ayrıntılı sonuçlarına
[akademik araştırma raporundan](raporlar/V2_Analitik_Bulgular.md)
ulaşılabilir.

## Akademik Görselleştirme

![Köprü korelasyonlarının karşılaştırılması](gorseller/04_kopru_korelasyon_karsilastirmasi.png)

![Hatların yoğun saatlere bağımlılığı](gorseller/05_hat_yogun_saat_payi.png)


## Nereden Başlanır

| Dosya | İçerik |
|---|---|
| [01_veri_envanteri.py](notebooks/01_veri_envanteri.py) | Veri setleri ve dosya bütünlüğü |
| [02_veri_kalitesi.py](notebooks/02_veri_kalitesi.py) | Kalite kontrolleri ve zaman kapsamı |
| [03_tanimlayici_analiz.py](notebooks/03_tanimlayici_analiz.py) | Tanımlayıcı analizler |
| [04_ileri_analiz.py](notebooks/04_ileri_analiz.py) | İleri analitik yöntemler |
| [05_gorseller_rapor.py](notebooks/05_gorseller_rapor.py) | Akademik grafikler ve raporlama |
| [06_panel_hazirla.py](notebooks/06_panel_hazirla.py) | Özgün V2 web paneli |
| [07_panel_duzelt.py](notebooks/07_panel_duzelt.py) | Özgün V2 panel ve grafik güncellemeleri |
| [sonuclar](sonuclar/) | 16 CSV sonuç tablosu |
| [gorseller](gorseller/) | 20 akademik grafik |
| [raporlar](raporlar/) | Akademik araştırma raporu |
| [requirements.txt](requirements.txt) | Kütüphane sürümleri |

## Tekrar Üretilebilirlik

Kaynak Parquet dosyaları `panel/site/veri/` dizinindedir.
Analiz kodları depo kök dizininden çalıştırılacak şekilde
hazırlanmıştır.


Eski panel üretim kodları bütünleşik web tasarımının
üzerine yazabileceğinden tam tekrar üretim işlemi
bu etiketten oluşturulan ayrı bir çalışma kopyasında
gerçekleştirilmelidir.

## Veri ve Lisans

Kaynak: [İstanbul Büyükşehir Belediyesi Açık Veri Portalı](https://data.ibb.gov.tr/),
İBB Açık Veri Lisansı.

- Toplu ulaşım verileri: Ocak–Mart 2024.
- Trafik verileri: 2024.

## Sınırlılıklar

- Eksik günler doldurulmamıştır.
- Kaynak veri satırları bağımsız gözlem sayısı değildir.
- İstasyon karşılaştırma grafiği tam 91 gün gözlenen
  istasyonları kapsamaktadır.
- Araç sayıları ölçüm noktalarının ortalamasıdır.
- Korelasyon sonuçları nedensel etki değildir.
- Analizler gerçek zamanlı veri içermez.

---

[İstanbul Mobilite Veri Platformu](https://goncimik.github.io/istanbul-mobilite-veri-platformu/)

V2, Tech Istanbul Data Engineering Bootcamp kapsamında
geliştirilen V1 platformunun ileri veri analitiği uzantısıdır.
