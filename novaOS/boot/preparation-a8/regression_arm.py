"""Non-régression SMP ArmVirt sur CD virtuel et une seule banque privée."""

import argparse
import json
import re
import subprocess
import time
from pathlib import Path

from banc_a8 import NOVA, live
from banque import BASES
from developpement import h, records, utilisation, verifier_accord, verifier_journal
from regression import LIMINE, sauver
from support_a8 import require


def prevol(iso, elf, gic):
    embarque = subprocess.check_output(["/usr/bin/tar", "-xOf", iso, "boot/novaos.elf"])
    require(
        embarque == elf.read_bytes()
        and embarque[:6] == b"\x7fELF\x02\x01"
        and int.from_bytes(embarque[18:20], "little") == 183,
        "ELF ArmVirt distinct du CD",
    )
    composants = set(
        re.findall(r"/gicv([23])\.rs(?:\s|$)", elf.with_suffix(".d").read_text())
    )
    require(
        composants == {str(gic)}, f"GICv{gic} incompatible avec le noyau {composants}"
    )
    return {"elf": h(embarque), "iso": live.digest(iso), "gic": gic}


def tester(r, iso, n, fd, gic, original=None):
    dossier = r / f"arm-smp-{n}"
    dossier.mkdir(mode=0o700)
    fw = Path("/opt/homebrew/share/qemu")
    sources = [fw / "edk2-aarch64-code.fd", original or fw / "edk2-arm-vars.fd", iso]
    hashes = [live.digest(p) for p in sources]
    args = [
        "qemu-system-aarch64",
        "-machine",
        f"virt,gic-version={gic}",
        "-accel",
        "tcg",
        "-cpu",
        "cortex-a72",
        "-m",
        "256",
        "-smp",
        str(n),
        "-display",
        "none",
        "-nodefaults",
        "-nic",
        "none",
        "-device",
        "ramfb",
        "-device",
        "virtio-scsi-pci",
        "-drive",
        f"if=none,id=cd,file={iso},format=raw,readonly=on,media=cdrom",
        "-device",
        "scsi-cd,drive=cd,bootindex=1",
        "-serial",
        "file:serie.log",
        "-qmp",
        "stdio",
        "-S",
        "-no-shutdown",
        "-no-reboot",
    ]
    args.extend(
        [
            "-drive",
            f"if=pflash,unit=0,format=raw,readonly=on,file={sources[0]}",
            "-drive",
            (
                "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/101,file.locking=off"
                if fd
                else f"if=pflash,unit=1,format=raw,readonly=on,file={sources[1]}"
            ),
        ]
    )
    for f in fd:
        args += ["-add-fd", f"fd={f.fileno()},set=101,opaque=banque-arm"]

    with (
        (dossier / "qemu.log").open("xb") as err,
        subprocess.Popen(
            args,
            cwd=dossier,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=err,
            bufsize=0,
            pass_fds=tuple(f.fileno() for f in fd),
        ) as proc,
    ):
        try:
            q = live.Qmp(proc)
            require(len(q.call("query-cpus-fast")) == n, "Nombre de vCPU")
            qom = q.call("qom-get", path="/machine", property="gic-version")
            require(
                str(qom) == str(gic), "GIC réellement exposé par QEMU : " + repr(qom)
            )
            q.call("cont")
            stop = time.monotonic() + 80
            while time.monotonic() < stop:
                log = (dossier / "serie.log").read_text(errors="replace")
                if f"SMP rendezvous={((1 << n) - 1):#x} actifs={n} OK" in log:
                    break
                if any(
                    m in log
                    for m in ("Panique du noyau", "ABORT adresse=", "ASSERT [BdsDxe]")
                ):
                    break
                time.sleep(0.1)
            rows = re.findall(r"SMP cpu=(\d+) materiel=(\d+) ticks=(\d+)", log)
            require(
                len(rows) == n
                and len({int(i) for _, i, _ in rows}) == n
                and all(int(t) >= 4 for _, _, t in rows)
                and f"SMP stationnes={n - 1} en_ligne=1" in log
                and f"SMP rendezvous={((1 << n) - 1):#x} actifs={n} OK" in log,
                "Progression ArmVirt : " + log[-800:],
            )
            (dossier / "resultat.json").write_text(
                json.dumps(
                    {
                        "cpu": n,
                        "lignes": rows,
                        "sha256": hashes,
                        "rendezvous": (1 << n) - 1,
                        "code_lecture_seule": True,
                    },
                    indent=2,
                )
                + "\n"
            )
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    require(hashes == [live.digest(p) for p in sources], "Entrées ArmVirt modifiées")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("racine", type=Path)
    p.add_argument("iso", type=Path)
    p.add_argument(
        "--lecture-seule", type=Path, help="Banque ArmVirt historique initialisée"
    )
    p.add_argument("--elf", type=Path, required=True)
    p.add_argument("--gic", type=int, choices=(2, 3), default=2)
    a = p.parse_args()
    preuve = prevol(a.iso, a.elf, a.gic)
    sauver(a.racine.resolve() / "gic-prevol.json", preuve)
    if a.lecture_seule:
        original = a.lecture_seule.resolve(strict=True)
        require(
            live.digest(original)
            == "68e20fe22f9b66c5ff8ff8d4f82597c60762a1225065fe00d9254e2d872fffe1",
            "Référence ArmVirt inconnue",
        )
        with live.qualification(
            NOVA.parent.parent / "OS-worktrees", {}, action="SMP ArmVirt lecture seule"
        ):
            for n in (1, 2, 4, 8):
                tester(a.racine.resolve(), a.iso.resolve(), n, (), a.gic, original)
        raise SystemExit(0)
    root = a.racine.resolve(strict=True)
    require(
        (NOVA.parent.parent / "OS-build").resolve() in root.parents
        and root.stat().st_mode & 0o077 == 0,
        "Répertoire OS-build privé",
    )
    fw = Path("/opt/homebrew/share/qemu")
    sources = [
        fw / "edk2-aarch64-code.fd",
        fw / "edk2-arm-vars.fd",
        a.iso.resolve(strict=True),
    ]
    original = sources[1].read_bytes()
    origines = [live.digest(p) for p in sources]
    dossier = root / "arm-banque"
    dossier.mkdir(mode=0o700, exist_ok=False)
    banque = dossier / "admission.fd"
    initial = records(original)
    require(not initial, "Le profil ArmVirt attend un magasin initial vide")

    def verifier_banque(path):
        brut = path.read_bytes()
        etat = records(brut)
        require(
            not any(
                k[0]
                in (*BASES, "SecureBootEnable", "CustomMode", "certdb", "VendorKeysNv")
                or k == LIMINE
                for k in etat
            ),
            "Nouvelle variable de confiance ou du chargeur",
        )
        require(
            not verifier_journal(brut, {}, LIMINE),
            "Métadonnées authentifiées inattendues",
        )
        return {
            "fichier": h(brut),
            "bases": {n: "absente" for n in BASES},
            "variables": sorted(n for n, g in etat),
        }

    # La décision permanente ne couvre que le profil ArmVirt/GICv2.
    if a.gic != 2:
        verifier_accord("copie-execution-a8", banque, magasin=origines[1],
                        firmware=origines[0], image=origines[2])
    with live.qualification(
        NOVA.parent.parent / "OS-worktrees", {}, action="Non-régression SMP ArmVirt"
    ):
        with banque.open("xb") as f:
            f.write(original)
        try:
            banque.chmod(0o400)
            require(live.digest(banque) == origines[1], "Copie ArmVirt")
            echecs = []
            dernier = origines[1]
            for n in (1, 2, 4, 8):
                suivi = {}
                try:
                    if a.gic != 2:
                        verifier_accord("variables-ordinaires-a8", banque, magasin=origines[1],
                                        firmware=origines[0], image=origines[2], vcpu=n,
                                        essai=str(root / f"arm-smp-{n}"))
                    with utilisation(
                        banque,
                        suivi,
                        attendu=dernier,
                        inscriptible=True,
                        verifier_politique=verifier_banque,
                    ) as fd:
                        try:
                            tester(root, sources[2], n, fd, a.gic)
                        except (RuntimeError, ValueError, TimeoutError) as e:
                            echecs.append((n, str(e)))
                            sauver(
                                root / f"arm-{n}-echec.json",
                                {"cpu": n, "erreur": str(e)},
                            )
                    dernier = suivi["apres"]["fichier"]
                finally:
                    sauver(root / f"arm-{n}-controle.json", suivi)
                    require(
                        origines == [live.digest(p) for p in sources],
                        "Originaux après démarrage",
                    )
            require(not echecs, str(echecs))
        finally:
            banque.unlink()
            require(origines == [live.digest(p) for p in sources], "Originaux après retrait")
            sauver(
                root / "arm-retrait.json",
                {"copie_supprimee": not banque.exists(), "originaux": origines},
            )
