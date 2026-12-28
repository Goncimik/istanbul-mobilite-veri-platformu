bulgu(async () => {
  const istasyonlar = (await yukle("istasyon_gunluk")).MARMARAY;

  const avrupa = [
    "Halkalı",
    "Mustafa Kemal",
    "Küçükçekmece",
    "Florya",
    "Florya Akvaryum",
    "Yeşilköy",
    "Yeşilyurt",
    "Ataköy",
    "Bakırköy",
    "Yenimahalle",
    "Zeytinburnu",
    "Kazlıçeşme",
    "Yenikapı",
    "Sirkeci"
  ];

  const anadolu = [
    "Üsküdar",
    "Ayrılık Çeşmesi",
    "Söğütlüçeşme",
    "Feneryolu",
    "Göztepe",
    "Erenköy",
    "Suadiye",
    "Bostancı",
    "Küçükyalı",
    "İdealtepe",
    "Süreyya Plajı",
    "Maltepe",
    "Cevizli",
    "Atalar",
    "Başak",
    "Kartal",
    "Yunus",
    "Pendik",
    "Kaynarca",
    "Tersane",
    "Güzelyalı",
    "Aydintepe",
    "İçmeler",
    "Tuzla"
  ];

  const kocaeli = [
    "Çayırova",
    "Fatih",
    "Osmangazi",
    "Darıca",
    "Gebze"
  ];

  const kayitlar = Object.entries(istasyonlar);

  const avrupaVeri = kayitlar.filter(
    ([ad]) => avrupa.includes(ad)
  );

  const anadoluVeri = kayitlar.filter(
    ([ad]) => anadolu.includes(ad)
  );

  const kocaeliVeri = kayitlar.filter(
    ([ad]) => kocaeli.includes(ad)
  );

  const avrupaToplam = toplam(
    avrupaVeri.map(([, gecis]) => ortalama(gecis))
  );

  const anadoluToplam = toplam(
    anadoluVeri.map(([, gecis]) => ortalama(gecis))
  );

  const avrupaOrtalama = avrupaToplam / avrupaVeri.length;
  const anadoluOrtalama = anadoluToplam / anadoluVeri.length;

  const yuzdeFark =
    ((avrupaOrtalama - anadoluOrtalama) / anadoluOrtalama) * 100;

  return {
    baslik: "Marmaray’da istasyon başına Avrupa önde",

    metin: [
      `Marmaray'ın İstanbul sınırlarında Avrupa yakasında ${sayi(avrupaVeri.length)}, Anadolu yakasında ${sayi(anadoluVeri.length)} istasyonu bulunuyor. Günlük ortalama toplam geçiş Avrupa yakasında ${okunur(avrupaToplam)}, Anadolu yakasında ${okunur(anadoluToplam)}.`,

      `İstasyon başına günlük ortalama geçiş Avrupa yakasında ${sayi(avrupaOrtalama, 0)}, Anadolu yakasında ${sayi(anadoluOrtalama, 0)}. Avrupa yakasında istasyon başına geçiş yoğunluğu yüzde ${sayi(yuzdeFark, 1)} daha fazla.`
    ],

    cubuk: {
      etiketler: ["Avrupa Yakası", "Anadolu Yakası"],
      veri: [avrupaOrtalama, anadoluOrtalama],
      birim: "günlük ortalama geçiş",

      renk: [RENK.rayli, RENK.karayolu],

      aciklama: [
        ["Avrupa Yakası", RENK.rayli],
        ["Anadolu Yakası", RENK.karayolu]
      ]
    },

    not: `Ocak-Mart 2024, turnike geçişleri. Karşılaştırma istasyon başına günlük ortalamayı göstermektedir. Kocaeli sınırlarındaki ${sayi(kocaeliVeri.length)} istasyon karşılaştırma dışında tutulmuştur. Veri kaynağı: İBB Açık Veri Portalı.`
  };
});