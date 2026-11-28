"""Campagne sur disques ordinaires privés. Seul ce banc exporte après l'arrêt de QEMU."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from collecte import ArretObserve, Collecte, b
from qualifier import valider
from support_prive import Support, export_arrete, nouvel_id, secteur_valide
from support import require
from journaux import read_at


def rapport(c, obs, boot_id, image, complet=True):
    m = obs["calibrage"]
    jalons = [r[1] for r in c.evenements if r[0] == 1]
    cpu = len(obs["madt"])
    return dict(schema="novaos.live/6c.1", demarrage=boot_id, version_sources="0.20.0", jalon="6C",
                image_sha256=image, architecture="x86_64", profil="STANDARD", date_utc=None,
                origine="USB confirme par EFI et QMP", persistance="exporteur apres arret QEMU",
                dma_native="bail post-EBS absent", classes_pci=c.classes, cpu=cpu,
                apic_id=[x["apic"] for x in obs["madt"]], masques=obs["masques"],
                pages_libres=next(r[1] for r in c.evenements if r[0] == 3),
                etapes_smp=[r[1] for r in c.evenements if r[0] == 2], jalons=jalons,
                derniere_etape=obs["phase"], ordonnanceur=4 in jalons, refus=obs["journal"] >> 16,
                horloge=dict(mode=["?", "xAPIC", "x2APIC"][m[0]], capacites=m[1], diviseur=16,
                             source=["aucune", "TSC.15", "PIT0", "RTC"][m[2]], erreur=m[4],
                             reference_hz=m[5], tsc_hz=m[11], lapic_hz=m[12], us=m[13], irq=m[15]),
                verdict=("R05" if obs["panne"] else "OK") if complet else "incomplet", complet=complet)


def exercer(sortie, build, media, sha_image, profil, fw, var, *, autre=None, panne=0,
            coupure=0, lecture_seule=False, iommu=False, incident=None, reserve=None, couper_vm=False):
    sortie.mkdir(mode=0o700)
    boot_id = nouvel_id()
    try:
        avant = media.controle()
        refus = None
    except (OSError, ValueError) as ex:
        avant, refus = None, str(ex)
    collection = Collecte(build, [media.ro] + ([autre.ro] if autre else []), iommu)
    collection.incident = incident
    collection.reserve = reserve.ro if reserve else None
    collection.couper = couper_vm
    try:
        valider(sortie, build, media.path, fw, var, profil, panne, "multi", calibrage=True,
                collecte=collection)
    except ArretObserve:
        require(couper_vm and collection.debut and not collection.evenements, "Interruption imprévue")
        collection.evenements = collection.debut
    require(collection.processus.poll() is not None, "QEMU encore actif")
    if couper_vm:
        phase = next(r for r in collection.debut if r[0] == 2)
        obs = dict(calibrage=[0]*18, madt=[], masques=[phase[3], phase[4], 0, 0],
                   phase=phase[1], journal=0, panne=0, sata_efi=collection.sata_entree,
                   sata_fin=collection.sata_fin)
        lignes = (sortie/"mesure/transactions.log").read_text().splitlines()
        require(all(x.startswith("pci_cfg_write qemu-xhci ") for x in lignes), "Transaction avant coupure")
    else:
        obs = json.loads((sortie / "mesure/qualification.json").read_text())
    require(obs["sata_efi"] == obs["sata_fin"] and collection.debut and collection.evenements,
            "Observation incomplète")
    r = rapport(collection, obs, boot_id, sha_image, not couper_vm)
    if couper_vm:
        r.update(cpu=phase[2], apic_id=[], horloge={"mode":"?", "source":"non atteinte"})
    preuves = dict(efi=collection.chemin, liaison=collection.liaison, dma=collection.protection,
                   prefixe=collection.debut, terminal=collection.evenements, rapport_ram=r.copy(),
                   secteurs_changes=[], etat="refus", vm_arretee=True, sata_efi=obs["sata_efi"],
                   sata_fin=obs["sata_fin"], image_source=sha_image, autres_usb=collection.autres_usb)
    preuves["rapport_ram"]["persistance"] = "RAM"
    secteurs_avant = [[read_at(media.f, area) for area in slot] for slot in media.slots]
    try:
        require(refus is None, refus)
        require(not autre and len(collection.liaison["ports"]) == 1, "Supports USB ambigus")
        require(not collection.perdu, "Incarnation rompue")
        require(not lecture_seule, "Bail hôte en lecture seule")
        numero = export_arrete(media, avant, r, coupure=coupure)
        preuves.update(etat="valide", emplacement=numero+1)
        slot = media.slots[numero]
        for nom, area in zip(("rapport.json", "JOURNAL.TXT", "VALIDES.SHA"), slot):
            (sortie / nom).write_bytes(read_at(media.f, area))
    except (ValueError, OSError) as ex:
        preuves["motif"] = str(ex)
    for i, slot in enumerate(media.slots):
        for j, (pos,n) in enumerate(slot):
            apres = read_at(media.f, (pos,n))
            for off in range(0,n,512):
                if secteurs_avant[i][j][off:off+512] != apres[off:off+512]:
                    preuves["secteurs_changes"].append((pos+off)//512)
    attendu = "valide" if not (refus or autre or lecture_seule or coupure or incident
                               or all(a[0] != "libre" for a in avant)) else "refus"
    require(preuves["etat"] == attendu, f"Décision inattendue {preuves}")
    if attendu == "refus" and not coupure:
        require(not preuves["secteurs_changes"], "Écriture après refus")
    if not refus:
        apres = media.controle()
        changes = [i for i, (a,z) in enumerate(zip(avant,apres)) if a != z]
        require(all(avant[i][0] == "libre" for i in changes), "Ancien journal remplacé")
        if attendu == "valide" or coupure:
            require(len(changes) == 1, "Une seule réservation par démarrage")
        if coupure:
            t = read_at(media.f, media.slots[changes[0]][1])
            require(apres[changes[0]][0] == "interrompu" and secteur_valide(t[:512]),
                    "Reprise du préfixe après interruption")
    b["enregistrer"](sortie / "preuve.json", preuves)
    return preuves


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie", "normal", "pannes", "firmware", "firmware16", "variables"):
        p.add_argument(nom,type=Path)
    p.add_argument("--sha-normal",required=True)
    p.add_argument("--sha-pannes",required=True)
    a = p.parse_args()
    out = a.sortie.resolve()
    out.mkdir(mode=0o700)
    with ExitStack() as pile:
        def support(n, build, h):
            return pile.enter_context(Support(out / n, build.resolve() / "novaos-live.img", h))
        m = support("disque", a.normal, a.sha_normal)
        autre = support("autre", a.normal, a.sha_normal)
        f = support("temoin", a.pannes, a.sha_pannes)
        pile.enter_context(b["qualification"](b["NOVA"].parents[1], {}))
        cas = [("cpu-"+n,n,{}) for n in ("1","2","4-smt","8-smt","16")]
        cas += [("r05","2",dict(panne=5)), ("deux-medias","2",dict(autre=autre)),
                ("lecture-seule","1",dict(lecture_seule=True)), ("deconnexion","1",dict(incident="retrait")),
                ("substitution","1",dict(incident="substitution", reserve=autre)),
                ("coupure","2",dict(coupure=1)), ("vtd","2",dict(iommu=True)),
                ("dernier","1",{}), ("sature","1",{})]
        bilans = {}
        for nom, profil, opts in cas:
            faute = "panne" in opts
            h = a.sha_pannes if faute else a.sha_normal
            r = exercer(out/nom,(a.pannes if faute else a.normal).resolve(), f if faute else m,
                        h,profil,(a.firmware16 if profil=="16" else a.firmware).resolve(),
                        a.variables.resolve(), **opts)
            bilans[nom] = [r["etat"], r.get("motif"), len(r["secteurs_changes"])]
            print(nom, bilans[nom], flush=True)
        require(autre.controle() == [("libre", x[1]) for x in autre.controle()], "Autre support modifié")
        b["enregistrer"](out/"resultats.json", bilans)


if __name__ == "__main__":
    main()
