-- Uygulama 4 | İleri Görev
-- Soru: Şişli'den 08.00-08.30 arasında kaç geçiş oldu?

SELECT SUM(gecis) AS toplam_gecis
FROM lake.gold.durak_yogunluk
WHERE durak = 'SISLI';