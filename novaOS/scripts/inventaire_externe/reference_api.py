"""Construire ou contrôler la référence HTML et les manuels natifs hors ligne."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import re
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from collecte import BASE, ROOT
from reference_labels import GROUPS, TEXT
from reference_model import catalogue, released_examples, translated

OUT = BASE.parent / "reference"
LANGS = ("fr", "en")
OPTIONAL = {"notation", "symbol", "example_source", "since", "authority", "hardware", "memory", "ownership", "concurrency",
            "execution", "performance", "deprecation", "behavior_digest"}


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def page_name(lang):
    return "index.html" if lang == "fr" else "index.en.html"


def page(lang, totals):
    t = {k:escape(translated(v, lang)) for k,v in TEXT.items()}
    other = "English" if lang == "fr" else "Français"
    complete = "Rechercher dans le catalogue intégral des SDK, standards et API NovaOS" if lang == "fr" else "Search the complete catalogue of SDKs, standards and NovaOS APIs"
    filters = "".join(f'<label>{t[key]}<select id="{key}"><option value="">{t["all"]}</option></select></label>'
                      for key in ("system", "component", "module", "domain", "version"))
    count = " · ".join(f'{n:,} {t[k]}'.replace(",", " " if lang == "fr" else ",")
                       for n,k in zip(totals, ("indexed","native","observations")))
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' file:; style-src 'self' file:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>{t["title"]} · NovaOS</title><link rel="stylesheet" href="style.css">
<script defer src="data/ui.{lang}.js"></script><script defer src="data/index.js"></script><script defer src="interface.js"></script></head>
<body><header><strong>NovaOS / {t["local"]}</strong><nav><a id="language" hreflang="{'en' if lang=='fr' else 'fr'}" href="{page_name('en' if lang=='fr' else 'fr')}">{other}</a></nav></header>
<main><noscript>{t["noscript"]}</noscript><section id="listing"><h1>{t["title"]}</h1><p>{count}</p>
<p><a href="catalogue.{lang}.html">{complete}</a></p><p class="muted">{t["guide"]}</p><label>{t["search"]}<input id="q" type="search" autocomplete="off"></label>
<div class="filters">{filters}</div><button id="reset" type="button">{t["reset"]}</button>
<h2>{t["alphabet"]}</h2><nav id="letters" aria-label="{t["alphabet"]}"></nav>
<h2 id="count" tabindex="-1" aria-live="polite">{t["results"]}</h2><p id="none" hidden>{t["empty"]}</p><ul id="results"></ul>
<nav class="pager" aria-label="{t["page"]}"><button id="previous" type="button">{t["previous"]}</button><span id="position"></span><button id="next" type="button">{t["next"]}</button></nav>
</section><section id="detail" hidden><a id="back" href="#">{t["back"]}</a><h1 id="detailName"></h1><p class="identifier" id="identifier"></p>
<label>{t["records"]}<select id="observation"></select></label><div id="fields"></div></section></main>
<footer><a href="manuel.{lang}.md">{t["manual"]}</a><a href="sources.{lang}.html">{t["licences"]}</a><small>{t["sourceText"]}</small></footer></body></html>
"""


def provenance(lang, licences, sdk_ref):
    t = lambda key: translated(TEXT[key], lang)
    # Preserve original upstream notices. Rebase the catalogue attribution document's
    # relative links into this standalone directory when rendering its link list.
    raw = (BASE / "licences/README.md").read_text()
    rows = []
    for line in raw.splitlines():
        if not line.startswith("| ") or " / " not in line:
            continue
        cells = line.strip("|").split("|", 1)
        if len(cells) != 2 or cells[0].strip() == "Source":
            continue
        name, body = cells[0].strip(), cells[1].strip()
        fr, en = body.split(" / ",1)
        prose = (fr if lang=="fr" else en).split(" [",1)[0]
        links = []
        for label, href in re.findall(r"\[([^\]]+)\]\(([^)]+)\)",body):
            if href in licences:
                href = "licences/" + href
            elif href.startswith("../"):
                # The pinned manifest is already an official reference of the released SDK.
                if href.endswith("/novaos-0.20.0-sdk.json"):
                    href = sdk_ref
                else:
                    raise ValueError("référence de licence inconnue " + href)
            if href:
                links.append(f'<a href="{escape(href,quote=True)}">{escape(label)}</a>')
        rows.append("<h2>"+escape(name)+"</h2><p>"+escape(prose)+"</p><p>"+" · ".join(links)+"</p>")
    notices = "".join(f'<li><a href="licences/{escape(n)}">{escape(n)}</a></li>' for n in sorted(licences))
    return (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{t("licences")} · NovaOS</title><link rel="stylesheet" href="style.css"><main>'
            f'<a href="{page_name(lang)}">{t("back")}</a><h1>{t("licences")}</h1><ul>{notices}</ul>'
            + "".join(rows) + "</main></html>\n")


def code(value):
    longest = max((len(x) for x in re.findall(r"\x60+",value)), default=0)
    fence = "\x60" * max(3, longest + 1)
    return "\n" + fence + "\n" + value + "\n" + fence + "\n"


def inline(value):
    return escape(str(value)).replace("\\", "\\\\").replace("*", "\\*").replace("_", "\\_").replace("[","\\[").replace("]","\\]").replace("\x60","\\\x60")


def manual(cards, lang):
    t = lambda key: translated(TEXT[key], lang)
    native = sorted(((i,c) for i,c in cards.items() if c["native"]),key=lambda item:(item[1]["name"].casefold(),item[0]))
    lines = ["# " + t("manual"), "", f'{len(native)} {t("indexed")}. {t("sourceText")}', "",
             f'[{t("back")}]({page_name(lang)})', "", "## " + t("alphabet"), ""]
    for ident, card in native:
        anchor = "ref-" + hashlib.sha256(ident.encode()).hexdigest()[:20]
        lines.append(f'- [{inline(card["name"])}](#{anchor}) · {inline(ident)}')
    for ident, card in native:
        anchor = "ref-" + hashlib.sha256(ident.encode()).hexdigest()[:20]
        lines += ["", f'<a id="{anchor}"></a>', "", "## " + inline(card["name"]), "",
                  f'{t("id")} · [{inline(ident)}]({page_name(lang)}#{urlencode({"id":ident})})', ""]
        for row in card["rows"]:
            title = " · ".join(row[k] for k in ("edition_axis","edition","module","architecture") if row.get(k))
            lines += ["### "+ inline(title), ""]
            for keys in GROUPS.values():
                missing = []
                for k in keys:
                    value = translated(row.get(k), lang)
                    if not value:
                        if k not in OPTIONAL:
                            missing.append(t(k))
                        continue
                    if k == "reference":
                        value = "<" + value.replace(">", "%3E") + ">"
                    elif k in ("declaration","notation","example") or "\n" in value:
                        lines.extend([f'- **{t(k)}**', ""])
                        lines.extend("  " + line if line else "" for line in code(value).strip("\n").splitlines())
                        continue
                    elif k == "example_source":
                        value = f"[{inline(value)}]({value})"
                    elif k in ("replacement","native_ids"):
                        value = " ".join(f'[{inline(x)}]({page_name(lang)}#{urlencode({"id":x})})'
                                         if x in cards else inline(x) for x in value.split())
                    else:
                        value = inline(value)
                    lines += [f'- **{t(k)}** · {value}'.rstrip()]
                if missing:
                    lines.append("- " + t("unknown") + " — " + ", ".join(missing) + ".")
                lines.append("")
        for e in card["events"]:
            lines += [t("events") + " · " + " · ".join(inline(str(v)) for v in
                      (e.get("axis"),e.get("edition"),e.get("date"),e.get(lang),e.get("deprecated"),
                       e.get("deprecated_date"),e.get("removal_planned"),e.get("removed"),e.get("replacement")) if v),
                      "", e["reference"], ""]
    return "\n".join(lines).rstrip() + "\n"


def shard(key):
    return hashlib.sha256(key.encode()).hexdigest()[:2]


def assignment(name, value):
    return f"{name}={encode(value)};\n"


def outputs(cards):
    totals = (len(cards), sum(c["native"] for c in cards.values()), sum(len(c["rows"]) for c in cards.values()))
    # Stable shards and stable entry URLs when the catalogue grows.
    buckets = defaultdict(dict)
    entries, profiles, indexes = [], [], {}
    for ident, card in sorted(cards.items()):
        key = shard(ident)
        buckets[key][ident] = card
        observations = []
        for r in card["rows"]:
            p = (r["platform"],r["component"],r["module"],r["domain"],r["edition_axis"]+" · "+r["edition"])
            if p not in indexes:
                indexes[p] = len(profiles)
                profiles.append(p)
            observations.append(indexes[p])
        entries.append([ident,card["name"],key,observations])
    yield "data/index.js", assignment("window.NOVA_INDEX",dict(profiles=profiles,entries=entries))
    for key, items in buckets.items():
        lines = [encode(i)+":"+encode(c) for i,c in items.items()]
        yield f"data/{key}.js", f'window.NOVA_DATA["{key}"]={{\n' + ",\n".join(lines) + "\n};\n"
    name, data, _ = released_examples()
    yield name, data
    licences = {p.name:p for p in (BASE/"licences").glob("*.txt")}
    licences["NovaOS-MIT.txt"] = ROOT/"novaOS/LICENSE"
    for name,path in licences.items():
        yield "licences/"+name, path.read_bytes()
    sdk_ref = next((r["reference"] for c in cards.values() for r in c["rows"] if r.get("library")=="nova-system"), "")
    for lang in LANGS:
        text = {k:translated(v,lang) for k,v in TEXT.items()}
        yield page_name(lang), page(lang,totals)
        yield f"data/ui.{lang}.js", assignment("window.NOVA_UI", dict(lang=lang,labels=text,groups=GROUPS))
        yield f"manuel.{lang}.md", manual(cards,lang)
        yield f"sources.{lang}.html", provenance(lang,licences,sdk_ref)
    for asset in ("style.css","interface.js"):
        yield asset,(OUT/asset).read_bytes()


def generate(out, verify=False):
    cards = catalogue()
    expected = set()
    for name, content in outputs(cards):
        path = out / name
        expected.add(name)
        data = content if isinstance(content,bytes) else content.encode()
        if verify:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"sortie à régénérer : {path}")
        elif not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
    for folder in ("data","licences"):
        stale = {p.relative_to(out).as_posix() for p in (out/folder).glob("*") if p.is_file()} - expected
        if stale:
            raise ValueError("fichiers obsolètes à examiner : " + ", ".join(sorted(stale)))
    print(f"{len(cards)} identifiants, {sum(c['native'] for c in cards.values())} natifs, "
          f"{sum(len(c['rows']) for c in cards.values())} observations, {len(expected)} fichiers")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("build","verify"))
    cli.add_argument("--out", type=Path, default=OUT)
    args = cli.parse_args()
    generate(args.out, args.action == "verify")
    subprocess.run([sys.executable,"-B",str(Path(__file__).parent/"integral/site.py"),args.action,
                    "--out",str(args.out),"--work",os.environ.get("NOVAOS_TMPDIR") or tempfile.gettempdir()],check=True)
