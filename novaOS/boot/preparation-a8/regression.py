"""Contrôle du chemin passif sur le PE de livraison. Les accords sont fournis par la MOE."""

import argparse
import json
import re
import struct
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from banc_a8 import lire_serie, observer, programme
from developpement import (
    ARCHIVE_OFF_SHA,
    ARCHIVE_SHA,
    EXCEPTIONS,
    FW,
    FW_SHA,
    IMAGE,
    OFF,
    comparer_bases,
    h,
    live,
    originaux,
    records,
    utilisation,
    verifier_accord,
    verifier_chemins,
    verifier_journal,
)
from support_a8 import require, verifier

CANDIDAT = "a26ce854c69095daad097db70dae4615b6959baedc709abd7139b15bde7a2d1a"
LIMINE = (
    "LimineLastBootedEntry",
    UUID("513ee0d0-6e43-cb05-b272-f146a2fcb88a").bytes_le,
)
CAS = {
    # Nombre de CPU, sockets, cœurs, SMT, x2APIC demandé, résolution, perte IRQ0.
    "ancien-irq0": (8, 1, 4, 2, True, (1024, 768), True),
    "nouveau-irq0": (8, 1, 4, 2, True, (1024, 768), True),
    "mono": (1, 1, 1, 1, False, (640, 480), False),
    "duo": (2, 1, 2, 1, False, (800, 600), False),
    "quad": (4, 1, 2, 2, False, (1280, 800), False),
    "discontinu": (6, 2, 3, 1, False, (1024, 768), False),
    "actif": (8, 1, 4, 2, True, (1024, 768), False),
}


def sauver(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")


def preparer(root, mode, *, image_inactive=IMAGE):
    path = verifier_chemins(root, mode)
    ref = originaux()
    require(live.digest(FW) == FW_SHA, "Firmware OVMF")
    path.parent.mkdir(mode=0o700, exist_ok=True)
    require(
        path.parent.resolve() == path.parent
        and path.parent.stat().st_mode & 0o077 == 0
        and not any(path.parent.iterdir()),
        "Dossier de copie déjà utilisé",
    )
    if mode == "actif":
        preuve = json.loads(
            subprocess.check_output(
                [
                    sys.executable,
                    "-B",
                    Path(__file__).with_name("magasin.py"),
                    "regression",
                    root / "final/stage",
                    path.parent,
                ]
            )
        )
        sauver(path.parent / "origine.json", preuve)
    else:
        verifier_accord(
            "copie-execution-a8", path, magasin=OFF, firmware=FW_SHA, image=image_inactive
        )
        with path.open("xb") as f:
            f.write(ref[mode])
        path.chmod(0o400)
        require(live.digest(path) == OFF, "Original 5M")
    require(ref == originaux(), "Original modifié")


def moniteur(q, commande, cpu=0):
    return q.call(
        "human-monitor-command", **{"command-line": commande, "cpu-index": cpu}
    )


def masque(q):
    lecture = moniteur(q, "i /b 0x21")
    return int(re.search(r"([a-fA-F0-9]{2})\s*$", lecture)[1], 16)


def regler(q, valeur):
    require(
        not moniteur(q, f"o /b 0x21 0x{valeur:x}").strip() and masque(q) == valeur,
        "Masque du PIC non confirmé",
    )


def attendre(marque, delai=65):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        serie = lire_serie()
        if marque in serie:
            return serie
        if b"Panique du noyau" in serie or b"REFUS " in serie:
            break
        time.sleep(0.05)
    raise ValueError(f"Jalon {marque!r} absent : {serie[-500:]!r}")


def inspecter(out, image, media, banque, fd, cas, controles, observation=None, prevol=None, video=False, mode_video=None, controleur_video="VGA", collecte_qr=False, deux_racines=False,supports=(),collecte_longue=False):
    n, sockets, cores, smt, x2, resolution, couper = CAS[cas]
    topo = f"{n},sockets={sockets},cores={cores},threads={smt}"
    noms = ("NOVA6B_PROGRES", "NOVA6B1_CAL", "NOVA6B1_IRQ", "nova_a8_terminal")
    elf = media / "cargo/x86_64-unknown-none/release/novaos"
    historique = cas == "ancien-irq0"
    # Dans l'ancien binaire le calibrage et ses symboles peuvent être éliminés.
    syms = live.symboles(elf, (noms[0], noms[-1]) if historique else noms)
    acteur = media / "cargo/x86_64-unknown-none/release/inventaire"
    entree, va, code = programme(acteur)
    with (
        live.machine(
            out,
            image,
            FW,
            banque,
            384,
            topo,
            iommu=True,
            profil_a8=True,
            cpu_model="max,vendor=GenuineIntel," + ("+" if x2 else "-") + "x2apic",
            dimensions=mode_video or resolution,
            controleur_video=controleur_video,
            banque_a8=fd,
            deux_racines=deux_racines,supports=supports,collecte_longue=collecte_longue,
        ) as q,
        debugger() as d,
    ):
        if prevol:
            prevol(q)
        d.sock.settimeout(100)
        gop=None
        if video:
            from modes_console import mesurer as mesurer_gop
            menu_qr = b"cmdline: smp-test sans-qr\n" in (media / "stage/limine.conf").read_bytes()
            if menu_qr and collecte_qr:
                # Sélection opérateur réelle au menu de l'image exacte. Le thread
                # principal attend l'entrée noyau via le débogueur, sans utiliser QMP.
                from concurrent.futures import ThreadPoolExecutor
                def selectionner():
                    attendre(b"Booting automatically", 45)
                    q.call("send-key", keys=[{"type": "qcode", "data": "2"}])
                with ThreadPoolExecutor(max_workers=1) as pool:
                    envoi = pool.submit(selectionner)
                    live.atteindre(d,syms["nova_start"])
                    envoi.result()
            else:
                live.atteindre(d,syms["nova_start"])
            if menu_qr and not collecte_qr:
                nom = "novaos::boot::collecte_pci::REQUEST"
                req = live.symboles(elf, (nom,))[nom]
                require(live.gmem(d,req+40,8) == bytes(8), "Collecte EFI active sans sélection")
            symbol=live.symboles(elf,("novaos::boot::FRAMEBUFFER",))["novaos::boot::FRAMEBUFFER"]
            gop=mesurer_gop(d,symbol,live.gmem)
        if collecte_qr:
            require(video, "Extraction PCI à nova_start requise")
            nom="novaos::boot::collecte_pci::REQUEST"
            req=live.symboles(elf,(nom,))[nom]
            adresse_collecte,=struct.unpack("<Q",live.gmem(d,req+40,8))
            hdr=live.gmem(d,adresse_collecte,16)
            taille,perte=struct.unpack_from("<II",hdr,8)
            require(hdr[:8]==b"NVPCID01" and not perte and 16<=taille<=(1<<20)+16,"Remise PCI brute")
            raw=b"".join(live.gmem(d,adresse_collecte+i,min(512,taille-i)) for i in range(0,taille,512))
            Path("remise-pci.bin").write_bytes(raw)
        live.atteindre(d, syms["novaos::main_thread"])
        sata = q.stats()
        start = live.state(q)
        require(controles()["exceptions"] == EXCEPTIONS, "Initialisation OVMF")
        original = masque(q)
        if couper:
            require(original & 1 == 0, "IRQ0 masquée avant injection")
            regler(q, original | 1)
        # Tous les processus de l'inventaire ont le même point d'entrée.
        live.atteindre(d, entree)

        def lire(sym, n):
            return list(struct.unpack(f"<{n}Q", live.gmem(d, syms[sym], 8 * n)))

        progres = lire(noms[0], 5)
        registres = [moniteur(q, "info registers", i) for i in range(n)]
        acteurs = [
            i
            for i, regs in enumerate(registres)
            if "CPL=3" in regs and re.search(f"RIP=0*{entree:x} ", regs)
        ]
        require(
            len(acteurs) == 1,
            "Gestionnaire CPL3 absent ou ambigu : "
            + str(
                [
                    [line for line in regs.splitlines() if "RIP=" in line]
                    for regs in registres
                ]
            ),
        )
        charge = b"".join(
            live.gmem(d, va + i, min(1024, len(code) - i))
            for i in range(0, len(code), 1024)
        )
        require(charge == code, "Octets du gestionnaire")
        preuve = {
            "topologie": topo,
            "cpu_demande_x2apic": x2,
            "imr_initial": original,
            "imr_au_gestionnaire": masque(q),
            "progression_au_gestionnaire": progres,
            "cpl": 3,
            "cpu_gestionnaire": acteurs[0],
            "texte_gestionnaire": h(charge),
            "sata_entree_tache": sata,
        }
        if historique:
            require(progres == [2, 1, 1, 0, 0], "Témoin ancien différent")
            q.call("cont")
            attendre(b"A8 VT-d")
            # Le fils doit avoir quitté Ring 3. Observer ensuite deux fois
            # la même attente au repos, avant de rendre uniquement IRQ0.
            time.sleep(1)
            echantillons = []
            for _ in range(2):
                q.call("stop")
                lignes = lire_serie()
                require(
                    b"A8 PCI " not in lignes and b"A8 VERDICT" not in lignes,
                    "Ancien déjà terminé",
                )
                echantillons.append(
                    {
                        "progres": lire(noms[0], 5),
                        "journal": h(lignes),
                        "cpu0": moniteur(q, "info registers").splitlines()[4:9],
                    }
                )
                q.call("cont")
                time.sleep(1)
            q.call("stop")
            require(
                echantillons[0]["journal"] == echantillons[1]["journal"],
                "Ancien progresse",
            )
            preuve["avant_retablissement"] = echantillons
            regler(q, original)
        else:
            cal = lire(noms[1], 18)
            require(
                progres[1:3] == [(1 << n) - 1] * 2
                and cal[3:5] == [5, 0]
                and cal[15] >= 2,
                "Admission avant horloge ou CPU prêts",
            )
            require(cal[0] == (2 if x2 else 1), "Mode APIC effectif")
            ids = [
                q.call("qom-get", path=c["qom-path"], property="apic-id")
                for c in q.call("query-cpus-fast")
            ]
            require(
                len(set(ids)) == n
                and (cas != "discontinu" or sorted(ids) != list(range(n))),
                "Topologie APIC du banc",
            )
            preuve.update(calibrage=cal, apic=ids)
        q.call("cont")
        if collecte_qr:
            # La remise EFI peut être complétée par les observations du noyau.
            premiere=attendre(b"NVQR 1/")
            m=re.search(rb"NVQR 1/([0-9]+)",premiere)
            require(m is not None,"Nombre de pages optiques")
            total=int(m.group(1))
            if b"NVPLAN " in premiere:
                require(0<total<=((1<<20)+815)//800,"Bornes de planche")
                require(not collecte_longue or taille>29*480,"Collecte longue trop courte")
                attendre(b"A8 VERDICT PASSIF OK")
                q.call("screendump", filename="qr-0001.ppm")
            else:
                require((taille+479)//480<=total<=((1<<20)+16+479)//480,"Bornes du flux optique")
                require(not collecte_longue or total>=30,"Collecte longue inférieure à trente pages")
                for i in range(1,total+1):
                    attendre(f"NVQR {i}/{total}".encode())
                    q.call("screendump", filename=f"qr-{i:04d}.ppm")
        log = attendre(b"A8 VERDICT PASSIF OK")
        time.sleep(0.25)
        q.call("stop")
        q.call("screendump", filename="ecran.ppm")
        require(
            live.state(q) == start and q.stats() == sata, "PCI, VT-d ou SATA modifié"
        )
        require(
            all(Path(p).stat().st_size == 24 for p in ("intel.pcap", "inconnu.pcap")),
            "Trame Ethernet",
        )
        lignes = [
            l
            for l in log.decode("ascii", "replace").splitlines()
            if l.startswith("A8 ")
        ]
        require(
            "A8 VT-d : unite candidate partagee avec le stockage" in lignes,
            "Classe PCI SATA ou association au remappeur incorrecte",
        )
        require(
            any("8086:10d3 e1000e 82574L" in l for l in lignes)
            and any("8086:100e aucun" in l for l in lignes)
            and any("Ring 3 : 1 | actifs : 0" in l for l in lignes),
            "Sélection passive",
        )
        regs = [moniteur(q, "info registers", c) for c in range(n)]
        require(
            "HLT=1" in regs[0] and (historique or all("HLT=1" in r for r in regs)),
            "CPU non arrêté",
        )
        require(
            any(
                l.startswith(
                    "A8 Secure Boot "
                    + ("actif" if cas == "actif" else "inactif")
                    + " |"
                )
                for l in lignes
            ),
            "Profil Secure Boot effectivement remis",
        )
        preuve.update(
            journal=lignes,
            sata_arret=q.stats(),
            imr_terminal=masque(q),
            cpu_hlt=["HLT=1" in r for r in regs],
            pcaps=[24, 24],
            ppm=h(Path("ecran.ppm").read_bytes()),
        )
        if gop is not None:
            selection=[gop["largeur"],gop["hauteur"]]
            natif=gop["natif"]
            cible=list(mode_video or ())
            if natif in gop["modes"]:
                require(selection==natif,"Mode natif disponible")
            elif cible in gop["modes"]:
                require(selection==cible,"Mode GOP demandé disponible")
            else:
                require(selection[0]*selection[1]==max(w*h for w,h in gop["modes"]),
                        "Mode maximal compatible du banc")
            require(Path("ecran.ppm").read_bytes().split(b"\n",2)[1] ==
                    f"{selection[0]} {selection[1]}".encode(),"GOP et capture divergents")
            preuve["gop"]=dict(gop,controleur=controleur_video)
        if observation is not None:
            preuve["confinement"] = observation(q, start, lignes)
        return preuve


@contextmanager
def debugger():
    d = live.Debug()
    try:
        yield d
    finally:
        d.sock.close()


def points_efi(root):
    # Localisations de calibration uniquement. observer() vérifie les octets PE et EFI_SYSTEM_TABLE.
    points = {
        json.loads(
            (live.NOVA / "docs/validation/a8-developpement-physique" / p).read_bytes()
        )["entree"]
        for p in ("actif.json", "inactif.json")
    }
    for p in root.glob("*/*/serie.log"):
        serie = re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]", b"", p.read_bytes())
        m = re.search(rb"NOVA8 EFI entree=(0x[0-9a-fA-F]+)", serie)
        if m:
            points.add(int(m[1], 16))
    return tuple(sorted(points))


def mesurer(root, cas, essai, *, image_inactive=CANDIDAT, observation=None, temoin_mmio=False, prevol=None, video=False, mode_video=None, controleur_video="VGA", collecte_qr=False, deux_racines=False, fixtures_collecte=False,supports=(),collecte_longue=False):
    require(re.fullmatch(r"[a-z0-9-]+", essai) is not None, "Nom essai")
    mode = "actif" if cas in ("actif", "efi-actif") else "inactif"
    banque = verifier_chemins(root, mode)
    ref = originaux()
    initial = records(ref[mode])
    historique = cas == "ancien-irq0"
    if temoin_mmio:
        require(
            root.name == "vtd-mmio-physique"
            and mode == "inactif"
            and not historique
            and not cas.startswith("efi-")
            and callable(prevol),
            "Le témoin MMIO exige le prévol du banc noyau inactif",
        )
    media = root / ("ancien" if historique else "temoin" if temoin_mmio else "fixtures" if fixtures_collecte else "final")
    img = (
        root.parent.parent
        / "OS-archives/a8-developpement-physique/novaos-a8-developpement-4005560320.img"
        if historique
        else root / (media.name+".img")
    )
    attendu = IMAGE if historique else (image_inactive if mode == "inactif" else CANDIDAT)
    stage=media/"stage"
    if mode_video is not None:
        require(video and mode=="inactif" and not temoin_mmio and cas=="mono", "Profil des modes GOP")
        largeur,hauteur=mode_video
        stage=root/"modes"/f"{largeur}x{hauteur}"
        img=stage.with_suffix(".img")
    require(
        img.stat().st_size == (68<<20 if mode_video else 4005560320)
        and verifier(img, stage) == attendu
        and live.digest(FW) == FW_SHA,
        "Image ou firmware hors campagne",
    )
    run = banque.parent / essai
    if mode == "actif":
        origine = json.loads((banque.parent / "origine.json").read_bytes())[
            "comparaison"
        ]
        db = "737cdddf3f0590e8fb5e25f5179741da8abe5ec2dc913eb17e0c844f19bd0341"
        require(
            origine["variables"]["db"]["apres"] == db
            and origine["ajouts"]
            == ["933e68ab890d50dcaad6d174997b3f425958405df115ab7ec382604855516a5e"],
            "Autorité OVMF du candidat",
        )
    else:
        db = next(h(v[1]) for k, v in initial.items() if k[0] == "db")

    def controle():
        brut = banque.read_bytes()
        etat = records(brut)
        bases = comparer_bases(initial, etat, db)
        require(etat.get(LIMINE) == initial.get(LIMINE), "Écriture de Limine")
        return {
            "bases": bases,
            "fichier": h(brut),
            "exceptions": verifier_journal(brut, bases, LIMINE),
        }

    suivi, verrou = {}, {}
    try:
        with live.qualification(
            root.parent.parent / "OS-worktrees", verrou, action="Régression A8 " + cas
        ):
            before = controle()["fichier"]
            verifier_accord(
                "initialisation-ovmf-a8",
                banque,
                fichier=before,
                firmware=FW_SHA,
                image=attendu,
                essai=str(run),
            )
            with utilisation(
                banque,
                suivi,
                attendu=before,
                inscriptible=True,
                verifier_politique=lambda p: controle(),
            ) as fd:
                if cas.startswith("efi-"):

                    @contextmanager
                    def ouvrir(out, support, nv):
                        require((out, support, nv) == (run, img, banque), "Support EFI")
                        with live.machine(
                            out,
                            support,
                            FW,
                            nv,
                            384,
                            1,
                            iommu=True,
                            profil_a8=True,
                            tcg_threads="single",
                            dimensions=(640, 480),
                            banque_a8=fd,
                        ) as q:
                            yield q

                    def entree():
                        suivi["efi"] = controle()
                        require(
                            suivi["efi"]["exceptions"] == EXCEPTIONS,
                            "Variables de confiance à l’entrée",
                        )

                    preuve = observer(
                        run,
                        media,
                        img,
                        banque,
                        points_efi(root),
                        b"A8 VERDICT PASSIF OK",
                        ouvrir=ouvrir,
                        verifier_efi=entree,
                    )
                    require(
                        suivi["efi"]["fichier"] == controle()["fichier"],
                        "Écriture NVRAM après entrée",
                    )
                else:
                    preuve = inspecter(run, img, media, banque, fd, cas, controle, observation, prevol, video, mode_video, controleur_video, collecte_qr, deux_racines,supports,collecte_longue)
        sauver(run / "resultat.json", dict(image=attendu, cas=cas, **preuve))
    finally:
        require(ref == originaux(), "Magasin original différent")
        sauver(
            banque.parent / (essai + "-controle.json"),
            {
                "banque": suivi,
                "verrou": verrou,
                "originaux": [ARCHIVE_SHA, ARCHIVE_OFF_SHA],
            },
        )


def retirer(root, mode, essai):
    require(
        re.fullmatch(r"[a-z0-9-]+", essai or "") is not None, "Dernier essai requis"
    )
    banque = verifier_chemins(root, mode)
    with live.qualification(
        root.parent.parent / "OS-worktrees", {}, action="Retrait de la copie OVMF"
    ):
        ref = originaux()
        controle = json.loads((banque.parent / (essai + "-controle.json")).read_bytes())
        dernier = controle["banque"]["apres"]
        require(
            not banque.is_symlink()
            and banque.is_file()
            and live.digest(banque) == dernier["fichier"],
            "Identité de la copie au retrait",
        )
        usage = subprocess.run(
            ["/usr/sbin/lsof", "-t", str(banque)], check=False, capture_output=True
        )
        require(
            usage.returncode == 1 and not usage.stdout and not usage.stderr,
            "Copie encore ouverte",
        )
        banque.unlink()
        require(ref == originaux() and not banque.exists(), "Retrait ou originaux")
        sauver(
            banque.parent / "retrait.json",
            {
                "supprime": True,
                "dernier_controle": dernier,
                "originaux": controle["originaux"],
            },
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("racine", type=Path)
    p.add_argument("action", choices=("preparer", "mesurer", "retirer"))
    p.add_argument("profil")
    p.add_argument("essai", nargs="?")
    a = p.parse_args()
    root = a.racine.resolve(strict=True)
    if a.action == "preparer":
        preparer(root, a.profil)
    elif a.action == "retirer":
        retirer(root, a.profil, a.essai)
    else:
        mesurer(root, a.profil, a.essai or a.profil)
