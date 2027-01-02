"use strict";

const R = {
  mavi:"#1f62d8",
  lacivert:"#161c4e",
  turuncu:"#ee5a24",
  gri:"#a3a9ba",
  cizgi:"#ebe8df"
};

const $ = id => document.getElementById(id);
const n = v => Number(v);
const f = (v,d=2) => Number(v).toLocaleString("tr-TR",{
  maximumFractionDigits:d
});
const grafikler = {};
let D;
let HATLAR = [], ISTASYONLAR = [];

function veri(k) {
  return D[Object.keys(D).find(x=>x.startsWith(k+"_"))];
}

function grafik(id,type,labels,datasets,options={}) {
  if(grafikler[id]) grafikler[id].destroy();

  grafikler[id] = new Chart($(id),{
    type,
    data:{labels,datasets},
    options:{
      responsive:true,
      maintainAspectRatio:false,
      locale:"tr-TR",
      animation:false,
      plugins:{
        legend:{display:datasets.length>1}
      },
      ...options
    }
  });
}

function secenek(id,rows,etiket,varsayilan) {
  const el=$(id);
  const onceki=el.value;
  el.replaceChildren();

  rows.forEach(r=>{
    const o=document.createElement("option");
    o.value=r.value;
    o.textContent=etiket(r);
    el.append(o);
  });

  if(rows.some(r=>r.value===onceki)) el.value=onceki;
  else if(varsayilan!=null) el.value=varsayilan;
}

function cubuk(id,labels,values,colors,axis,max) {
  grafik(id,"bar",labels,[{
    data:values,
    backgroundColor:colors,
    borderRadius:4
  }],{
    indexAxis:"y",
    scales:{
      x:{
        beginAtZero:true,
        ...(max===undefined?{}:{max}),
        title:{display:true,text:axis},
        grid:{color:R.cizgi}
      },
      y:{grid:{display:false}}
    }
  });
}

function kopruGoster() {
  const rows=veri("11");
  const k=$("kopru").value;
  const r=rows.find(x=>x.kopru===k);

  $("kopru-bilgi").textContent=
    `Ham korelasyon: ${f(r.ham_r,4)} | `+
    `Düzeltilmiş: ${f(r.kosullu_r,4)} | Gözlem: ${f(r.n,0)}`;

  grafik("korelasyon","bar",rows.map(x=>x.kopru),[
    {
      label:"Ham korelasyon",
      data:rows.map(x=>n(x.ham_r)),
      backgroundColor:rows.map(x=>x.kopru===k?R.mavi:"#b8ccec")
    },
    {
      label:"Düzeltilmiş korelasyon",
      data:rows.map(x=>n(x.kosullu_r)),
      backgroundColor:rows.map(x=>x.kopru===k?R.turuncu:"#efd3c4")
    }
  ],{
    indexAxis:"y",
    scales:{
      x:{
        min:-1,max:1,
        title:{display:true,text:"Pearson korelasyon katsayısı"},
        grid:{color:R.cizgi}
      },
      y:{grid:{display:false}}
    }
  });
}

function hatFiltrele() {
  const q=$("hat-ara").value.trim().toLocaleLowerCase("tr-TR");
  const rows=HATLAR.filter(r=>
    `${r.hat} ${r.ad} ${r.alt_tur}`
      .toLocaleLowerCase("tr-TR").includes(q)
  );

  secenek("hat",rows,r=>`${r.hat} - ${r.alt_tur}`);
  if(!rows.length) $("hat-bilgi").textContent="Eşleşen hat bulunamadı.";
  hatGoster();
}

function pay(r) {
  return 100*n(r.yogun_saat_yolculuk)/n(r.toplam_yolculuk);
}

function hatGoster() {
  const r=HATLAR.find(x=>x.value===$("hat").value);

  if(r) $("hat-bilgi").textContent=
    `${r.hat} | Yoğun saat payı: %${f(pay(r))} | `+
    `Toplam yolculuk: ${f(r.toplam_yolculuk,0)} | `+
    `Gözlenen gün: ${r.gozlenen_gun}/91`;

  const top=[...HATLAR]
    .sort((a,b)=>n(b.toplam_yolculuk)-n(a.toplam_yolculuk))
    .slice(0,10).sort((a,b)=>pay(b)-pay(a));

  if(r && !top.some(x=>x.value===r.value)) {
    $("hat-bilgi").textContent +=
      " | Seçilen hat, en çok yolculuk yapılan 10 hat arasında değildir.";
  }

  cubuk("hat-grafik",
    top.map(x=>x.hat),
    top.map(pay),
    top.map(x=>x.value===$("hat").value?R.mavi:"#9dbdf3"),
    "Yoğun saat yolculuk payı (%)",100
  );
}

function istasyonGoster() {
  const r=ISTASYONLAR.find(x=>x.value===$("istasyon").value);

  $("istasyon-bilgi").textContent=
    `${r.istasyon} | CV: %${f(r.cv_yuzde)} | `+
    `Ort. günlük yolculuk: ${f(r.ortalama_yolculuk)} | `+
    `Gözlenen gün: ${r.gozlenen_gun}`;

  const top=ISTASYONLAR.filter(x=>n(x.gozlenen_gun)===91)
    .sort((a,b)=>n(b.cv_yuzde)-n(a.cv_yuzde)).slice(0,10);

  if(n(r.gozlenen_gun)!==91) {
    $("istasyon-bilgi").textContent +=
      " | Tam 91 gün gözlenmediği için karşılaştırma grafiğinde yer almıyor.";
  } else if(!top.some(x=>x.value===r.value)) {
    $("istasyon-bilgi").textContent +=
      " | En değişken 10 istasyon arasında değildir.";
  }

  cubuk("istasyon-grafik",
    top.map(x=>`${x.hat} - ${x.istasyon}`),
    top.map(x=>n(x.cv_yuzde)),
    top.map(x=>x.value===r.value?R.mavi:"#9dbdf3"),
    "Varyasyon katsayısı (%)"
  );
}

function ozelGoster() {
  const tur=$("gun-turu").value;
  const rows=veri("15").filter(r=>r.gun_turu===tur)
    .sort((a,b)=>n(b.gunluk_ortalama)-n(a.gunluk_ortalama));

  const renk={
    "Olağan":R.mavi,
    "Ramazan":R.turuncu,
    "Yarıyıl tatili":R.lacivert,
    "Yılbaşı":"#9dbdf3"
  };

  const tablo=$("ozel-tablo");
  tablo.replaceChildren();

  rows.forEach(r=>{
    const tr=document.createElement("tr");
    [r.donem,r.gun_sayisi,f(r.gunluk_ortalama)].forEach(v=>{
      const td=document.createElement("td");
      td.textContent=v;
      tr.append(td);
    });
    tablo.append(tr);
  });

  grafik("ozel-grafik","bar",
    rows.map(r=>`${r.donem} (n=${r.gun_sayisi})`),[{
      data:rows.map(r=>n(r.gunluk_ortalama)/1000000),
      backgroundColor:rows.map(r=>renk[r.donem]||R.gri),
      borderRadius:4
    }],{
      plugins:{
        legend:{display:false},
        title:{display:true,text:`${tur} yolculukları`}
      },
      scales:{
        y:{
          beginAtZero:true,max:10,
          title:{display:true,text:"Günlük ortalama yolculuk (milyon)"}
        }
      }
    });
}

function profilGoster() {
  const rows=[...veri("16")]
    .sort((a,b)=>n(b.ortalama_hiz)-n(a.ortalama_hiz));
  const k=$("profil").value;
  const r=rows.find(x=>x.kopru===k);

  $("profil-bilgi").textContent=
    `Ortalama hız: ${f(r.ortalama_hiz)} km/sa | `+
    `Ortalama araç: ${f(r.ortalama_arac)} | `+
    `Saat kapsamı: %${f(r.yillik_saat_kapsam_yuzde)}`;

  const labels=rows.map(x=>x.kopru);
  const colors=rows.map(x=>x.kopru===k?R.mavi:"#9dbdf3");

  cubuk("hiz",labels,rows.map(x=>n(x.ortalama_hiz)),colors,"km/sa");
  cubuk("arac",labels,rows.map(x=>n(x.ortalama_arac)),colors,
    "Ölçüm noktaları ortalaması");
}

function kesifGoster() {
  const gun=[...veri("09")].sort((a,b)=>a.gun.localeCompare(b.gun));
  const gm=new Map(gun.map(r=>[r.gun,n(r.yolculuk)]));
  const tarihler=[],yolculuk=[];

  for(let t=Date.UTC(2024,0,1);t<Date.UTC(2024,3,1);t+=86400000) {
    const d=new Date(t).toISOString().slice(0,10);
    tarihler.push(d);
    yolculuk.push(gm.has(d)?gm.get(d):null);
  }

  grafik("gunluk","line",tarihler,[{
    label:"Günlük yolculuk",
    data:yolculuk,
    borderColor:R.mavi,
    pointRadius:0,
    pointHoverRadius:5,
    pointHitRadius:15,
    spanGaps:false
  }],{
    interaction:{mode:"index",intersect:false},
    plugins:{
      legend:{display:false},
      tooltip:{
        callbacks:{
          label:ctx=>`Yolculuk: ${f(ctx.parsed.y,0)}`
        }
      }
    },
    scales:{
      x:{ticks:{maxTicksLimit:10,maxRotation:0}},
      y:{title:{display:true,text:"Yolculuk sayısı"}}
    }
  });

  const saat=[...veri("10")].sort((a,b)=>n(a.saat)-n(b.saat));

  grafik("saatlik","bar",saat.map(r=>r.saat),[{
    data:saat.map(r=>n(r.ortalama_yolculuk)),
    backgroundColor:saat.map(r=>(
      (n(r.saat)>=7&&n(r.saat)<=9)||
      (n(r.saat)>=16&&n(r.saat)<=18)
    )?R.turuncu:R.mavi)
  }],{
    scales:{y:{beginAtZero:true,title:{
      display:true,text:"Ortalama yolculuk"
    }}}
  });

  const rows=veri("08");
  const hedef=$("isi-haritasi");
  hedef.replaceChildren();

  function eleman(tag,sinif,metin){
    const e=document.createElement(tag);
    if(sinif) e.className=sinif;
    if(metin!==undefined) e.textContent=metin;
    return e;
  }

  const kopruler=[...new Set(rows.map(r=>r.kopru))];

  kopruler.forEach(k=>{
    const map=new Map(rows.filter(r=>r.kopru===k)
      .map(r=>[n(r.saat),n(r.ortalama_hiz)]));

    const hiz=Array.from({length:24},(_,i)=>map.get(i)??null);
    const mevcut=hiz.filter(v=>v!==null);
    const az=Math.min(...mevcut);
    const cok=Math.max(...mevcut);

    const satir=eleman("div","kopru-satir");
    const bilgi=eleman("div");
    const yavas=hiz.indexOf(az);

    bilgi.append(
      eleman("b","",k),
      eleman("span","kucuk",
        `en yavaş ${String(yavas).padStart(2,"0")}.00, ${f(az,1)} km/sa`)
    );

    const saatler=eleman("div","saatler");

    hiz.forEach((h,i)=>{
      const kutu=eleman("span");
      if(h===null){
        kutu.style.background="#dfdcd2";
        kutu.title="Ölçüm yok";
      }else{
        const oran=cok===az?0:Math.round(100*(cok-h)/(cok-az));
        kutu.style.background=
          `color-mix(in srgb, #a5380b ${oran}%, #fdeee5)`;
        kutu.title=`${String(i).padStart(2,"0")}.00: ortalama ${f(h,1)} km/sa`;
      }
      saatler.append(kutu);
    });

    satir.append(bilgi,saatler);
    hedef.append(satir);
  });

  const satir=eleman("div","kopru-satir");
  const eksen=eleman("div","saatler eksen");
  for(let i=0;i<24;i++){
    eksen.append(eleman("span","",
      i%6===0?String(i).padStart(2,"0")+".00":""));
  }
  satir.append(eleman("div"),eksen);
  hedef.append(satir);
}

async function baslat() {
  const yanit=await fetch("veri.json");
  if(!yanit.ok) throw new Error("Veri dosyası okunamadı.");
  D=await yanit.json();

  Chart.defaults.font.family="Figtree, sans-serif";
  Chart.defaults.color="#59617a";

  $("veri-sayisi").textContent=veri("01").length;
  $("satir-sayisi").textContent=f(veri("01")
    .reduce((s,r)=>s+n(r.satir_sayisi),0),0);
  $("kalite-sayisi").textContent=
    `${veri("03").filter(r=>n(r.sorun_sayisi)===0).length}/${veri("03").length}`;
  $("gun-sayisi").textContent=
    `${Math.max(...veri("16").map(r=>n(r.gozlenen_gun)))}/366`;

  HATLAR=veri("13").map((r,i)=>({...r,value:String(i)}));
  ISTASYONLAR=veri("14").map((r,i)=>({...r,value:String(i)}));

  secenek("kopru",veri("11").map(r=>({...r,value:r.kopru})),
    r=>r.kopru,"Yavuz Sultan Selim Köprüsü");

  secenek("hat",HATLAR,r=>`${r.hat} - ${r.alt_tur}`,
    HATLAR.find(r=>r.hat==="M7")?.value);

  secenek("istasyon",ISTASYONLAR,r=>`${r.hat} - ${r.istasyon}`,
    ISTASYONLAR.find(r=>r.hat==="M11"&&r.istasyon==="Hasdal")?.value);

  secenek("gun-turu",["Hafta içi","Cumartesi","Pazar"]
    .map(value=>({value})),r=>r.value,"Hafta içi");

  secenek("profil",veri("16").map(r=>({...r,value:r.kopru})),
    r=>r.kopru,"Yavuz Sultan Selim Köprüsü");

  const olaylar={
    kopru:kopruGoster,hat:hatGoster,
    istasyon:istasyonGoster,"gun-turu":ozelGoster,
    profil:profilGoster
  };

  Object.entries(olaylar).forEach(([id,fn])=>{
    $(id).addEventListener("change",fn);
    fn();
  });


  kesifGoster();


}

baslat().catch(e=>{
  console.error(e);
  $("kopru-bilgi").textContent="Veriler yüklenemedi: "+e.message;
});
