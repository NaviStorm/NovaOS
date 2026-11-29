"""Conserver uniquement les preuves publiques des cellules 6C et les comparer aux médias."""
import argparse
import hashlib
import json
from pathlib import Path
from qualification_native import cellules
from contrelecture_6c import archiver, verifier, temoin_lecteurs
from comparer_media import comparer
from recu import exiger


def livraison(sortie,normal,pannes,destination):
    archive=destination/"qualification-native.zip"
    cas=dict(cellules(sortie))
    archiver(archive,[n+"="+str(d) for n,d in cas.items()])
    exiger(verifier(archive)==len(cas),"Couverture des preuves")
    analyses={}
    for n,d in cas.items():
        if n.startswith("serie-"):
            continue
        j=json.loads((d/"preuve.json").read_bytes())
        cible=d/"support-natif.img"
        if n in ("partition-absente","fat-corrompue"):
            with cible.open("rb") as f:
                h=hashlib.sha256()
                for bloc in iter(lambda: f.read(1<<20),b""):
                    h.update(bloc)
            exiger(h.hexdigest()==j["image"] and j["refus_geometrie"],"Fixture refusée modifiée")
            analyses[n]=dict(sha256_integral_apres=h.hexdigest(),motif=j["refus_geometrie"],secteurs_changes=[])
        else:
            build=pannes if n=="refus-r05" else normal
            reference=build/("novaos-4005560320.img" if n=="capacite-exacte" else "novaos-live.img")
            analyses[n]=comparer(reference,cible,archive,[n])
    serie=[n for n in cas if n.startswith("serie-")]
    analyses["serie"]=comparer(normal/"novaos-live.img",sortie/"serie/support-serie.img",archive,serie)
    (destination/"comparaisons-secteurs.json").write_text(json.dumps(analyses,indent=2)+"\n")
    temoin_lecteurs(archive,destination/"fichiers-natifs.zip")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("sortie","normal","pannes","destination"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    livraison(a.sortie,a.normal,a.pannes,a.destination)
