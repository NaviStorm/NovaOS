"use strict";
(() => {
  const destination = document.documentElement.lang === "fr" ? "catalogue.fr.html" : "catalogue.en.html";
  const requested = new URLSearchParams(location.hash.slice(1)).get("id");
  if (!location.hash || requested && /^(?:apple\.usr|clang|gir|khr|ms\.cli|linux\.(?:uapi|syscall)|glibc\.abi|posix\.page|qt\.(?:moc|qml))\.[0-9a-f]{32}$/.test(requested)) {
    location.replace(destination + location.hash);
    return;
  }
  const {profiles, entries} = window.NOVA_INDEX;
  const {labels, groups, lang} = window.NOVA_UI;
  const localized = value => Array.isArray(value) ? value[lang === "fr" ? 0 : 1] : value;
  const keyOf = value => Array.isArray(value) ? value[1] : value;
  const $ = id => document.getElementById(id);
  const element = (tag, text) => {
    const item = document.createElement(tag);
    if (text !== undefined) item.textContent = text;
    return item;
  };
  const url = params => "#" + params.toString();
  const link = (text, href) => {
    const a = element("a", text);
    a.href = href;
    return a;
  };
  const normal = s => s.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
  const alphabet = name => /^[a-z]/i.test(normal(name)) ? normal(name)[0].toUpperCase() : "#";
  const searchKeys = ["system", "component", "module", "domain", "version"];
  const byId = new Map(entries.map(entry => [entry[0], entry]));
  const cache = window.NOVA_DATA = Object.create(null);
  const pending = new Map();
  const pageSize = 48;
  const sorted = entries.slice().sort((a, b) => a[1].localeCompare(b[1], lang) || a[0].localeCompare(b[0], lang));
  const names = new Map(entries.map(([id, name]) => [id, normal(id + " " + name)]));
  let serial = 0;

  function getShard(key) {
    if (cache[key]) return Promise.resolve(cache[key]);
    if (!pending.has(key)) {
      const task = new Promise((resolve, reject) => {
        const script = element("script");
        script.src = "data/" + key + ".js";
        script.onload = () => cache[key] ? resolve(cache[key]) : reject(Error(key));
        script.onerror = () => reject(Error(key));
        document.head.append(script);
      }).finally(() => pending.delete(key));
      pending.set(key, task);
    }
    return pending.get(key);
  }
  function backParams(params) {
    const result = new URLSearchParams(params);
    result.delete("id");
    result.delete("obs");
    return result;
  }
  function goto(params, replace = false) {
    if (replace) {
      history.replaceState(null, "", url(params));
      render();
    } else if (location.hash !== url(params)) {
      location.hash = params.toString();
    }
  }
  function entryLink(id, params, obs) {
    const p = backParams(params);
    p.set("id", id);
    if (obs > 0) p.set("obs", String(obs));
    return url(p);
  }
  function fillFilters() {
    searchKeys.forEach((key, i) => {
      const values = new Map(profiles.map(p => [keyOf(p[i]), localized(p[i])]));
      for (const [value, label] of [...values].sort((a,b) => a[1].localeCompare(b[1],lang))) {
        $(key).add(new Option(label, value));
      }
      $(key).addEventListener("change", () => {
        const params = backParams(new URLSearchParams(location.hash.slice(1)));
        if ($(key).value) params.set(key, $(key).value);
        else params.delete(key);
        params.delete("page");
        goto(params);
      });
    });
    $("q").addEventListener("input", () => {
      const params = backParams(new URLSearchParams(location.hash.slice(1)));
      if ($("q").value) params.set("q", $("q").value);
      else params.delete("q");
      params.delete("page");
      goto(params, true);
    });
    $("reset").onclick = () => goto(new URLSearchParams(), true);
  }
  function listing(params) {
    $("q").value = params.get("q") || "";
    const query = normal($("q").value.trim());
    const filters = searchKeys.map(key => {
      const value = params.get(key) || "";
      $(key).value = value;
      return value;
    });
    const letter = params.get("letter") || "";
    const letters = [...new Set(sorted.map(entry => alphabet(entry[1])))].sort();
    $("letters").replaceChildren(...["", ...letters].map(value => {
      const p = new URLSearchParams(params);
      if (value) p.set("letter", value);
      else p.delete("letter");
      p.delete("page");
      const a = link(value || labels.all, url(p));
      a.className = "letter";
      if (value === letter) a.setAttribute("aria-current","true");
      return a;
    }));
    const allowed = new Set(profiles.flatMap((p, i) =>
      filters.every((v, j) => !v || keyOf(p[j]) === v) ? [i] : []));
    const hits = [];
    for (const entry of sorted) {
      const [id, name, , observations] = entry;
      if (letter && letter !== alphabet(name) || query && !names.get(id).includes(query)) continue;
      const obs = observations.findIndex(i => allowed.has(i));
      if (obs >= 0) hits.push([entry, obs]);
    }
    const pages = Math.max(1, Math.ceil(hits.length / pageSize));
    const page = Math.max(1, Math.min(Number.parseInt(params.get("page"),10) || 1, pages));
    $("count").textContent = hits.length.toLocaleString(lang) + " " + labels.indexed;
    $("position").textContent = labels.page + " " + page + " " + labels.of + " " + pages;
    $("none").hidden = hits.length !== 0;
    $("results").replaceChildren(...hits.slice((page - 1)*pageSize,page*pageSize).map(([entry, obs]) => {
      const [id, name, , profileIds] = entry;
      const li = element("li");
      const p = profiles[profileIds[obs]];
      li.append(link(name, entryLink(id, params, obs)), element("small", localized(p[0]) + " · " + id));
      return li;
    }));
    for (const [key, step] of [["previous",-1],["next",1]]) {
      $(key).disabled = page + step < 1 || page + step > pages;
      $(key).onclick = () => {
        const p = new URLSearchParams(params);
        p.set("page",String(page + step));
        goto(p);
        $("count").focus();
      };
    }
  }
  function field(target, key, value, params) {
    const text = localized(value);
    target.append(element("dt", labels[key]));
    const dd = element("dd");
    if (key === "reference" && /^https:\/\//.test(text)) dd.append(link(text,text));
    else if (key === "example_source" && text.startsWith("exemples/")) dd.append(link(text,text));
    else if (key === "replacement" || key === "native_ids") {
      for (const id of text.split(/\s+/)) {
        dd.append(byId.has(id) ? link(id, entryLink(id,params)) : document.createTextNode(id), " ");
      }
    } else if (["example","declaration","notation"].includes(key)) {
      dd.append(element("pre",text));
    } else dd.textContent = text;
    target.append(dd);
  }
  function displayCard(card, id, params) {
    $("detailName").textContent = card.name;
    $("identifier").textContent = id;
    document.title = card.name + " · " + labels.title;
    const pick = $("observation");
    pick.replaceChildren(...card.rows.map((r,i) => new Option(
      [r.edition_axis, r.edition, r.module, r.architecture].filter(Boolean).join(" · "),String(i))));
    const selected = Math.max(0,Math.min(Number.parseInt(params.get("obs"),10) || 0,card.rows.length-1));
    pick.value = String(selected);
    pick.onchange = () => {
      params.set("obs",pick.value);
      goto(params);
    };
    const view = card.rows[selected];
    const content = $("fields");
    content.replaceChildren();
    for (const [section, keys] of Object.entries(groups)) {
      const dl = element("dl");
      const missing = [];
      for (const k of keys) {
        if (view[k]) field(dl,k,view[k],params);
        else if (k !== "notation" && !["symbol","example_source","since","authority","hardware","memory","ownership","concurrency","execution","performance","deprecation","behavior_digest"].includes(k)) missing.push(labels[k]);
      }
      content.append(element("h2",labels[section]),dl);
      if (missing.length) {
        const p = element("p",labels.unknown + " — " + missing.join(" · "));
        p.className = "muted";
        content.append(p);
      }
    }
    const milestones = new Map();
    const versionKeys = ["introduced","first_available","stabilized","deprecated","deprecated_date","removal_planned","removed","replacement"];
    card.rows.forEach((r, i) => {
      for (const k of versionKeys) {
        if (!r[k]) continue;
        const fact = [r.lifecycle_axis, labels[k], r[k]].join(" · ");
        if (!milestones.has(fact)) milestones.set(fact, i);
      }
    });
    if (milestones.size) {
      content.append(element("h2",labels.milestones));
      const list = element("ul");
      for (const [fact, i] of milestones) {
        const target = new URLSearchParams(params);
        target.set("obs",String(i));
        const line = element("li");
        line.append(link(fact,url(target)));
        list.append(line);
      }
      content.append(list);
    }
    content.append(element("h2",labels.events));
    for (const event of card.events) {
      const parts = [event.axis,event.edition,event.version,event.date,event[lang]];
      for (const k of ["deprecated","deprecated_date","removal_planned","removed","replacement"]) {
        if (event[k]) parts.push(labels[k] + " · " + event[k]);
      }
      content.append(element("p",parts.filter(Boolean).join(" · ")));
      if (/^https:\/\//.test(event.reference)) content.append(link(event.reference,event.reference));
    }
    if (!card.events.length) content.append(element("p",labels.noneEvents));
  }
  async function render() {
    const ticket = ++serial;
    const params = new URLSearchParams(location.hash.slice(1));
    const id = params.get("id");
    $("language").href = (lang === "fr" ? "index.en.html" : "index.html") + url(params);
    $("listing").hidden = !!id;
    $("detail").hidden = !id;
    if (!id) {
      document.title = labels.title + " · NovaOS";
      listing(params);
      return;
    }
    $("back").href = url(backParams(params));
    $("detailName").textContent = id;
    $("identifier").textContent = "";
    $("observation").replaceChildren();
    $("fields").textContent = labels.loading;
    const entry = byId.get(id);
    if (!entry) { $("fields").textContent = labels.absent; return; }
    try {
      const items = await getShard(entry[2]);
      if (ticket === serial) displayCard(items[id], id, params);
    } catch (e) {
      if (ticket === serial) $("fields").textContent = labels.unreadable;
    }
  }
  window.addEventListener("hashchange", render);
  fillFilters();
  render();
})();
