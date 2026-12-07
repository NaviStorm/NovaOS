"""Bilingual coverage tables. A reconciled extraction unit is not a whole-platform denominator."""
from html import escape
from urllib.parse import urlencode


def page(lang,manifests,stats,legacy,total):
    fr=lang=="fr"
    def t(a,b):
        return a if fr else b
    title=t("Couverture du catalogue","Catalogue coverage")
    def table(head,rows):
        return "<table><thead><tr>"+"".join("<th>"+escape(x)+"</th>" for x in head)+"</tr></thead><tbody>"+"".join(
            "<tr>"+"".join("<td>"+str(x)+"</td>" for x in row)+"</tr>" for row in rows)+"</tbody></table>"
    summary=table([t("Fournisseur","Provider"),t("Identifiants distincts","Distinct identifiers"),t("Observations","Observations")],
                  ((escape(p),*v) for p,v in sorted(stats.items())))
    sections=[]
    for path,d in manifests:
        mods=[]
        for m in d["modules"]:
            query=urlencode({"provider":m["provider"],"module":m["module"],"edition":m["edition"],"arch":m["architecture"]})
            misses=sum(m["skipped"].values())
            mods.append((f'<a href="catalogue.{lang}.html#{escape(query,quote=True)}">{escape(m["module"])}</a>',
                escape(m["edition"]),escape(m["architecture"]),m["expected"],m["unique"],m["repeated"],
                escape(", ".join(k+"="+str(v) for k,v in m["skipped"].items())) or "0",
                ("%.2f%%"%(100*(m["expected"]-misses)/m["expected"])) if m["expected"] else "—"))
        component=path.stem
        coverage=d.get("header_coverage",{})
        aux=[]
        for group,c in coverage.items():
            accepted=c.get("accepted",[])
            failed=c.get("failed",{})
            missing=c.get("missing",[])
            aux.append((escape(group),len(accepted),len(failed)+len(missing),
                escape(", ".join(sorted(set(failed)|set(missing)))) or escape(c.get("status",""))))
        family=d.get("failures",{})
        rejected=", ".join(escape(k)+" ("+escape(v)+")" for k,v in sorted(family.items()))
        sections.append("<details><summary>"+escape(component)+" · "+str(len(mods))+" "+t("profils","profiles")+"</summary>"+
                (("<p>"+rejected+"</p>") if rejected else "")+
                (table([t("Groupe d’en-têtes","Header group"),t("Acceptés","Accepted"),t("Écarts","Gaps"),t("Détail","Detail")],aux) if aux else "")+
                table([t("Module","Module"),t("Édition","Edition"),t("Cible","Target"),t("Entrées du relevé","Snapshot units"),t("Identifiants","IDs"),
                       t("Doublons ou variantes","Duplicates or variants"),t("Écart classé","Classified gap"),t("Rapprochement","Reconciliation")],mods)+"</details>")
    desc=t("Le taux rapproche les unités du relevé défini par chaque collecteur. Les unités peuvent être des déclarations, des lignes ABI, des projections ou des entrées de table. La couverture de la totalité des API documentées d’un système demeure inconnue.",
           "The percentage reconciles the input units defined by each collector. Units can be declarations, ABI lines, projections or table entries. Coverage of all documented APIs on an operating system remains unknown.")
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · NovaOS</title><link rel="stylesheet" href="style.css"></head><body><main><nav><a href="catalogue.{lang}.html">NovaOS / API</a></nav><h1>{title}</h1>'
            +f"<p>{total:,} "+t("identifiants, dont","identifiers, including")+f" {legacy:,} "+t("fiches historiques.","historical entries.")+"</p><p>"+desc+"</p>"+summary+"".join(sections)+"</main></body></html>\n").encode()
