"use strict";

function secimKutusuKur(id, baslik) {
  const select = document.getElementById(id);
  if (!select) return;

  const eski = select.closest("label") || select;
  const alan = document.createElement("div");
  alan.className = "secim-kumesi";

  const etiket = document.createElement("span");
  etiket.className = "secim-baslik";
  etiket.textContent = baslik;

  const kutular = document.createElement("div");
  kutular.className = "secim-kutulari";
  kutular.setAttribute("role", "group");
  kutular.setAttribute("aria-label", baslik);

  alan.append(etiket, kutular);
  eski.before(alan);
  eski.classList.add("yerel-secim");

  function guncelle() {
    kutular.querySelectorAll("button").forEach(b => {
      b.setAttribute("aria-pressed",
        String(b.dataset.value === select.value));
    });
  }

  function olustur() {
    kutular.replaceChildren();

    Array.from(select.options).forEach(o => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "secim-kutu";
      b.textContent = o.textContent;
      b.dataset.value = o.value;

      b.addEventListener("click", () => {
        select.value = o.value;
        select.dispatchEvent(new Event("change", {bubbles:true}));
      });

      kutular.append(b);
    });

    guncelle();
  }

  select.addEventListener("change", guncelle);

  new MutationObserver(olustur).observe(select, {
    childList:true, subtree:true
  });

  olustur();
}

function sabitSecimler() {
  if (document.querySelector(".v2")) {
    secimKutusuKur("kopru", "Köprü seçimi");
    secimKutusuKur("gun-turu", "Gün türü");
    secimKutusuKur("profil", "Köprü seçimi");
  }

  if (document.querySelector(".v3")) {
    secimKutusuKur("model", "Model seçimi");
    secimKutusuKur("kopru", "Köprü seçimi");
    secimKutusuKur("seviye", "Tablo için anomali seviyesi");
  }
}

function aramaliSecimKur(id,baslik,ornek,hizliKodlar=[]) {
  const select=document.getElementById(id);
  if(!select) return;

  const eski=select.closest("label")||select;
  const alan=document.createElement("div");
  alan.className="secim-kumesi";

  const etiket=document.createElement("label");
  etiket.className="secim-baslik";
  etiket.htmlFor=id+"-arama";
  etiket.textContent=baslik;

  const input=document.createElement("input");
  input.id=id+"-arama";
  input.className="secim-arama";
  input.placeholder=ornek;
  input.autocomplete="off";

  const hizli=document.createElement("div");
  hizli.className="secim-kutulari";

  const oneriler=document.createElement("div");
  oneriler.className="secim-kutulari secim-oneriler";
  oneriler.hidden=true;

  alan.append(etiket,input,hizli,oneriler);
  eski.before(alan);
  eski.classList.add("yerel-secim");

  const norm=s=>String(s).normalize("NFD")
    .replace(/[\u0300-\u036f]/g,"").toLowerCase()
    .replace(/ı/g,"i");

  function buton(o,kisa=false) {
    const b=document.createElement("button");
    b.type="button";
    b.className="secim-kutu";
    b.textContent=kisa?o.textContent.split(" - ")[0]:o.textContent;
    if(id==="hat" && (/otobüs|metrobüs/i.test(o.textContent)
      || ["34","34A"].includes(o.textContent.split(" - ")[0]))) {
      b.classList.add("karayolu");
    }

    b.setAttribute("aria-pressed",String(o.value===select.value));

    b.addEventListener("click",()=>{
      select.value=o.value;
      input.value="";
      oneriler.hidden=true;
      select.dispatchEvent(new Event("change",{bubbles:true}));
    });

    return b;
  }

  function hizliGoster() {
    const tum=Array.from(select.options);
    let secilen=hizliKodlar.length?
      hizliKodlar.map(k=>tum.find(o=>
        norm(o.textContent.split(" - ")[0])===norm(k)
      )).filter(Boolean):tum.slice(0,5);

    const aktif=select.selectedOptions[0];
    if(aktif&&!secilen.includes(aktif)) secilen.unshift(aktif);

    hizli.replaceChildren(...secilen.map(o=>buton(o,id==="hat")));
  }

  function ara() {
    const q=norm(input.value.trim());
    const eslesen=Array.from(select.options).filter(o=>{
      let metin=o.textContent;
      if(id==="hat"&&typeof HATLAR!=="undefined"){
        const r=HATLAR.find(x=>x.value===o.value);
        if(r) metin+=" "+r.ad;
      }
      return norm(metin).includes(q);
    });

    oneriler.replaceChildren(
      ...eslesen.slice(0,20).map(o=>buton(o))
    );

    if(!eslesen.length||eslesen.length>20){
      const p=document.createElement("p");
      p.className="kucuk";
      p.textContent=eslesen.length?
        `${eslesen.length} sonuç. Aramanızı daraltabilirsiniz.`:
        "Eşleşen sonuç bulunamadı.";
      oneriler.append(p);
    }

    oneriler.hidden=false;
  }

  input.addEventListener("focus",ara);
  input.addEventListener("input",ara);

  input.addEventListener("keydown",e=>{
    if(e.key==="Escape") oneriler.hidden=true;
    if(e.key==="Enter"){
      const ilk=oneriler.querySelector("button");
      if(ilk&&!oneriler.hidden){
        e.preventDefault();
        ilk.click();
      }
    }
  });

  select.addEventListener("change",hizliGoster);
  new MutationObserver(hizliGoster).observe(select,{
    childList:true,subtree:true
  });

  hizliGoster();
}

sabitSecimler();

if(document.querySelector(".v2")){
  aramaliSecimKur("hat","Hat ara veya seç",
    "Hat kodu veya adı: M7, Marmaray...",
    ["M7","M2","MARMARAY","T1","34","34A"]);

  aramaliSecimKur("istasyon","İstasyon ara veya seç",
    "İstasyon adı veya hat kodu...");
}
