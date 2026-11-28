"""Défauts sur copies de laboratoire et coupure QEMU avant le verdict."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path

from campagne import exercer
from collecte import b
from support_prive import Support, ecrire, secteur_valide
from support import LOG, S, require


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for nom in ("sortie", "build", "fw", "variables"):
        p.add_argument(nom,type=Path)
    p.add_argument("--sha256",required=True)
    a = p.parse_args()
    out = a.sortie.resolve()
    out.mkdir(mode=0o700)
    build = a.build.resolve()
    with Support(out/"disque", build/"novaos-live.img", a.sha256) as m, b["qualification"](b["NOVA"].parents[1], {}):
        def run(nom, **kw):
            return exercer(out/nom,build,m,a.sha256,"2",a.fw.resolve(),a.variables.resolve(),**kw)
        r = run("interruption-vm", couper_vm=True)
        assert r["etat"] == "valide" and not r["rapport_ram"]["complet"] and r["rapport_ram"]["verdict"] == "incomplet"
        old = m.controle()
        # Chaque corruption est injectée par le banc sur sa copie, avant la VM.
        # Retirer l'entrée dans les deux GPT constitue un média invalide mais peut
        # également empêcher le démarrage. Le test sans NOVALOGS utilise une GPT valide.
        from struct import pack_into, unpack_from
        from zlib import crc32
        total = os.fstat(m.f.fileno()).st_size // S
        sauvegarde = []
        for lba in (1,total-1):
            off = lba*S
            hdr = bytearray(os.pread(m.f.fileno(),S,off))
            table_off = unpack_from("<Q",hdr,72)[0]*S
            tab = bytearray(os.pread(m.f.fileno(),16384,table_off))
            sauvegarde += [(off,bytes(hdr)),(table_off,bytes(tab))]
            tab[128:256] = bytes(128)
            pack_into("<I",hdr,88,crc32(tab)); pack_into("<I",hdr,16,0)
            pack_into("<I",hdr,16,crc32(hdr[:92]))
            os.pwrite(m.f.fileno(),tab,table_off); os.pwrite(m.f.fileno(),hdr,off)
        os.fsync(m.f.fileno())
        absent = run("partition-absente")
        assert absent["etat"] == "refus" and not absent["secteurs_changes"]
        for off,data in sauvegarde:
            os.pwrite(m.f.fileno(),data,off)
        off = LOG*S + 510
        signature = os.pread(m.f.fileno(),2,off)
        os.pwrite(m.f.fileno(),bytes(2),off)
        corrupt = run("fat-corrompue")
        assert corrupt["etat"] == "refus" and not corrupt["secteurs_changes"]
        os.pwrite(m.f.fileno(),signature,off)
        assert m.controle() == old
        zone = m.slots[1][1]
        for rel,taille in ((-512,512),(512,1024),(1024,512),(1,512),(0,513)):
            try:
                ecrire(m.f,zone,rel,bytes(taille))
            except ValueError:
                pass
            else:
                raise ValueError("Écriture hors bornes acceptée")
        assert m.controle() == old
        sec = (out/"interruption-vm/JOURNAL.TXT").read_bytes()[:S]
        require(secteur_valide(sec), "Point de reprise invalide")
        # Toutes les déchirures distinguables sur un secteur initialement vierge.
        count = 0
        for n in range(1,S):
            if secteur_valide(sec[:n]+bytes(S-n)):
                raise ValueError(f"Secteur tronqué accepté après {n} octets")
            count += 1
        b["enregistrer"](out/"pannes.json",dict(dechirures_refusees=count,
                         plages_refusees=5, ancien_journal_intact=True,
                         sha256_texte_incomplet=sha256(sec).hexdigest()))

if __name__ == "__main__":
    main()
