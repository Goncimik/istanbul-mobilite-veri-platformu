from pathlib import Path
import csv
import json
import shutil

BASE = Path("gelistirme/v2")
HEDEF = Path("panel/site/analitik")

(HEDEF / "gorseller").mkdir(parents=True, exist_ok=True)
(HEDEF / "sonuclar").mkdir(parents=True, exist_ok=True)

def oku(ad):
    with open(BASE / "sonuclar" / ad,
              encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

veri = {
    "envanter": oku("01_veri_envanteri.csv"),
    "kalite": oku("03_veri_kalitesi.csv"),
    "eksik": oku("05_kaydi_olmayan_tarihler.csv"),
    "korelasyon": oku("11_kopru_korelasyon_kosullu.csv"),
    "hatlar": oku("13_hat_yogun_saat_bagimliligi.csv"),
    "istasyonlar": oku("14_istasyon_degiskenligi.csv"),
    "ozel": oku("15_ozel_gun_analizi.csv"),
    "kopruler": oku("16_kopru_trafik_profilleri.csv"),
    "dosyalar": [
        p.name for p in sorted((BASE / "sonuclar").glob("*.csv"))
    ]
}

for p in (BASE / "gorseller").glob("*.png"):
    shutil.copy2(p, HEDEF / "gorseller" / p.name)

for p in (BASE / "sonuclar").glob("*.csv"):
    shutil.copy2(p, HEDEF / "sonuclar" / p.name)

html = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>İleri Analitik | İstanbul Mobilite Veri Platformu</title>
<style>
:root{
 --ink:#162633;--muted:#526471;--line:#dbe5e4;
 --purple:#440154;--green:#21918c;--lime:#a0da39;
 --bg:#f4f7f6;
}
*{box-sizing:border-box}
body{margin:0;font:16px/1.6 system-ui,sans-serif;
 color:var(--ink);background:var(--bg)}
header{background:#183c48;color:white;padding:18px 5%}
header a{color:#fff;text-decoration:none}
main{max-width:1250px;margin:auto;padding:30px 22px}
h1{font-size:clamp(28px,5vw,46px);line-height:1.2;margin:8px 0}
h2{font-size:23px;margin-top:0;line-height:1.3}
p{margin:8px 0 16px}
nav{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}
nav a{color:#176d6b;font-weight:650;text-decoration:none}
.hero{padding:25px 0}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:15px}
.kpi,section{background:white;border:1px solid var(--line);
 border-radius:14px;padding:22px;margin-bottom:20px}
.kpi strong{display:block;font-size:26px;color:#176d6b}
.kpi span,.muted{color:var(--muted)}
.filters{display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin:16px 0}
label{display:grid;gap:5px;font-weight:650;flex:1;min-width:200px}
select,input{width:100%;font:inherit;padding:10px;
 border:1px solid #9eaeaf;border-radius:8px;background:white}
.result{background:#edf7f3;padding:15px;border-radius:8px;
 border-left:5px solid var(--green);margin-bottom:16px}
figure{margin:18px 0}
figure img{width:100%;display:block;height:auto}
figcaption{font-size:13px;color:var(--muted)}
.table-wrap{overflow:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{padding:11px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#edf4f2}
summary{cursor:pointer;font-weight:650;color:#176d6b}
.downloads{display:grid;gap:10px;
 grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}
.downloads a{padding:10px;border:1px solid var(--line);
 border-radius:8px;overflow-wrap:anywhere;color:#176d6b}
footer{padding:25px;text-align:center;color:var(--muted)}
@media(max-width:600px){section{padding:15px}main{padding:15px}}
</style>
</head>
<body>
<header>
<a href="../index.html">İstanbul Mobilite Veri Platformu</a>
</header>

<main>
<div class="hero">
<h1>İleri Analitik</h1>
<p>İstanbul'un ulaşım ve trafik örüntülerini
veri kalitesi, zaman kapsamı ve karşılaştırmalı analizlerle inceleyin.</p>
<p class="muted">Araştırmacı: Hafize Gonca Cömert</p>
<p class="muted">V2 · Sabit veri sürümü · Toplu ulaşım: Ocak–Mart 2024 · Trafik: 2024</p>
</div>

<div class="kpis">
 <div class="kpi"><strong id="setler"></strong><span>Veri seti</span></div>
 <div class="kpi"><strong id="satirlar"></strong><span>Analiz kaynak satırı</span></div>
 <div class="kpi"><strong id="testler"></strong><span>Kalite kontrolü</span></div>
 <div class="kpi"><strong id="kapsam"></strong><span>En az bir köprü kaydı bulunan gün</span></div>
</div>

<nav>
<a href="#kopru">Köprüler</a>
<a href="#hat">Hatlar</a>
<a href="#istasyon">İstasyonlar</a>
<a href="#takvim">Özel günler</a>
<a href="#profil">Trafik profilleri</a>
<a href="#veriler">Veriler</a>
</nav>

<section id="kopru">
<h2>Köprülerin araç sayısı ve hız ilişkisi</h2>
<p>Saat ve gün türü farklılıkları giderildiğinde korelasyon nasıl değişiyor?</p>
<div class="filters">
<label>Köprü seçimi<select id="kopruSec"></select></label>
</div>
<div class="result" id="kopruSonuc"></div>
<figure>
<img id="korelasyonGrafik" src="gorseller/04_kopru_korelasyon_karsilastirmasi.png"
 alt="Ham ve düzeltilmiş köprü korelasyonları">
<figcaption>Pearson korelasyonu; nedensel etki ölçümü değildir.</figcaption>
</figure>
</section>

<section id="hat">
<h2>Hatların yoğun saatlere bağımlılığı</h2>
<p>07.00–09.59 ve 16.00–18.59 saat dilimlerindeki
yolculukların toplam yolculuğa oranı.</p>

<div class="filters">
<label>Hat ara<input id="hatAra" placeholder="Örn. M7, Marmaray"></label>
<label>Hat seçimi<select id="hatSec"></select></label>
</div>
<div class="result" id="hatSonuc"></div>

<figure>
<img loading="lazy" src="gorseller/05_hat_yogun_saat_payi.png"
 alt="En çok yolculuk yapılan kaynak hatların yoğun saat payı">
<figcaption>Genel karşılaştırma: en çok yolculuk yapılan 10 kaynak hat kodu. Seçilen hattın ayrıntısı yukarıdadır.</figcaption>
</figure>
</section>

<section id="istasyon">
<h2>İstasyonların yolculuk değişkenliği</h2>
<p>Günlük yolculukların standart sapmasının ortalamaya oranı (CV).</p>
<div class="filters">
<label>İstasyon seçimi<select id="istasyonSec"></select></label>
</div>
<div class="result" id="istasyonSonuc"></div>

<figure>
<img loading="lazy" src="gorseller/06_istasyon_degiskenligi.png"
 alt="Tam 91 gün gözlenen istasyonların değişkenliği">
<figcaption>Genel karşılaştırma: grafik yalnızca 91 gün gözlenen istasyonları gösterir. Seçilen istasyonun ayrıntısı yukarıdadır.</figcaption>
</figure>
</section>

<section id="takvim">
<h2>Olağan ve özel günlerin karşılaştırılması</h2>
<div class="filters">
<label>Gün türü<select id="gunSec"></select></label>
</div>
<div class="table-wrap">
<table>
<thead><tr>
<th>Dönem</th><th>Gün sayısı</th><th>Günlük ortalama</th>
</tr></thead>
<tbody id="gunTablo"></tbody>
</table></div>

<figure>
<img loading="lazy" id="ozelGrafik" src="gorseller/07_ozel_gun_yolculuk.png"
 alt="Özel ve olağan hafta içi günlerin yolculuk ortalaması">
</figure>
</section>

<section id="profil">
<h2>Köprülerin karşılaştırmalı trafik profilleri</h2>
<div class="filters">
<label>Köprü seçimi<select id="profilSec"></select></label>
</div>
<div class="result" id="profilSonuc"></div>
<figure>
<img loading="lazy" id="profilGrafik" src="gorseller/08_kopru_trafik_profilleri.png"
 alt="Köprülerin ortalama hız ve araç ölçümleri">
<figcaption>Araç değerleri ölçüm noktaları ortalamasıdır;
toplam köprü geçiş sayısı değildir.</figcaption>
</figure>

<details>
<summary>Diğer keşifsel grafikler</summary>
<figure><img loading="lazy" src="gorseller/01_gunluk_yolculuk.png"
alt="Günlük yolculuk zaman serisi"></figure>
<figure><img loading="lazy" src="gorseller/02_saatlik_yolculuk.png"
alt="Saatlik yolculuk dağılımı"></figure>
<figure><img loading="lazy" src="gorseller/03_kopru_hiz_haritasi.png"
alt="Köprülerin saatlik hız ısı haritası"></figure>
</details>
</section>

<section id="veriler">
<h2>Analiz verileri</h2>
<p>Tekrar üretilebilir araştırma için analiz sonuçlarını CSV olarak indirin.</p>
<div class="downloads" id="indirmeler"></div>
</section>

<section>
<h2>Yöntem ve sınırlılıklar</h2>
<ul>
<li>Toplu ulaşım: Ocak–Mart 2024. Trafik: 2024.</li>
<li>Kaynak: İBB Açık Veri Portalı.</li>
<li>Python ve DuckDB ile analiz; Viridis ile görselleştirme.</li>
<li>Kayıp günler doldurulmamıştır. Kapsama her varlıkta aynı değildir.</li>
<li>Kaynak veri setleri farklı ayrıntı düzeylerinden oluşur;
toplam satır sayısı bağımsız gözlem sayısı değildir.</li>
<li>Sonuçlar betimseldir, nedensellik kanıtlamaz ve gerçek zamanlı değildir.</li>
</ul>
</section>
</main>

<footer>İstanbul Mobilite Veri Platformu · İleri Analitik V2</footer>

<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const fmt = (x,d=2) => Number(x).toLocaleString("tr-TR",{
 maximumFractionDigits:d
});

$("setler").textContent=D.envanter.length;
$("satirlar").textContent=fmt(D.envanter.reduce(
 (s,r)=>s+Number(r.satir_sayisi),0),0);

$("testler").textContent=D.kalite.filter(
 r=>r.durum==="GECTI").length+"/"+D.kalite.length;

const eksik=D.eksik.filter(
 r=>r.veri_seti==="koprulerin_saatlik_trafigi").length;
$("kapsam").textContent=(366-eksik)+"/366";

function secenek(id,rows,label,def=""){
 const sel=$(id);
 sel.replaceChildren();
 rows.forEach(r=>sel.add(new Option(label(r),r.id)));
 if([...sel.options].some(o=>o.value===def))sel.value=def;
}

function filtre(id,rows,label,def,goster){
 secenek(id,rows,label,def);
 $(id).addEventListener("change",goster);
 goster();
}

const K=D.korelasyon.map(r=>({...r,id:r.kopru}));

filtre("kopruSec",K,r=>r.kopru,
 "Yavuz Sultan Selim Köprüsü",()=>{
 const r=K.find(x=>x.id===$("kopruSec").value);
 $("korelasyonGrafik").src="gorseller/korelasyon_sec_"+K.indexOf(r)+".png";
 $("kopruSonuc").textContent=
 `Ham korelasyon: ${fmt(r.ham_r,4)} | Düzeltilmiş: ${
 fmt(r.kosullu_r,4)} | Gözlem: ${fmt(r.n,0)}`;
});

const H=D.hatlar.map(r=>({...r,id:r.hat}));

function hatGoster(){
 const r=H.find(x=>x.id===$("hatSec").value);
 $("hatSonuc").textContent=r?
 `${r.ad} | Yoğun saat payı: %${fmt(r.yogun_saat_payi)}
 | Toplam yolculuk: ${fmt(r.toplam_yolculuk,0)} | Gözlenen gün: ${r.gozlenen_gun}/91`:
 "Eşleşen hat bulunamadı.";
}
filtre("hatSec",H,r=>r.hat+" - "+r.alt_tur,"M7",hatGoster);

$("hatAra").addEventListener("input",()=>{
 const q=$("hatAra").value.toLocaleLowerCase("tr-TR");
 const rows=H.filter(r=>
 (r.hat+" "+r.ad+" "+r.alt_tur)
 .toLocaleLowerCase("tr-TR").includes(q));
 secenek("hatSec",rows,r=>r.hat+" - "+r.alt_tur,"");
 hatGoster();
});

const I=D.istasyonlar.map((r,i)=>({...r,id:String(i)}));

filtre("istasyonSec",I,r=>r.hat+" - "+r.istasyon,"0",()=>{
 const r=I.find(x=>x.id===$("istasyonSec").value);
 $("istasyonSonuc").textContent=
 `${r.istasyon} | CV: %${fmt(r.cv_yuzde)}
 | Ort. günlük yolculuk: ${fmt(r.ortalama_yolculuk)}
 | Gözlenen gün: ${r.gozlenen_gun}`;
});

const gunler=[...new Set(D.ozel.map(r=>r.gun_turu))]
 .map(x=>({id:x,ad:x}));

filtre("gunSec",gunler,r=>r.ad,"Hafta içi",()=>{
 const tbody=$("gunTablo");
 const grafikler={
   "Hafta içi":"07_ozel_gun_yolculuk.png",
   "Cumartesi":"09_ozel_gun_cumartesi.png",
   "Pazar":"10_ozel_gun_pazar.png"
 };
 $("ozelGrafik").src="gorseller/"+grafikler[$("gunSec").value];
 $("ozelGrafik").alt=$("gunSec").value+" yolculuk karşılaştırması";
 tbody.replaceChildren();
 D.ozel.filter(r=>r.gun_turu===$("gunSec").value)
 .forEach(r=>{
  const tr=document.createElement("tr");
  [r.donem,r.gun_sayisi,fmt(r.gunluk_ortalama)]
  .forEach(x=>{
   const td=document.createElement("td");
   td.textContent=x;
   tr.append(td);
  });
  tbody.append(tr);
 });
});

const P=D.kopruler.map(r=>({...r,id:r.kopru}));
filtre("profilSec",P,r=>r.kopru,P[0].id,()=>{
 const r=P.find(x=>x.id===$("profilSec").value);
 $("profilGrafik").src="gorseller/profil_sec_"+P.indexOf(r)+".png";
 $("profilSonuc").textContent=
 `Ortalama hız: ${fmt(r.ortalama_hiz)} km/sa
 | Ortalama araç: ${fmt(r.ortalama_arac)}
 | Saat kapsamı: %${fmt(r.yillik_saat_kapsam_yuzde)}`;
});

D.dosyalar.forEach(ad=>{
 const a=document.createElement("a");
 a.href="sonuclar/"+ad;
 a.download=ad;
 a.textContent=ad;
 $("indirmeler").append(a);
});
</script>
</body>
</html>
"""

icerik = json.dumps(
    veri, ensure_ascii=False
).replace("<", "\\u003c")

(HEDEF / "index.html").write_text(
    html.replace("__DATA__", icerik),
    encoding="utf-8"
)

print("V2 İLERİ ANALİTİK PANELİ HAZIR")
print("Sayfa: panel/site/analitik/index.html")
print("20 grafik ve 16 CSV analiz dosyası eklendi.")
print("V1 ana sayfası değiştirilmedi.")
