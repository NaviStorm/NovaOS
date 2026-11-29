"""Produce bilingual before/after reports and a machine-readable scope measurement."""
from collections import Counter
import csv
import json
from pathlib import Path
from corpus import BASE,write
from site_data import datasets

WEB=BASE.parent/"reference"
BASELINE="8692d831c578fd2678ff945166eecee065e5027a"
FAMILIES=[
 ("Apple",["mac"],["Apple macOS","Apple C/Objective-C"]),
 ("Microsoft",["win"],["Microsoft"]),("Linux",["linux"],["Linux","Linux UAPI"]),
 ("GNU glibc",["glibc"],["GNU glibc","GNU C headers"]),("musl",[],["musl"]),
 ("POSIX",["posix"],["POSIX man-pages","POSIX Issue 8"]),
 ("Khronos",["vulkan","opencl"],["Khronos"]),("Qt",["qt"],["Qt","Qt meta-object","Qt QML"]),
 ("GTK / GIR",[],["GObject Introspection"]),("SQLite / libuv / OpenSSL",[],["SQLite","libuv","OpenSSL"]),
 ("NovaOS",["nova"],[]),("Node.js / ONNX",["node","onnx"],[])]


def report():
    meta=json.loads((WEB/"integral/meta.js").read_text().split("=",1)[1][:-2])
    old=json.loads((WEB/"data/index.js").read_text().split("=",1)[1][:-2])
    ids=Counter(e[0].split(".")[0] for e in old["entries"])
    raw=list(datasets())
    groups=[]
    for name,oldkeys,newkeys in FAMILIES:
        before=sum(ids[k] for k in oldkeys)
        extra=sum(meta["stats"].get(k,[0,0])[0] for k in newkeys)
        obs=sum(meta["stats"].get(k,[0,0])[1] for k in newkeys)
        groups.append(dict(group=name,before=before,additional=extra,after=before+extra,observations=obs))
    if sum(r["after"] for r in groups)!=meta["total"]:
        raise ValueError("unclassified provider; review report taxonomy")
    cover=[]
    for path,d in raw:
        rows=d["modules"]
        header=d.get("header_coverage",{})
        cover.append(dict(source=path.stem,profiles=len(rows),observations=sum(m["unique"] for m in rows),
             retained_variants_or_repetitions=sum(m["repeated"] for m in rows),excluded_units=sum(sum(m["skipped"].values()) for m in rows),
             unavailable_or_excluded_modules=len(d.get("failures",{})),
             accepted_headers=sum(len(v.get("accepted",[])) for v in header.values()),
             rejected_headers=sum(len(v.get("failed",[]))+len(v.get("missing",[])) for v in header.values())))
    initial_obs=sum(len(e[3]) for e in old["entries"])
    result=dict(baseline=BASELINE,initial_ids=len(old["entries"]),historical_observations=initial_obs,
                final_ids=meta["total"],additional_observations=meta["observations"],total_observations=meta["observations"]+initial_obs,
                groups=groups,collections=cover,site_bytes=sum(p.stat().st_size for p in WEB.rglob("*") if p.is_file()))
    write(BASE/"integral/measurement.json",(json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    for lang in ("fr","en"):
        fr=lang=="fr"
        def t(a,b):return a if fr else b
        def n(x):return f"{x:,}".replace(","," " if fr else ",")
        title=t("Bilan de couverture du catalogue","Catalogue coverage report")
        lines=["# "+title,"",t("Base Git","Git baseline")+" `"+BASELINE+"`.","",
               f'**{n(result["initial_ids"])} → {n(result["final_ids"])} '+t("identifiants","identifiers")+"**. "+
               n(result["total_observations"])+" "+t("observations dont","observations including")+" "+
               n(initial_obs)+" "+t("observations historiques conservées.","preserved historical observations."),"",
               t("Le décompte porte sur les identifiants du catalogue. Plusieurs projections peuvent décrire la même opération.",
                 "Counts refer to catalogue identities. Several projections can describe the same operation."),"",
               t("| Famille | Avant | Ajouts distincts | Après | Nouvelles observations |","| Family | Before | Distinct additions | After | New observations |"),
               "|---|---:|---:|---:|---:|"]
        lines.extend("| "+r["group"]+" | "+" | ".join(n(r[k]) for k in ("before","additional","after","observations"))+" |" for r in groups)
        lines+=["","## "+t("Portée mesurée","Measured scope"),"",
          t("Les dénominateurs portent sur les entrées des sources verrouillées, les en-têtes effectivement proposés au compilateur et les projections disponibles dans chaque SDK. Les tableaux interactifs détaillent les variantes, les refus et les éditions. Un taux global pour toutes les API publiques des plateformes reste indéterminé.",
            "Denominators cover units in pinned inputs, headers submitted to the compiler and projections available in each SDK. Interactive tables detail variants, rejections and editions. No global all-platform public API coverage rate has been established."),"",
          t("| Collecte | Profils | Observations | En-têtes acceptés / refusés | Modules indisponibles ou exclus |","| Collection | Profiles | Observations | Headers accepted / rejected | Unavailable or excluded modules |"),
          "|---|---:|---:|---:|---:|"]
        lines+=["| "+r["source"]+" | "+n(r["profiles"])+" | "+n(r["observations"])+" | "+
                (n(r["accepted_headers"])+" / "+n(r["rejected_headers"]) if r["accepted_headers"]+r["rejected_headers"] else "—")+
                " | "+n(r["unavailable_or_excluded_modules"])+" |" for r in cover]
        lines+=["","## "+t("Lacunes","Remaining gaps"),"",
        t("- POSIX 2024 : les clauses, options, macros XBD et utilitaires XCU demandent un rapprochement avec une copie normative complète autorisée. Les pages bibliographiques historiques et les index ne démontrent pas la couverture de ces contrats.",
          "- POSIX 2024 clauses, options, XBD macros and XCU utilities require reconciliation with an authorized complete normative copy. Historical page names and indexes cannot establish contract coverage."),
        t("- Les projections Clang, Swift et CLI laissent ouvertes la disponibilité effective, la documentation indépendante de chaque symbole, les autres profils de compilation et les API publiées uniquement dans les manuels ou les en-têtes absents des métadonnées.",
          "- Clang, Swift and CLI projections leave runtime availability, independent documentation for each symbol, other compile configurations and manual-only or metadata-omitted APIs open."),
        t("- Qt couvre les en-têtes publics agrégés, les méta-objets rapprochés et les exports QML déclarés. Les comportements dynamiques dépourvus de métadonnées demandent une autre source. Les GIR couvrent les namespaces distribués dans les entrées. Les autres bibliothèques, SDK et versions restent à inventorier.",
          "- Qt covers public umbrella headers, reconciled meta-objects and declared QML exports. Dynamic behaviour without metadata requires additional sources. GIR coverage is confined to namespaces in the input distributions. Other libraries, SDKs and editions remain open."),
        t("- Les descriptions fonctionnelles, erreurs, exemples, dates et équivalents natifs sont affichés lorsqu’une source les justifie. Les adaptations NovaOS et les tests de conformité des bibliothèques demeurent distincts de cet inventaire.",
          "- Functional descriptions, errors, examples, dates and native equivalents are displayed where supported. NovaOS adapters and vendor library conformance testing remain separate from this inventory."),"",
        f'[HTML](../reference/catalogue.{lang}.html) · [{t("Couverture","Coverage")}](../reference/couverture.{lang}.html) · [JSON](integral/measurement.json) · [{t("Méthode","Method")}](inventaire-integral.{lang}.md)']
        write(BASE/("bilan-integral."+lang+".md"),("\n".join(lines)+"\n").encode())


if __name__=="__main__":
    report()
