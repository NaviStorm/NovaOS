"""Injection de pannes dans un média NBD jetable avec qemu-io et comparaison octet par octet."""
from contextlib import ExitStack, chdir
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time
from unittest.mock import patch

from essai_media import NOVA, qualification
from implantation import verifier
from lecture import exiger, sha
from media import Media, Serveur

CAS = ("gpt", "rapport-precedent", "autre-boot", "lecture-seule", "expire", "revoque",
       "echec-flush", "echec-relecture", "arret-client", "perte-pilote", "marqueur-premature")


class Gardien(Serveur):
    def traiter(self, op, pos, n, data):
        if self.cas == "echec-flush" and op == 3 and self.dirty:
            with patch("media.os.fsync", side_effect=OSError("synchronisation injectée")):
                return super().traiter(op, pos, n, data)
        if self.cas == "echec-relecture" and op == 0 and self.attente:
            with patch("media.os.pread", return_value=bytes(n)):
                return super().traiter(op, pos, n, data)
        res = super().traiter(op, pos, n, data)
        if self.cas == "perte-pilote" and op == 0 and self.relues:
            self.revoquer()
        return res


def temoin(root, original, deja, cas):
    dossier = root/cas
    dossier.mkdir(mode=0o700)
    with ExitStack() as stack:
        media = Media(dossier/"cible.img", original, stack)
        fd = media.f.fileno()
        for p, n in media.slots[0]:
            exiger(os.pwrite(fd, deja[p:p+n], p) == n, "Préparation du rapport antérieur")
        os.fsync(fd)
        avant = os.pread(fd, len(original), 0)
        etats = media.controle()
        exiger(etats[0][0] == "valide" and etats[1][0] == "libre", "Précondition BOOT1 et BOOT2")
        with chdir(dossier), Gardien(media, Path(".")) as srv:
            srv.cas = cas
            i, zones = srv.reserver()
            exiger(i == 1, "Réemploi d'un rapport antérieur")
            srv.admettre(bytes([2])*16, time.monotonic()+120)
            if cas == "revoque":
                srv.revoquer()
            if cas == "expire":
                srv.deadline = 0
            p = {"gpt": 512, "autre-boot": media.slots[2][0][0],
                 "rapport-precedent": media.slots[0][0][0],
                 "marqueur-premature": zones[4][0]}.get(cas, zones[0][0])
            cmd = ["qemu-io", "-t", "writeback", "-f", "raw"]
            if cas == "lecture-seule":
                cmd.append("-r")
            cmd += ["-c", f"write -P 90 {p} 512"]
            if cas in ("echec-flush", "echec-relecture", "perte-pilote"):
                cmd += ["-c", "flush", "-c", f"read {p} 512"]
            if cas == "perte-pilote":
                cmd += ["-c", f"write -P 91 {p+512} 512"]
            cmd.append("nbd+unix:///?socket=novalogs.sock")
            r = subprocess.run(cmd, capture_output=True, timeout=30)
        apres = os.pread(fd, len(original), 0)
        etats_fin = media.controle()
        ecrit = cas in ("echec-flush", "echec-relecture", "arret-client", "perte-pilote")
        attendu = [(p//512, 1)] if ecrit else []
        exiger(srv.ecritures == attendu, "Écritures inattendues pour " + cas)
        if ecrit:
            exiger(apres[:p] == avant[:p] and apres[p+512:] == avant[p+512:]
                   and apres[p:p+512] == bytes([90])*512 and etats_fin[i][0] == "interrompu",
                   "Écart hors du premier secteur autorisé")
        else:
            exiger(apres == avant, "Média modifié après refus")
        exiger(all(e == etats_fin[k] for k, e in enumerate(etats) if k != i), "Historique modifié")
        if cas not in ("lecture-seule", "arret-client"):
            exiger(bool(srv.refus), "Refus du gardien absent")
        if cas == "lecture-seule":
            exiger(r.returncode != 0, "Protection lecture seule absente")
        return {"cas": cas, "ecritures": srv.ecritures, "refus_gardien": srv.refus,
                "fsync": srv.fsync, "relues": srv.relues, "etat": etats_fin[i][0],
                "avant": sha(avant), "apres": sha(apres), "boot1": etats[0][1]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("campagne", type=Path)
    cli.add_argument("huit_rapports", type=Path)
    a = cli.parse_args()
    base = NOVA.parent.parent / "OS-build/novalogs-export-natif"
    root, positif = (p.resolve(strict=True) for p in (a.campagne, a.huit_rapports))
    exiger((root == base or base in root.parents) and root in positif.parents
           and root.stat().st_mode & 0o077 == 0 and stat.S_ISREG(positif.stat().st_mode)
           and shutil.disk_usage(root).free > 32 << 30, "Emplacement ou réserve")
    with qualification(NOVA.parent.parent/"OS-worktrees", {}, action="Pannes des dépôts NOVALOGS"), ExitStack() as stack:
        def ouvrir(p):
            f = stack.enter_context(p.open("rb"))
            return stack.enter_context(mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ))
        source = ouvrir(root/"diagnostic.img")
        valide = ouvrir(positif)
        preuve = json.loads((root/"resultats-media.json").read_text())
        exiger(sha(source) == preuve["avant"] and sha(valide) == preuve["apres"]
               and verifier(source) == verifier(valide), "Entrées du témoin")
        dossier = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=root)))
        resultats = [temoin(dossier, source, valide, cas) for cas in CAS]
    (root/"resultats-pannes.json").write_text(json.dumps(resultats, indent=2)+"\n")
    print(len(resultats), "pannes et refus rapprochés avec les images complètes")


if __name__ == "__main__":
    main()
