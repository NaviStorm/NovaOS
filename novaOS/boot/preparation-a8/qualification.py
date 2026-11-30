"""Rejoue le candidat sur un disque ordinaire en lecture seule et des magasins éphémères."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from banc_a8 import NOVA, boot, journal, live, observer, verifier
from support_a8 import verifier as verifier_support

HERE = Path(__file__).resolve().parent
FW = Path("/opt/homebrew/share/qemu/edk2-x86_64-secure-code.fd")
OFF = FW.with_name("edk2-i386-vars.fd")


def variables(python, action, *args):
    b = subprocess.check_output([python, "-B", HERE / "magasin.py", action, *args])
    return json.loads(b)


def garder(out, cas, mesure):
    (out / (cas + ".json")).write_text(
        json.dumps(mesure, indent=2, sort_keys=True) + "\n"
    )


def entree(log):
    m = re.search(rb"NOVA8 EFI entree=(0x[0-9a-f]+)", log)
    if not m:
        raise ValueError("Adresse d'entrée absente")
    return int(m[1], 16)


def variation(image, dest, composant, offset):
    raw = image.read_bytes()
    verifier(raw.count(composant) == 1, "Composant du support non univoque")
    pos = raw.index(composant) + offset
    verifier(0 <= offset < len(composant), "Offset invalide")
    with dest.open("xb") as f:
        f.write(raw[:pos])
        f.write(bytes([raw[pos] ^ 1]))
        f.write(raw[pos + 1 :])
    return pos


def qualifier(python, media, image, out):
    base = (NOVA.parent.parent / "OS-build").resolve(strict=True)
    if base not in out.parents or shutil.disk_usage(base).free < 32 << 30:
        raise ValueError("Espace de campagne privé insuffisant")
    out.mkdir(mode=0o700, exist_ok=False)
    stage = media / "stage"
    image_sha = verifier_support(image, stage)
    pe = (stage / "BOOTX64.EFI").read_bytes()
    noyau = (stage / "NOVAOS.ELF").read_bytes()
    journal_verrou = {}
    # Les fichiers durables sont explicitement sélectionnés. Les magasins et
    # disques de VM sont détruits à la sortie, y compris si un contrôle échoue.
    with (
        tempfile.TemporaryDirectory(prefix="q35-", dir=out) as d,
        live.qualification(
            NOVA.parent.parent / "OS-worktrees",
            journal_verrou,
            action="Admission A8 OVMF empreinte unique",
        ),
    ):
        temp = Path(d)
        admissions = variables(python, "preparer", stage, temp)
        garder(out, "variables", admissions)
        original = temp / "original.fd"
        copie = temp / "admission.fd"
        efi_alt = temp / "efi-altere.img"
        # Mutation d'un octet d'une chaîne du chargeur contenue dans une section PE.
        mot = b"NOVA8 EFI entree="
        verifier(pe.count(mot) == 1, "Chaîne du chargeur ambiguë")
        off = pe.index(mot)
        variation(image, efi_alt, pe, off)
        pe_alt = temp / "altere.efi"
        pe_alt.write_bytes(pe[:off] + bytes([pe[off] ^ 1]) + pe[off + 1 :])
        sha_alt = variables(python, "empreinte", pe_alt)
        verifier(
            sha_alt != admissions["authenticode"], "Empreinte du PE altéré inchangée"
        )
        pilote = (media / "paquets/e1000e.elf").read_bytes()
        paquet = (media / "paquets/e1000e.pkg01").read_bytes()
        verifier(
            noyau.count(paquet) == 1 and paquet.endswith(pilote),
            "Pilote signé dans le noyau",
        )
        offset = noyau.index(paquet) + len(paquet) - len(pilote) + 128
        pilote_alt = temp / "pilote-altere.img"
        variation(image, pilote_alt, noyau, offset)
        for cas, store, support in [
            ("original", original, image),
            ("efi-altere", copie, efi_alt),
            ("pilote-altere", copie, pilote_alt),
            ("calibration", copie, image),
            ("inactif-cal", OFF, image),
        ]:
            run = temp / cas
            with boot(run, support, store) as q:
                avant = live.digest(Path("interne.raw"))
                q.call("cont")
                log = journal(q)
                stats = q.stats()
                regs = live.hmp(q, "info registers")
                verifier(
                    live.digest(Path("interne.raw")) == avant, "Contenu SATA modifié"
                )
            if cas in ("original", "efi-altere"):
                verifier(
                    re.search(
                        rb"USB[^\r\n]*(?:Access Denied|Security Violation)", log, re.I
                    )
                    and b"No bootable option" in log
                    and b"NOVA8 EFI entree=" not in log
                    and b"A8 VERDICT" not in log,
                    "Rejet OVMF non établi",
                )
            elif cas == "pilote-altere":
                verifier(
                    b"does not match!" in log
                    and b"Blake2b hash for URI" in log
                    and b"PROC pid" not in log
                    and "HLT=1" in regs,
                    "Refus du contenu ELF dans le chargeur : " + repr(log[-850:]),
                )
            elif cas == "calibration":
                pc_on = entree(log)
                verifier(b"A8 VERDICT PASSIF OK" in log, "Admission Secure Boot")
            else:
                pc_off = entree(log)
                verifier(
                    b"A8 REFUS Secure Boot requis" in log, "Refus A8 pour SB inactif"
                )
            infos = dict(
                sata=stats,
                sata_sha256=avant,
                sha256_support=live.digest(support),
                sha256_efi_altere=sha256(pe_alt.read_bytes()).hexdigest()
                if cas == "efi-altere"
                else None,
                authenticode_altere=sha_alt if cas == "efi-altere" else None,
                serie=log.decode("ascii", "replace").splitlines(),
                hlt="HLT=1" in regs,
            )
            if store != OFF:
                infos["variables_preservees"] = variables(
                    python, "comparer", store, run / "variables.fd"
                )
                verifier(
                    all(infos["variables_preservees"].values()), "Politique modifiée"
                )
            garder(out, cas, infos)
        for cas, store, pc, marque in (
            ("admis", copie, pc_on, b"A8 VERDICT PASSIF OK"),
            ("inactif", OFF, pc_off, b"A8 REFUS Secure Boot requis"),
        ):
            run = temp / cas
            obs = observer(run, media, image, store, pc, marque)
            if store == copie:
                obs["variables_preservees"] = variables(
                    python, "comparer", store, run / "variables.fd"
                )
                verifier(
                    all(obs["variables_preservees"].values()), "Politique modifiée"
                )
            garder(out, cas, obs)
            for name in (
                "ecran.ppm",
                "transactions.log",
                "compteurs-qmp.jsonl",
                "intel.pcap",
                "inconnu.pcap",
            ):
                (out / (cas + "-" + name + ".gz")).write_bytes(
                    gzip.compress((run / name).read_bytes(), mtime=0)
                )
        verifier(
            live.digest(image) == image_sha
            and live.digest(original) == admissions["comparaison"]["original"]
            and live.digest(copie) == admissions["comparaison"]["copie"],
            "Supports de référence modifiés",
        )
    garder(
        out,
        "campagne",
        dict(
            image=image_sha,
            ovmf=live.digest(FW),
            qemu=subprocess.check_output(
                ["qemu-system-x86_64", "--version"], text=True
            ).splitlines()[0],
            verrou=journal_verrou,
            magasins_jetables_supprimes=not temp.exists(),
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for nom in ("python_virt", "media", "image", "sortie"):
        p.add_argument(nom, type=Path)
    a = p.parse_args()
    qualifier(
        a.python_virt.absolute(),
        a.media.resolve(strict=True),
        a.image.resolve(strict=True),
        a.sortie.resolve(),
    )
