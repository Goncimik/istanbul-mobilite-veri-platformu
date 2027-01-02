# İstanbul Mobilite Veri Platformu – V2

## İleri Veri Analitiği Raporu

**Araştırmacı:** Hafize Gonca Cömert

## Veri ve yöntem

İBB Açık Veri Portalı kaynaklı yedi Parquet veri seti
kullanılmıştır. Toplu ulaşım verileri Ocak-Mart 2024,
trafik verileri 2024 dönemine aittir.

Orijinal kaynak dosyalar değiştirilmemiştir.
Analiz DuckDB ve Python ile gerçekleştirilmiştir.

## Veri kalitesi

26 tekrar ve değer geçerliliği kontrolü başarılıdır.
Köprü trafik verileri 366 günün 343'ünü kapsamaktadır.
Eksik tarihler doldurulmamıştır.

## Özgün bulgu

Yavuz Sultan Selim Köprüsü'nde araç sayısı ile hızın
ham Pearson korelasyonu 0,1228 iken,
saat ve gün türüne göre grup ortalamaları çıkarıldığında
-0,1447 olarak hesaplanmıştır.

Bu yön değişimi zamansal örüntülerin korelasyon
yorumundaki önemini göstermektedir.
Nedensel etki olarak yorumlanamaz.

## Diğer analizler

- Hatların yoğun saatlere bağımlılığı
- İstasyonların günlük yolculuk değişkenliği
- Özel ve olağan günlerin karşılaştırılması
- Köprülerin hız ve araç profilleri

Yoğun saatler 07.00-09.59 ve 16.00-18.59 olarak
tanımlanmıştır.

İstasyon karşılaştırması grafiğinde tam 91 günlük
gözleme sahip istasyonlar kullanılmıştır.

## Sınırlılıklar

- Tarih ve saat kapsamı tüm varlıklarda eşit değildir.
- Ölçüm noktalarındaki araç ortalamaları toplam köprü
  geçişi olarak yorumlanmamalıdır.
- Özel gün gruplarının gözlem sayıları farklıdır.
- Bulgular betimseldir.
- Trafik ve yolculuk verileri gerçek zamanlı değildir.

## Tekrar üretilebilirlik

Analiz kodları notebooks klasöründe,
tablolar sonuclar klasöründe,
Viridis grafikleri gorseller klasöründedir.
Kütüphane sürümleri requirements.txt dosyasındadır.
