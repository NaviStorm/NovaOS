# SPDX-License-Identifier: MIT
"""Projeter les deux flux fa8940c9, sans exporter les vidéos ni les remises EFI."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

A = Path(__file__).resolve().parent
sys.path.insert(0, str(A.parent / "collecte-pci"))
from relire import assembler, decoder, prefixe_efi, exiger

# Identité des deux entrées vérifiées. Ces projections sont des faits historiques.
CAS = (
    ("5684", "0d5dfb3bb4ef28eae2f892b6ead2730150ff10f18d6109cf4d318c06d17857ce",
     16, 2, 996, "0000:01:00.0", 1),
    ("5687", "3a4b2af821ed42a294320aab62c331093696513f4ff45edba4028cf0d8809f57",
     21, 4, 1011, "0000:00:07.1", 9),
)


def projection(p, empreinte, nf, nu, retraits, refus, ecarts):
    pages = (p/"pages.txt").read_text().splitlines()
    brut = assembler(pages)
    j = decoder(brut)
    exiger(j["sha256"] == empreinte and not j["budget_epuise"], "Flux ou budget")
    exiger((p/"rapport.bin").read_bytes() == brut and
           json.loads((p/"rapport.json").read_bytes()) == j, "Retour JSON")
    def par(t):
        return [r for r in j["enregistrements"] if r["type"] == t]
    b, = par("bilan_natif")
    fs, us = par("fonction_native"), par("unite_native")
    efi = decoder(prefixe_efi(brut,b))
    exiger(efi["sha256"] == j["sha256_efi"] and efi["topologie"] == j["topologie"], "Préfixe EFI")
    exiger(len(fs)==nf and len(us)==nu and b["retraits"]==retraits and
           not (b["arret"] or b["retrait_incertain"]), "Couverture")
    veto, = [f for f in fs if f["resultat"]!="observation_locale"]
    exiger(veto["bdf"]==refus and veto["motif"]==b["veto"] and
           all(u["refus"]==b["veto"] and u["segment"]==0 for u in us), "Veto")
    unites = sorted({int(u["base"],16) for u in us})
    exiger(len(unites)==nu and 0xfed91000 in unites, "Unités")
    config = {(r["contexte"]["bdf"],r["index"]): r["valeur"] for r in par("configuration_pci")}
    exiger(len(config)==len(par("configuration_pci"))==16*nf, "Population EFI")
    # Seuls les mots observés par le noyau sont rejoués. Les deux titres
    # de BAR inactifs et celui de DevIdle proviennent des descripteurs EFI.
    lignes = [f"# IMG_{p.name} QR {empreinte}", "# EFI "+j["sha256_efi"],
              "# DRHD veto "+" ".join(f"{n:x}" for n in unites)]
    if p.name == "5684":
        # Contre-épreuve numérique hors moteur. Une fenêtre de pont ne
        # démontre ni l'exclusivité d'un domaine DMA ni les effets du VSEC.
        for pont, terminal, attendues in (
            ("0000:00:01.0","0000:01:00.0",[(0xde000000,0x1000000),(0xc0000000,0x10000000),(0xd0000000,0x2000000)]),
            ("0000:00:1c.3","0000:03:00.0",[(0xdf100000,0x40000)]),
        ):
            def mot(off):
                return config[pont,off]
            exiger((mot(0x18)>>8)&255 == int(terminal[5:7],16), "Bus secondaire")
            fenetres = [(mot(0x20)<<16 & 0xfff00000, (mot(0x20)&0xfff00000)+0x100000),
                        ((mot(0x28)<<32)+(mot(0x24)<<16 & 0xfff00000),
                         (mot(0x2c)<<32)+(mot(0x24)&0xfff00000)+0x100000)]
            ouvertes = [(a,z) for a,z in fenetres if a<z]
            exiger(ouvertes == ([(0xde000000,0xdf100000),(0xc0000000,0xd2000000)]
                              if len(attendues)==3 else [(0xdf100000,0xdf200000)]), "Fenêtres de pont")
            plages = [r["champs"] for r in par("descripteur") if r["contexte"].get("bdf")==terminal
                      and "minimum" in r.get("champs",{}) and not r["champs"]["espace"]]
            exiger([(t["minimum"],t["longueur"]) for t in plages]==attendues and
                   all(not t["translation_brute"] and t["minimum"]+t["longueur"]==t["maximum"]+1
                       and any(a<=t["minimum"]<=t["maximum"]<z for a,z in ouvertes) for t in plages),
                   "Fenêtres et ressources EFI")
            exiger(all(z<=0xfed91000 or a>=0xfed92000 for a,z in ouvertes), "Intersection DRHD")
    changements = 0
    for f in fs:
        a = f["bdf"]
        mots = {m["offset"]:int(m["brut"],16) for m in f["mots"]}
        exiger(len(mots)==len(f["mots"]) and
               all(mots[i]==config[a,i]==int(f[k],16) for i,k in [(0,"ident_efi"),(8,"classe_efi")]),
               "Identité, classe ou répétition "+a)
        for i,w in mots.items():
            if i<64 and w!=config[a,i]:
                changements+=1
                lignes.append(f"# {a} +{i:x} EFI {config[a,i]:08x} ECAM {w:08x}")
        titre = "-"
        if p.name=="5687" and a in ("0000:00:14.3","0000:00:15.0","0000:00:15.2"):
            t, = [r["champs"] for r in par("descripteur")
                  if r["contexte"].get("bdf")==a and r["contexte"].get("index_bar")==0]
            base,n=t["minimum"],t["longueur"]
            exiger(not t["espace"] and not t["translation_brute"] and base+n-1==t["maximum"]
                   and base==((config[a,16]&~15)|(config[a,20]<<32)), "BAR0 EFI")
            racine, = [r["champs"] for r in par("descripteur")
                       if r["contexte"]["protocole"]=="racine" and not r["champs"]["espace"]
                       and r["champs"]["minimum"]<=base<base+n<=r["champs"]["maximum"]+1]
            rb,rn=racine["minimum"],racine["longueur"]
            exiger(not racine["translation_brute"] and rb+rn-1==racine["maximum"],"Racine EFI")
            titre=f"{base:x}+{n:x}/{rb:x}+{rn:x}"
        lignes.append(f"{a} {titre} "+" ".join(f"{i:x}={w:08x}" for i,w in sorted(mots.items())))
    exiger(changements==ecarts, "Différences EFI/ECAM")
    counts=Counter(int(s.split(":")[2]) for s in pages)
    print(p.name,len(counts),len(pages),min(counts.values()),max(counts.values()),
          len(brut),sum(len(f["mots"]) for f in fs),changements,file=sys.stderr)
    return "\n".join(lignes)+"\n"


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("collectes",type=Path)
    cli.add_argument("--afficher",action="store_true")
    a=cli.parse_args()
    texte="".join(projection(a.collectes/i,*cas) for i,*cas in CAS)
    if a.afficher:
        print(texte,end="")
    else:
        exiger(texte==(A/"rejeu_bar/fa8940c9.pci").read_text(),"Projection différente")
