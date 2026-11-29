"use strict";
(() => {
  const meta = window.NOVA_CORPUS;
  const fr = document.documentElement.lang === "fr";
  const say = (a, b) => fr ? a : b;
  const $ = id => document.getElementById(id);
  const legacy = fr ? "index.html" : "index.en.html";
  const params = () => {
    const p = new URLSearchParams(location.hash.slice(1));
    if (p.has("version") && !p.has("edition")) p.set("edition", p.get("version"));
    p.delete("version");
    p.delete("reference");
    if (p.has("domain")) p.set("domain", domain(p.get("domain")));
    return p;
  };
  const normalize = s => s.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
  const alpha = s => /^[a-z]/.test(normalize(s)) ? normalize(s)[0].toUpperCase() : "#";
  const facets = ["provider","module","edition","arch","domain","system","component"];
  const domain = value => meta.domainLabels[value]?.[1] || value;
  const systems = {
    "Apple macOS":"macOS", "Apple C/Objective-C":"macOS", Microsoft:"Windows",
    Linux:"Linux", "Linux UAPI":"Linux", "GNU C headers":"GNU/Linux", "GNU glibc":"GNU/Linux",
    musl:"Linux", "POSIX man-pages":"POSIX", "POSIX Issue 8":"POSIX", Khronos:"Cross-platform",
    Qt:"Cross-platform", "Qt meta-object":"Cross-platform", "Qt QML":"Cross-platform",
    "GObject Introspection":"Cross-platform", SQLite:"Cross-platform", libuv:"Cross-platform",
    OpenSSL:"Cross-platform"
  };
  const filterProfiles = meta.profiles.map(([provider, module, edition, arch, d, , , component], i) =>
    [provider, module, edition, arch, domain(d), i >= meta.legacyStart ? provider : systems[provider] || "", component || module]);
  const pageSize = 48;
  const cache = new Map();
  const pending = new Map();
  const payloads = new Map();
  let serial = 0;
  window.NovaPacked = (key, data) => { if (pending.has(key)) payloads.set(key, data); };
  function load(key) {
    if (cache.has(key)) return Promise.resolve(cache.get(key));
    if (pending.has(key)) return pending.get(key);
    if (!/^(s\d+|d[\da-f]{2})$/.test(key)) throw Error("Index");
    const script = document.createElement("script");
    const promise = new Promise((resolve,reject) => {
      script.onload = async () => {
        try {
          const encoded=payloads.get(key);
          let bytes;
          if (typeof Uint8Array.fromBase64 === "function") bytes=Uint8Array.fromBase64(encoded);
          else {
            const binary=atob(encoded);
            bytes=new Uint8Array(binary.length);
            for (let i=0;i<binary.length;i++) bytes[i]=binary.charCodeAt(i);
          }
          const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
          const data = await new Response(stream).json();
          if (cache.size >= 5) cache.delete(cache.keys().next().value);
          cache.set(key,data);
          resolve(data);
        } catch(e) { reject(e); }
      };
      script.onerror = () => reject(Error(key));
    }).finally(() => { script.remove(); pending.delete(key); payloads.delete(key); });
    pending.set(key,promise);
    script.src = "integral/"+key+".js";
    document.head.append(script);
    return promise;
  }
  function option(value, label=value) { return new Option(label,value); }
  function populate(p) {
    const selected = facets.map(k=>p.get(k)||"");
    facets.forEach((k,i) => {
      const possible = filterProfiles.filter(row =>
        (k === "provider" || !selected[0] || row[0] === selected[0]) &&
        (k === "system" || !selected[5] || row[5] === selected[5]));
      const values = [...new Set([...possible.map(row=>row[i]), selected[i]].filter(Boolean))].sort();
      $(k).replaceChildren(option("",say("Tous","All")),...values.map(v=>option(v,k==="domain" ? (meta.domainLabels[v]?.[fr?0:1]||v) : v)));
      $(k).value=selected[i];
    });
    $("letter").replaceChildren(option("",say("Toutes","All")),...["#",..."ABCDEFGHIJKLMNOPQRSTUVWXYZ"].map(v=>option(v)));
    $("letter").value=p.get("letter")||"";
    $("q").value=p.get("q")||"";
  }
  function formParams() {
    const p=new URLSearchParams();
    for (const k of ["q",...facets,"letter"]) if ($(k).value.trim()) p.set(k,$(k).value.trim());
    return p;
  }
  function href(p) { return "#"+p.toString(); }
  function anchor(label, url) {
    const a=document.createElement("a"); a.textContent=label; a.href=url; return a;
  }
  function showValue(label, value) {
    if (value === undefined || value === "" || value === null) return;
    const dt=document.createElement("dt"), dd=document.createElement("dd");
    dt.textContent=label;
    if (value instanceof Node) dd.append(value);
    else dd.textContent=typeof value==="string" ? value : JSON.stringify(value);
    $("facts").append(dt,dd);
  }
  const labels = {
    parameters:["Paramètres","Parameters"], returns:["Retour","Return"], errors:["Erreurs","Errors"], success:["Succès","Success"],
    introduced:["Introduction","Introduced"], deprecated:["Dépréciation","Deprecated"], removed:["Suppression","Removed"],
    replacement:["Remplacement déclaré","Declared replacement"], availability:["Conditions de disponibilité","Availability conditions"],
    variants:["Variantes déclarées","Declared variants"], versions:["Versions de l’ABI","ABI versions"], value:["Valeur","Value"],
    usr:["Identifiant du compilateur","Compiler identifier"], header:["En-tête","Header"], access:["Visibilité","Visibility"],
    conditions:["Conditions source","Source conditions"], base_type:["Type de base","Base type"], symbol:["Symbole","Symbol"],
    source_entry:["Entrée source","Source entry"], signature_status:["État de la signature","Signature status"],
    architectures:["Architectures déclarées","Declared architectures"], throws:["Erreurs déclarées","Declared errors"],
    read:["Accesseur de lecture","Read accessor"], write:["Accesseur d’écriture","Write accessor"],
    notify:["Signal de notification","Notification signal"], ctype:["Type C","C type"], entry_points:["Points d’entrée déclarés","Declared entry points"],
    platform_requirements:["Plateformes déclarées","Declared platforms"], arch:["Architecture","Architecture"], number:["Numéro","Number"],
    isUnconditionallyUnavailable:["Indisponibilité déclarée","Unconditionally unavailable"],
    isUnconditionallyDeprecated:["Dépréciation inconditionnelle","Unconditionally deprecated"],
    obsoleted:["Obsolescence déclarée","Declared obsolescence"], alias:["Alias","Alias"], deprecated_flag:["Dépréciation déclarée","Deprecation flag"]
  };
  function related(id,name,profile) {
    const provider=profile[0], mod=profile[1];
    if (provider==="Khronos" && ["Vulkan","OpenCL"].includes(mod)) return mod.toLowerCase()+"."+name;
    if (provider==="POSIX man-pages" && mod==="functions") return "posix."+name;
    if (provider==="GNU glibc" && mod==="libc") return "glibc."+name;
    if (provider==="Microsoft") return "win."+(name.startsWith("Apis.") ? name.slice(5) : name);
    if (provider==="Apple C/Objective-C") return "mac."+name;
    if (provider==="Qt") return "qt."+name.replaceAll(".","::");
    return "";
  }
  async function detail(id,p,ticket) {
    const hash=id.split(".").pop();
    if (!/^[0-9a-f]{32}$/.test(hash)) throw Error(say("Identifiant inconnu","Unknown identifier"));
    const item=(await load("d"+hash.slice(0,2)))[id];
    if (ticket!==serial) return;
    if (!item) throw Error(say("Identifiant inconnu","Unknown identifier"));
    const list=item.flatMap((r,i)=>r[0].map(j=>[i,j]));
    const preferred=p.has("profile") ? list.findIndex(([,j])=>j===Number(p.get("profile"))) : 0;
    const requested=p.has("obs") ? Number(p.get("obs")) : preferred;
    const index=Number.isInteger(requested)&&requested>=0&&requested<list.length?requested:0;
    $("observation").replaceChildren(...list.map(([i,j],n)=>option(String(n),meta.profiles[j].slice(0,4).join(" · "))));
    $("observation").value=String(index);
    $("observation").onchange=()=>{p.set("obs",$("observation").value);location.hash=p.toString();};
    const [i,j]=list[index], [,name,kind,decl,facts]=item[i], profile=meta.profiles[j];
    $("name").textContent=name; $("ident").textContent=id; $("facts").replaceChildren();
    const enriched=["c.func","method"].includes(kind) && meta.enrichments[profile[0]]?.[name];
    if (enriched) {
      showValue("Description",enriched[fr?"fr":"en"]);
      showValue(say("Exemple","Example"),enriched.example);
      showValue(say("Contrat documenté","Documented contract"),anchor(enriched.reference,enriched.reference));
    }
    showValue(say("Nature","Kind"),kind);
    showValue(say("Déclaration","Declaration"),decl||say("Non renseignée","Not recorded"));
    for (const [k,v] of Object.entries(facts)) if(k!=="documentation") showValue(labels[k]?.[fr?0:1]||k,v);
    if (facts.documentation?.startsWith("https://learn.microsoft.com/")) {
      showValue(say("Documentation du symbole","Symbol documentation"),anchor(facts.documentation,facts.documentation));
    }
    showValue(say("Référence","Reference"),anchor(profile[5],profile[5]));
    showValue("SHA-256",profile[6]);
    showValue(say("Compatibilité NovaOS","NovaOS compatibility"),say("Adaptation non qualifiée pour cette observation.","Adapter not qualified for this observation."));
    const candidate=related(id,name,profile);
    const match=meta.mappings[candidate];
    if (match) {
      showValue(say("Correspondance examinée","Reviewed mapping"),match[fr?2:3]);
      if (match[1]!=="-") {
        const native=document.createElement("span");
        for (const x of match[1].split(" ")) native.append(anchor(x,legacy+"#"+new URLSearchParams({id:"nova."+x}))," ");
        showValue(say("Contrats natifs concernés","Related native contracts"),native);
      }
    }
    if (candidate && meta.reviewed.includes(candidate)) showValue(say("Fiche historique associée","Related historical entry"),anchor(candidate,legacy+"#"+new URLSearchParams({id:candidate})));
    showValue(say("Informations manquantes","Missing information"),say(
      "Les contrats, dates, remplacements, correspondances natives et exemples sans preuve restent indéterminés.",
      "Contracts, dates, replacements, native mappings and examples without evidence remain unknown."));
    const back=new URLSearchParams(p);back.delete("id");back.delete("obs");back.delete("profile");$("back").href=href(back);
  }
  async function listing(p,ticket) {
    populate(p);
    const query=normalize((p.get("q")||"").trim()), letter=p.get("letter")||"";
    const filter=facets.map(k=>p.get(k)||"");
    const allow=new Set(filterProfiles.flatMap((v,i)=>filter.every((f,j)=>!f||v[j]===f)?[i]:[]));
    const page=Math.max(1,Number.parseInt(p.get("page"),10)||1), start=(page-1)*pageSize;
    const fast=!query&&!letter&&filter.every(f=>!f);
    let hits=0;
    const selected=[];
    $("results").replaceChildren(); $("count").textContent=say("Recherche…","Searching…");
    $("prev").disabled=$("next").disabled=true;
    for (const [key,size,first,last,used] of meta.search) {
      if (fast && (hits+size<=start || hits>=start+pageSize)) {hits+=size;continue;}
      if (!used.some(i=>allow.has(i))) continue;
      if (letter && meta.searchLetters && !meta.searchLetters[key].includes(letter)) continue;
      const rows=await load(key);
      if (ticket!==serial) return;
      for (const [name,id,ps,kind] of rows) {
        if (query&&!normalize(name+" "+id).includes(query) || letter&&alpha(name)!==letter) continue;
        const profile=ps.find(i=>allow.has(i));
        if (profile===undefined) continue;
        if (hits>=start && selected.length<pageSize) selected.push([name,id,profile,kind]);
        hits++;
      }
    }
    if (ticket!==serial) return;
    $("count").textContent=hits.toLocaleString(fr?"fr":"en")+" "+say("identifiants","identifiers");
    $("results").replaceChildren(...selected.map(([name,id,j,kind])=>{
      const li=document.createElement("li"), target=new URLSearchParams(p);
      target.set("id",id);
      target.set("profile",String(j));
      const old=j>=meta.legacyStart;
      li.dataset.kind=kind;
      li.append(anchor(name,href(target)),document.createTextNode(" · "+meta.profiles[j].slice(0,2).join(" · ")+(old?"":" · "+kind)));return li;
    }));
    const pages=Math.max(1,Math.ceil(hits/pageSize));
    $("pos").textContent=page+" / "+pages;
    for (const [k,delta] of [["prev",-1],["next",1]]) {
      $(k).disabled=page+delta<1||page+delta>pages;
      $(k).onclick=()=>{p.set("page",String(page+delta));location.hash=p.toString();};
    }
  }
  async function render() {
    const p=params(), ticket=++serial, id=p.get("id");
    $("language").href=(fr?"index.en.html":"index.html")+href(p);
    document.title=say("Catalogue des API","API catalogue")+" · NovaOS";
    const back=new URLSearchParams(p);
    for (const key of ["id","obs","profile"]) back.delete(key);
    $("back").href=href(back);
    $("fields").replaceChildren();
    $("ident").textContent=id||"";
    $("error").textContent="";$("name").textContent="";$("facts").replaceChildren();$("observation").replaceChildren();$("browse").hidden=!!id;$("detail").hidden=!id;
    try {
      if (id && window.NovaReference.has(id)) {
        await window.NovaReference.show(id,p,()=>ticket===serial);
        return;
      }
      if (typeof DecompressionStream!=="function") throw Error(say("Ce navigateur doit prendre en charge DecompressionStream (gzip).","This browser must support DecompressionStream (gzip)."));
      if (id) await detail(id,p,ticket); else await listing(p,ticket);
    } catch(e) { if(ticket===serial) $("error").textContent=say("Lecture impossible · ","Unable to read · ")+e.message; }
  }
  function search(p) {
    if (location.hash === href(p) || !p.size && !location.hash) render();
    else location.hash = p.toString();
  }
  $("searchForm").onsubmit = e => { e.preventDefault(); search(formParams()); };
  $("searchForm").onchange = e => {
    if (e.target.tagName === "SELECT") search(formParams());
  };
  $("reset").onclick = () => search(new URLSearchParams());
  window.addEventListener("hashchange",render);render();
})();
