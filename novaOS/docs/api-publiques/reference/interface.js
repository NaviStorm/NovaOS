"use strict";
(() => {
  const {entries} = window.NOVA_INDEX;
  const {labels, groups, lang} = window.NOVA_UI;
  const localized = value => Array.isArray(value) ? value[lang === "fr" ? 0 : 1] : value;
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
  const byId = new Map(entries.map(entry => [entry[0], entry]));
  const cache = window.NOVA_DATA = Object.create(null);
  const pending = new Map();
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
    result.delete("profile");
    return result;
  }
  function entryLink(id, params, obs) {
    const p = backParams(params);
    p.set("id", id);
    if (obs > 0) p.set("obs", String(obs));
    return url(p);
  }
  function field(target, key, value, params, registry) {
    const text = localized(value);
    target.append(element("dt", labels[key]));
    const dd = element("dd");
    if (key === "reference" && /^https:\/\//.test(text)) dd.append(link(text,text));
    else if (key === "example_source" && text.startsWith("exemples/")) dd.append(link(text,text));
    else if (key === "replacement" || key === "native_ids") {
      for (const id of text.split(/\s+/)) {
        const external = key === "native_ids" && Object.hasOwn(registry, id);
        if (external === byId.has(id)) throw Error("Invalid catalogue reference " + id);
        if (external) {
          const href = registry[id];
          if (!/^https:\/\/github\.com\/NaviStorm\/NovaOS\/blob\/[0-9a-f]{40}\/novaOS\/docs\/api-publiques\/registre\.csv#L[1-9][0-9]*$/.test(href))
            throw Error("Invalid registry source " + id);
          dd.append(link(id, href), " (" + labels.registry_only + ") ");
        } else {
          dd.append(link(id, entryLink(id,params)), " ");
        }
      }
    } else if (["example","declaration","notation"].includes(key)) {
      dd.append(element("pre",text));
    } else dd.textContent = text;
    target.append(dd);
  }
  function displayCard(card, id, params, preferred) {
    $("name").textContent = card.name;
    $("ident").textContent = id;
    document.title = card.name + " · " + labels.title;
    const pick = $("observation");
    pick.replaceChildren(...card.rows.map((r,i) => new Option(
      [r.edition_axis, r.edition, r.module, r.architecture].filter(Boolean).join(" · "),String(i))));
    const selected = Math.max(0,Math.min(params.has("obs") ? Number.parseInt(params.get("obs"),10) || 0 : preferred,card.rows.length-1));
    pick.value = String(selected);
    pick.onchange = () => {
      params.set("obs",pick.value);
      location.hash = params.toString();
    };
    const view = card.rows[selected];
    const content = $("fields");
    content.replaceChildren();
    for (const [section, keys] of Object.entries(groups)) {
      const dl = element("dl");
      const missing = [];
      for (const k of keys) {
        if (view[k]) field(dl,k,view[k],params,view.registry_links || {});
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
  window.NovaReference = {
    has: id => byId.has(id),
    async show(id, params, isCurrent) {
      const entry = byId.get(id);
      const items = await getShard(entry[2]);
      if (!isCurrent()) return;
      const preferred = params.has("profile")
        ? entry[3].indexOf(Number(params.get("profile")) - window.NOVA_CORPUS.legacyStart)
        : 0;
      displayCard(items[id], id, params, Math.max(preferred, 0));
    }
  };
})();
