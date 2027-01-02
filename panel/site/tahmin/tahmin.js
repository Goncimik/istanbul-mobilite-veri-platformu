"use strict";

const R = {
  mavi:"#1f62d8",
  lacivert:"#161c4e",
  turuncu:"#ee5a24",
  gri:"#a3a9ba",
  cizgi:"#ebe8df"
};

const AD = {
  B1_Persistence:"Persistence",
  B2_Daily_Seasonal_Naive:"Günlük Naive",
  B3_Weekly_Seasonal_Naive:"Haftalık Naive",
  B4_Historical_Conditional_Median:"Tarihsel medyan",
  B5_Ridge:"Ridge Regression",
  RandomForest:"Random Forest",
  XGBoost:"XGBoost",
  LightGBM:"LightGBM"
};

const $ = id => document.getElementById(id);
const ad = m => AD[m] || m;
const f = (v,n=3) => v==null?"—":
  Number(v).toLocaleString("tr-TR",{
    minimumFractionDigits:n,maximumFractionDigits:n
  });

const zaman = s => s.replace("T"," ").slice(0,16);
const grafikler = {};
let D;

function grafik(id,type,data,extra={}) {
  if(grafikler[id]) grafikler[id].destroy();
  grafikler[id]=new Chart($(id),{
    type,data,
    options:{
      responsive:true,
      maintainAspectRatio:false,
      animation:false,
      plugins:{legend:{display:false}},
      ...extra
    }
  });
}

function cubuk(id,labels,values,colors) {
  grafik(id,"bar",{
    labels,
    datasets:[{
      data:values,
      backgroundColor:colors,
      borderRadius:4
    }]
  },{
    indexAxis:"y",
    scales:{
      x:{
        beginAtZero:true,
        grid:{color:R.cizgi},
        title:{
          display:["model-grafik","kopru-grafik"].includes(id),
          text:"MAE (km/sa)"
        }
      },
      y:{grid:{display:false}}
    }
  });
}

function satir(body,values,selected=false) {
  const tr=document.createElement("tr");
  if(selected) tr.className="secilen";

  values.forEach(v=>{
    const td=document.createElement("td");
    td.textContent=v;
    if(v==="Kritik") td.className="kritik";
    if(v==="Uyarı") td.className="uyari";
    tr.append(td);
  });

  body.append(tr);
}

function secenek(id,pairs,ilk) {
  $(id).replaceChildren(
    ...pairs.map(([v,l])=>new Option(l,v))
  );
  $(id).value=ilk;
}

function modelGoster() {
  const m=$("model").value;
  const k=$("kopru").value;

  const g=D.performans.find(r=>r.model===m);
  const b=D.kopru_performansi.find(
    r=>r.model===m&&r.kopru===k
  );

  $("model-bilgi").textContent=
    `${ad(m)} | Genel MAE: ${f(g.mae)} km/sa | `+
    `${k}: MAE ${f(b.mae)} · RMSE ${f(b.rmse)} · R² ${f(b.r2,4)}`;

  cubuk(
    "model-grafik",
    D.performans.map(r=>ad(r.model)),
    D.performans.map(r=>r.mae),
    D.performans.map(r=>r.model===m?R.mavi:"#9dbdf3")
  );

  const kp=D.kopru_performansi.filter(
    r=>r.model===m
  ).sort((a,b)=>a.mae-b.mae);

  cubuk(
    "kopru-grafik",
    kp.map(r=>r.kopru),
    kp.map(r=>r.mae),
    kp.map(r=>r.kopru===k?R.mavi:"#9dbdf3")
  );

  const v=[...D.karsilastirma].sort(
    (a,b)=>a.mae_ort-b.mae_ort
  );

  grafik("validation-grafik","bar",{
    labels:v.map(r=>ad(r.model)),
    datasets:[
      {label:"Doğrulama MAE",
       data:v.map(r=>r.mae_ort),backgroundColor:R.mavi},
      {label:"Test MAE",
       data:v.map(r=>r.mae),backgroundColor:R.turuncu}
    ]
  },{
    plugins:{legend:{display:true}},
    scales:{y:{beginAtZero:true,grid:{color:R.cizgi}}}
  });

  const body=document.querySelector("#performans-tablo tbody");
  body.replaceChildren();

  D.performans.forEach(r=>satir(body,[
    ad(r.model),f(r.mae),f(r.rmse),
    f(r.r2,4),f(r.medae)
  ],r.model===m));
}

function aralikGecerli() {
  return $("bas").value&&$("son").value&&
    $("bas").value<=$("son").value&&
    $("bas").value>="2024-11-01"&&
    $("son").value<="2024-12-31";
}

function aralikta(r) {
  const gun=r.zaman.slice(0,10);
  return gun>=$("bas").value&&gun<=$("son").value;
}

function tahminGoster() {
  const m=$("model").value;
  const k=$("kopru").value;
  const rows=D.profiller[k][m].filter(aralikta);

  const mae=rows.length?
    rows.reduce((s,r)=>s+Math.abs(r.hata),0)/rows.length:null;

  $("tahmin-bilgi").textContent=
    `${k} | ${ad(m)} | ${rows.length} gözlem | `+
    `Seçili dönem MAE: ${f(mae)} km/sa`;

  const map=new Map(rows.map(r=>[r.zaman,r]));
  const labels=[],gercek=[],tahmin=[],hata=[];

  const bas=Date.parse($("bas").value+"T00:00:00Z");
  const son=Date.parse($("son").value+"T23:00:00Z");

  for(let t=bas;t<=son;t+=3600000) {
    const s=new Date(t).toISOString().slice(0,13)+":00";
    const r=map.get(s);
    labels.push(zaman(s));
    gercek.push(r?r.gercek:null);
    tahmin.push(r?r.tahmin:null);
    hata.push(r?r.hata:null);
  }

  grafik("tahmin-grafik","line",{
    labels,
    datasets:[
      {label:"Gerçek hız",data:gercek,
       borderColor:R.mavi,backgroundColor:R.mavi,
       pointRadius:0,spanGaps:false},
      {label:"Tahmin",data:tahmin,
       borderColor:R.turuncu,backgroundColor:R.turuncu,
       borderDash:[6,3],pointRadius:0,spanGaps:false}
    ]
  },{
    plugins:{legend:{display:true}},
    interaction:{mode:"index",intersect:false},
    scales:{
      x:{ticks:{maxTicksLimit:8},grid:{display:false}},
      y:{title:{display:true,text:"km/sa"},grid:{color:R.cizgi}}
    }
  });

  grafik("hata-grafik","bar",{
    labels,
    datasets:[{
      label:"Gerçek - tahmin",
      data:hata,
      backgroundColor:hata.map(v=>
        v!==null&&v<0?R.turuncu:R.mavi
      )
    }]
  },{
    scales:{
      x:{ticks:{maxTicksLimit:8},grid:{display:false}},
      y:{grid:{color:R.cizgi}}
    }
  });
}

function shapGoster() {
  const k=$("kopru").value;
  const genel=D.shap.slice(0,10);

  const yerel=D.shap_kopru.filter(
    r=>r.kopru===k
  ).sort(
    (a,b)=>b.ortalama_mutlak_shap-a.ortalama_mutlak_shap
  ).slice(0,10);

  $("shap-kopru-ad").textContent=k;

  cubuk("shap-global",
    genel.map(r=>r.degisken),
    genel.map(r=>r.ortalama_mutlak_shap),
    R.mavi
  );

  cubuk("shap-kopru",
    yerel.map(r=>r.degisken),
    yerel.map(r=>r.ortalama_mutlak_shap),
    R.mavi
  );

  const l=D.shap_tekil;

  $("shap-tekil-bilgi").textContent=
    `${l[0].kopru} | ${zaman(l[0].hedef_zamani)} | `+
    `Gerçek: ${f(l[0].gercek_hiz,2)} km/sa | `+
    `Tahmin: ${f(l[0].tahmin_hiz,2)} km/sa | `+
    `Baz tahmin: ${f(l[0].baz_tahmin,2)} km/sa`;

  grafik("shap-local","bar",{
    labels:l.map(r=>r.degisken),
    datasets:[{
      data:l.map(r=>r.shap_katkisi),
      backgroundColor:l.map(r=>
        r.shap_katkisi>=0?R.mavi:R.turuncu
      )
    }]
  },{
    indexAxis:"y",
    scales:{
      x:{title:{display:true,text:"SHAP katkısı (km/sa)"}},
      y:{grid:{display:false}}
    }
  });
}

function anomaliGoster() {
  const k=$("kopru").value;
  const e=D.esikler.find(r=>r.kopru===k);

  const rows=D.anomali.filter(
    r=>r.kopru===k&&aralikta(r)
  );

  const u=rows.filter(r=>r.seviye==="Uyarı").length;
  const c=rows.filter(r=>r.seviye==="Kritik").length;

  $("anomali-bilgi").textContent=
    `${k} | ${rows.length} ölçüm | ${u} uyarı | `+
    `${c} kritik sapma | Uyarı eşiği: ${f(e.uyari_esigi)} | `+
    `Kritik eşik: ${f(e.kritik_esigi)} km/sa`;

  grafik("esik-grafik","bar",{
    labels:D.esikler.map(r=>r.kopru),
    datasets:[
      {label:"Uyarı eşiği",
       data:D.esikler.map(r=>r.uyari_esigi),
       backgroundColor:R.mavi},
      {label:"Kritik eşik",
       data:D.esikler.map(r=>r.kritik_esigi),
       backgroundColor:R.turuncu}
    ]
  },{
    indexAxis:"y",
    plugins:{legend:{display:true}}
  });

  const gunler=new Map();

  rows.forEach(r=>{
    const day=r.zaman.slice(0,10);
    if(!gunler.has(day)) gunler.set(day,{u:0,k:0});
    const g=gunler.get(day);
    if(r.seviye==="Uyarı") g.u++;
    if(r.seviye==="Kritik") g.k++;
  });

  const days=[...gunler.keys()].sort();

  grafik("anomali-grafik","bar",{
    labels:days,
    datasets:[
      {label:"Uyarı",data:days.map(d=>gunler.get(d).u),
       backgroundColor:R.mavi},
      {label:"Kritik",data:days.map(d=>gunler.get(d).k),
       backgroundColor:R.turuncu}
    ]
  },{
    plugins:{legend:{display:true}},
    scales:{
      x:{stacked:true},
      y:{stacked:true,beginAtZero:true}
    }
  });

  const s=$("seviye").value;

  const a=rows.filter(r=>
    r.seviye!=="Normal"&&(s==="tum"||r.seviye===s)
  ).sort((x,y)=>y.mutlak_hata-x.mutlak_hata);

  $("anomali-adet").textContent=
    `${a.length} sapma bulundu. En büyük 100 kayıt gösterilir.`;

  const body=document.querySelector("#anomali-tablo tbody");
  body.replaceChildren();

  a.slice(0,100).forEach(r=>satir(body,[
    zaman(r.zaman),f(r.gercek,2),f(r.tahmin,2),
    f(r.hata,2),r.seviye,r.sapma_yonu
  ]));

  if(!a.length) satir(body,[
    "Seçili dönemde sapma yok.","","","","",""
  ]);
}

function guncelle() {
  modelGoster();
  shapGoster();

  const gecerli = Boolean(aralikGecerli());

  ["tahmin-grafik", "hata-grafik",
   "esik-grafik", "anomali-grafik"].forEach(id=>{
    $(id).parentElement.hidden = !gecerli;
  });

  $("anomali-adet").hidden = !gecerli;
  $("anomali-tablo").closest(".tablo-kap").hidden = !gecerli;

  ["bas", "son"].forEach(id=>{
    $(id).setAttribute("aria-invalid", String(!gecerli));
  });

  if(!gecerli) {
    const mesaj = "Geçerli bir tarih aralığı seçin (Kasım–Aralık 2024).";
    $("durum").textContent = mesaj;
    $("tahmin-bilgi").textContent = mesaj;
    $("anomali-bilgi").textContent = mesaj;
    return;
  }

  $("durum").textContent="";
  tahminGoster();
  anomaliGoster();
}

async function baslat() {
  try {
    const res=await fetch("veri.json");
    if(!res.ok) throw new Error("Veri erişim hatası");

    D=await res.json();

    Chart.defaults.font.family="Figtree, Segoe UI, sans-serif";
    Chart.defaults.color="#59617a";

    const ana=D.performans.find(r=>r.model==="LightGBM");

    $("ana-mae").textContent=f(ana.mae,2);
    $("ana-r2").textContent=f(ana.r2,4);
    $("iyilesme").textContent="%"+f(ana.b4_mae_iyilesme_yuzde,2);

    secenek("model",
      D.performans.map(r=>[r.model,ad(r.model)]),
      "LightGBM"
    );

    const ks=Object.keys(D.profiller).sort(
      (a,b)=>a.localeCompare(b,"tr")
    );

    secenek("kopru",ks.map(k=>[k,k]),"Haliç Köprüsü");



    ["model","kopru","bas","son","seviye"].forEach(id=>
      $(id).addEventListener("change",guncelle)
    );

    $("icerik").hidden=false;
    guncelle();

  } catch(e) {
    console.error(e);
    $("durum").textContent="Panel yüklenemedi: "+e.message;
  }
}

baslat();
