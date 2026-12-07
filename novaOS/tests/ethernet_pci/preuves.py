"""Conserver la livraison minimale et relire hors VM les images, captures et témoins."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tarfile
import tempfile

NOVA = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NOVA / "boot/diagnostic-5o"), str(NOVA / "tests/ethernet_v1")]
import image5o
import preuves_auto
from preuves_socle import public_bytes
from relire_ipv4 import frames, require, verify as ipv4
from relire_socle import verify_legacy
from relire_tcp import verify as tcp

sys.path.insert(0, str(NOVA / "boot/diagnostic-5m"))
from image import pe_info

DEST = NOVA / "docs/validation/ethernet-physique"
IMAGE = "novaos-ethernet-x86_64-68mio.img.gz"
BASE = "48f4367cefcf1d483a1f46a85c1c5d679702f85c"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def charger(path):
    return json.loads(path.read_bytes())


def livrer(root, dest):
    dest.mkdir(parents=True, exist_ok=True)

    def garder(src, dst, compresser=False):
        path = dest / dst
        path.parent.mkdir(parents=True, exist_ok=True)
        content = (root / src).read_bytes()
        if src.startswith("hotes/") and src.endswith(".txt"):
            content = content.strip(b"\r\n") + b"\n"
        if compresser:
            content = gzip.compress(content, compresslevel=9, mtime=0)
        public_bytes(dst, content)
        path.write_bytes(content)

    media = "novaos-ethernet-x86_64.img"
    reconstructions = {}
    for campagne in ("media", "media-bis"):
        with (root / campagne / media).open("rb") as f:
            reconstructions[campagne] = hashlib.file_digest(f, "sha256").hexdigest()
    require(len(set(reconstructions.values())) == 1, "double construction")
    require(
        charger(root / "media/image.json") == charger(root / "media-bis/image.json"),
        "double manifeste",
    )
    garder("media/" + media, IMAGE, True)
    garder("media/image.json", "image.json")
    (dest / "reproductibilite.json").write_text(
        json.dumps(reconstructions, indent=2) + "\n"
    )
    for src, dst in (
        ("acteurs/invite", "modeles/invite"),
        ("controleur/integre", "82574/integre"),
        ("froid/82574", "82574/froid"),
        ("demarrage-final/live", "efi/live"),
        ("deux-familles/live", "efi/deux-familles"),
        ("refus-final/refus", "efi/refus"),
    ):
        garder(src + ".json", dst + ".json")
    for src, dst in (("controleur", "integre"), ("froid", "froid")):
        garder(src + "/pair.pcap", "82574/" + dst + ".pcap.gz", True)
        garder(src + "/compteurs-qmp.jsonl", "82574/" + dst + "-qmp.jsonl.gz", True)
    garder("controleur/irq.log", "82574/intx.log")
    garder(
        "deux-familles/verification/hors-famille.pcap", "efi/hors-famille.pcap.gz", True
    )
    for src, dst in (
        ("demarrage-final/verification", "standard"),
        ("deux-familles/verification", "deux-familles"),
        ("refus-final/firmware", "repli"),
        ("refus-final/alx", "refus-alx"),
        ("refus-final/e1000e", "refus-e1000e"),
    ):
        garder(src + "/compteurs-qmp.jsonl", f"efi/{dst}-qmp.jsonl.gz", True)
        if dst != "repli":
            garder(src + "/transactions.log", f"efi/{dst}-transactions.log")
        garder(src + "/ecran.ppm", f"efi/{dst}.ppm.gz", True)
    garder("admission/secure-boot.json", "efi/secure-boot.json")
    for cas in ("initial", "autorise", "modifie"):
        source = root / "admission" / cas
        garder(
            f"admission/{cas}/compteurs-qmp.jsonl",
            f"efi/secure-{cas}-qmp.jsonl.gz",
            True,
        )
        if cas == "autorise":
            garder(
                f"admission/{cas}/transactions.log",
                "efi/secure-autorise-transactions.log",
            )
        else:
            lignes = (source / "serie.log").read_bytes().splitlines()
            utiles = [
                l.decode("ascii", errors="replace")
                for l in lignes
                if (
                    b"USB" in l
                    and (b"Access Denied" in l or b"Security Violation" in l)
                )
                or (b"Sata(" in l and b"Not Found" in l)
                or b"No bootable option" in l
            ]
            require(len(utiles) >= 3, "trace du rejet UEFI")
            chemin = dest / "efi" / f"secure-{cas}-refus.txt"
            chemin.write_bytes(
                public_bytes(chemin.name, ("\n".join(utiles) + "\n").encode())
            )
    for host in ("aarch64", "x86_64"):
        for name in ("validation.txt", "catalogue.txt"):
            p = f"hotes/{host}/{name}"
            garder(p, p)
    for name in ("SHA256SUMS", "resultats.json", "sdk-source.tar.gz", "preuves.tar.gz"):
        garder("preuves-reseau/" + name, "virtio/" + name)
    origines = {}
    for cas in (*preuves_auto.CASES, "tcp6", "historique-88b5"):
        for arch in ("q35", "arm"):
            relatif = f"{cas}/{arch}"
            observation = root / "regression/invites" / relatif / "observation"
            resultat = charger(observation / "campagne.json")
            require(
                resultat["succes"] and "liberation" in resultat,
                "campagne incomplète " + relatif,
            )
            origines[relatif] = {
                k: resultat[k] for k in ("commit_sources", "elf", "modele")
            }
            origines[relatif]["capture"] = digest(
                (observation / "pair.pcap.gz").read_bytes()
            )
    (dest / "virtio/origines.json").write_text(
        json.dumps(origines, indent=2, sort_keys=True) + "\n"
    )
    for cas in ("tcp6", "historique-88b5"):
        for arch in ("q35", "arm"):
            for name in ("campagne.json", "pair.pcap.gz"):
                garder(
                    f"regression/invites/{cas}/{arch}/observation/{name}",
                    f"virtio/{cas}/{arch}/{name}",
                )
    payload = sorted(
        p
        for p in dest.rglob("*")
        if p.is_file()
        and p.relative_to(dest).as_posix()
        not in ("SHA256SUMS", "README.md", "README.en.md")
    )
    (dest / "SHA256SUMS").write_text(
        "".join(
            f"{digest(p.read_bytes())}  {p.relative_to(dest).as_posix()}\n"
            for p in payload
        )
    )


def verifier_image(dest):
    image = charger(dest / "image.json")
    require(
        charger(dest / "reproductibilite.json")
        == dict.fromkeys(("media", "media-bis"), image["sha256"]),
        "deux constructions du candidat livré",
    )
    with gzip.open(dest / IMAGE, "rb") as archive, tempfile.TemporaryFile() as f:
        shutil.copyfileobj(archive, f)
        require(f.tell() == image["octets"] == 68 << 20, "capacité de livraison")
        f.seek(0)
        require(
            hashlib.file_digest(f, "sha256").hexdigest() == image["sha256"],
            "image brute",
        )
        f.seek(0)
        raw = f.read()
        esp = image5o.geometry(raw)["NOVAOS"]
        pe = image5o.fat_files(raw, esp, "NOVAOS")["EFI/BOOT/BOOTX64.EFI"]
        require(digest(pe) == image["efi"], "identité du PE")
        image5o.verifier(f, len(raw), pe)
    for driver, hashes in image["pilotes"].items():
        identity = hashlib.sha256(("org.novaos.lab." + driver).encode()).digest()[:16]
        prefix = b"NovaOS/ELF/pkg01" + identity
        require(pe.count(prefix) == 1, "paquet unique du pilote")
        start = pe.index(prefix)
        (header,) = struct.unpack_from("<I", pe, start - 4)
        member = start + len(prefix) + 8
        require(pe[member : member + 7] == b"\x06pilote", "membre ELF")
        (length,) = struct.unpack_from("<I", pe, member + 7)
        data = start + header + 64
        require(
            pe[data : data + 4] == b"\x7fELF"
            and digest(pe[data : data + length]) == hashes["elf"],
            driver,
        )
        require(
            digest(pe[start - 4 : data + length]) == hashes["paquet"],
            "paquet " + driver,
        )
    boot = charger(dest / "efi/secure-boot.json")
    diff = boot["comparaison"]
    raw_5o = NOVA / "docs/validation/diagnostic-uefi-5o/magasin-ovmf-test.fd.gz"
    require(
        digest(raw_5o.read_bytes()) == boot["magasin_5o_gz"]
        and digest(gzip.decompress(raw_5o.read_bytes())) == diff["original"],
        "source OVMF",
    )
    require(
        boot["image"] == image["sha256"]
        and boot["efi"] == image["efi"]
        and diff["ajouts"] == [pe_info(pe)["authenticode"]],
        "unique empreinte autorisée",
    )
    require(
        {k for k, v in diff["variables"].items() if v["avant"] != v["apres"]} == {"db"}
        and all(
            all(v[k] for k in ("PK", "KEK", "dbx", "db"))
            for v in boot["apres_arret"].values()
        ),
        "variations de la politique",
    )
    mutation = bytearray(pe)
    changement = boot["substitution"]
    mutation[changement["offset"]] ^= 1
    require(
        digest(mutation) == changement["sha256"]
        and pe_info(mutation)["authenticode"]
        == changement["authenticode"]
        != diff["ajouts"][0],
        "binaire de substitution",
    )
    for nom in ("original", "refus_substitution"):
        r = boot[nom]
        require(
            r["refus_ovmf"]
            and r["repli_sata"]
            and r["disque_intact"]
            and r["apres"]["wr_bytes"] == 0,
            "refus firmware " + nom,
        )
    admis = boot["admission"]
    require(
        admis["arret"]
        and admis["disque_intact"]
        and admis["entree"] == admis["fin"]
        and any("Secure Boot actif" in l for l in admis["journal"]),
        "admission du PE sous OVMF",
    )
    return image


def verifier_82574(dest, image):
    emu = charger(dest / "82574/integre.json")
    froid = charger(dest / "82574/froid.json")
    require(
        emu["elf"] == image["pilotes"]["e1000e"]["elf"] and emu["base"] == BASE,
        "ELF lancé",
    )
    require(
        emu["permission_pages"] == {"R": 128, "W": 128, "RW": 2}
        and emu["pages_dma_retenues"] == 258,
        "confinement",
    )
    require(
        emu["sata_tables_avant"] == emu["sata_tables_apres"]
        and emu["sata_feuilles"] == 0,
        "domaine SATA",
    )
    require(
        emu["interne_delta"] == {"rd_bytes": 0, "wr_bytes": 0, "flush": 0}, "E/S SATA"
    )
    require(
        emu["rx_encore_postes"] == 8 and emu["tx"] == emu["rx"] == 36,
        "fermeture sous charge",
    )
    trace = (dest / "82574/intx.log").read_text()
    for level in (0, 1):
        count = trace.count(f"IRQ line state: {level}")
        require(count > 0 and count == emu["intx"][f"niveau_{level}"], "INTx")
    for mode, record in [("integre", emu), ("froid", froid)]:
        capture = dest / "82574" / f"{mode}.pcap.gz"
        require(
            digest(gzip.decompress(capture.read_bytes())) == record["pcap_sha256"],
            "capture du pair",
        )
        traffic = list(frames(capture))
        if mode == "integre":
            require(
                len(traffic) == 72 and sum(map(len, traffic[::2])) == emu["octets_tx"],
                "nombre et volume de trames",
            )
            for i, (tx, rx) in enumerate(zip(traffic[::2], traffic[1::2])):
                pos = 15 if i < 16 else 18
                require(
                    tx[:14] == bytes.fromhex("024e5600000152540012345688b5")
                    and len(tx) in (60, 1514),
                    "TX",
                )
                require(
                    rx
                    == tx[6:12]
                    + tx[:6]
                    + tx[12:pos]
                    + bytes(b ^ 0xA5 for b in tx[pos:]),
                    "charge reçue",
                )
        else:
            a = bytes.fromhex("020000000001")
            b = bytes.fromhex("020000000002")
            et = bytes.fromhex("88b5")
            require(
                traffic
                == [
                    b + a + et + bytes(range(42, 142)),
                    a + b + et + bytes(range(100, 200)),
                ],
                "échange à froid",
            )
            require(
                froid["reset_mac"]
                and froid["pages_restituees"] == 0
                and froid["lectures"] == froid["ecritures"] == 0,
                "reset",
            )


def verifier_io(dest):
    """Relire les compteurs QMP bruts du disque interne, indépendamment des bilans."""
    for path in sorted(dest.rglob("*-qmp.jsonl.gz")):
        releves = []
        with gzip.open(path) as journal:
            for ligne in journal:
                disques = [
                    d["stats"]
                    for d in json.loads(ligne)
                    if d.get("device") == "interne"
                ]
                require(len(disques) == 1, "disque témoin manquant ou ambigu")
                releves.append(
                    tuple(
                        disques[0][k]
                        for k in (
                            "rd_operations",
                            "rd_bytes",
                            "wr_operations",
                            "wr_bytes",
                            "flush_operations",
                        )
                    )
                )
        require(releves and releves[0] == (0, 0, 0, 0, 0), "état initial QMP")
        if path.parent.name == "82574":
            require(
                releves == [(0, 0, 0, 0, 0)] * 2, "E/S pendant le parcours du pilote"
            )
        elif path.name.startswith(("repli-", "secure-initial-", "secure-modifie-")):
            require(
                len(releves) == 2
                and releves[-1][:2] > (0, 0)
                and releves[-1][2:] == (0, 0, 0),
                "repli firmware",
            )
        else:
            require(
                len(releves) == 3
                and releves[1] == releves[2]
                and releves[-1][2:] == (0, 0, 0),
                "intervalle du premier EFI",
            )


def relire(dest):
    fichiers = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file()}
    fichiers.difference_update({"SHA256SUMS", "README.md", "README.en.md"})
    for line in (dest / "SHA256SUMS").read_text().splitlines():
        value, name = line.split("  ", 1)
        path = (dest / name).resolve(strict=True)
        require(
            name in fichiers
            and dest.resolve() in path.parents
            and digest(path.read_bytes()) == value,
            "empreinte " + name,
        )
        fichiers.remove(name)
    require(not fichiers, "fichiers absents du manifeste")
    image = verifier_image(dest)
    verifier_82574(dest, image)
    verifier_io(dest)
    guest = charger(dest / "modeles/invite.json")
    require(
        all(
            guest["images"][k + ".elf"] == v["elf"] for k, v in image["pilotes"].items()
        ),
        "ELF des modèles",
    )
    journal = guest["journal"]
    require(
        sum("trames=288 restitution_CPU=OK" in l for l in journal) == 6
        and sum("derives_inutilisables=6 restitution_CPU=OK" in l for l in journal)
        == 8,
        "parcours invités",
    )
    live = charger(dest / "efi/live.json")
    multi = charger(dest / "efi/deux-familles.json")
    require(
        multi["image"] == image["sha256"]
        and multi["arret"]
        and multi["disque_intact"]
        and multi["avant"] == multi["apres"]
        and len(multi["cartes"]) == 2
        and any(
            "8086:100e rev 03 | profil inconnu | activation refusee" in l
            for l in multi["cartes"]
        )
        and any(
            "82574L ELF verifie, laboratoire | activation refusee" in l
            for l in multi["cartes"]
        )
        and multi["trames_hors_famille"] == 0
        and not list(frames(dest / "efi/hors-famille.pcap.gz")),
        "deux familles PCI, refus isolé de la carte non prise en charge",
    )
    refus = charger(dest / "efi/refus.json")
    require(
        live["image"] == refus["image"] == image["sha256"]
        and live["arret"]
        and live["disque_intact"],
        "Live USB",
    )
    require(
        live["avant"] == live["apres"]
        and all(v == 0 for k, v in live["trace"].items() if k != "apm_io_write"),
        "observations EFI",
    )
    for family in image["pilotes"]:
        require(
            refus[family]["refus"] == 6
            and refus[family]["arret"]
            and refus[family]["disque_intact"],
            "refus " + family,
        )
    require(
        refus["refus_ovmf"]["refus_ovmf"] and refus["refus_ovmf"]["repli_sata"],
        "repli du firmware",
    )
    preuves_auto.replay(dest / "virtio", False, True)
    origines = charger(dest / "virtio/origines.json")
    profils = {
        f"{cas}/{arch}"
        for cas in (*preuves_auto.CASES, "tcp6", "historique-88b5")
        for arch in ("q35", "arm")
    }
    require(set(origines) == profils, "quatorze origines VirtIO")
    revisions = {v["commit_sources"] for v in origines.values()}
    require(
        len(revisions) == 1 and re.fullmatch("[0-9a-f]{40}", next(iter(revisions))),
        "révision commune VirtIO",
    )
    with tarfile.open(dest / "virtio/preuves.tar.gz") as archive:
        for cas in preuves_auto.CASES:
            for arch in ("q35", "arm"):
                nom = f"{cas}/{arch}"
                meta = json.load(archive.extractfile(nom + "/campagne.json"))
                pcap = archive.extractfile(nom + "/pair.pcap.gz").read()
                require(
                    all(meta[k] == origines[nom][k] for k in ("elf", "modele"))
                    and digest(pcap) == origines[nom]["capture"],
                    "origine " + nom,
                )
    for arch in ("q35", "arm"):
        for cas, reader in [("tcp6", tcp), ("historique-88b5", verify_legacy)]:
            p = dest / "virtio" / cas / arch
            report = charger(p / "campagne.json")
            origine = origines[f"{cas}/{arch}"]
            require(
                report["succes"]
                and all(
                    origine[k] == report[k] for k in ("commit_sources", "elf", "modele")
                )
                and digest((p / "pair.pcap.gz").read_bytes()) == origine["capture"]
                and "liberation" in report,
                "profil " + cas,
            )
            if cas == "historique-88b5":
                ipv4(p / "pair.pcap.gz")
            reader(p / "pair.pcap.gz")
    print(
        "Image, ELF, 14 scénarios de pilotes, deux captures 82574L, refus EFI et 14 profils VirtIO vérifiés."
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--campagne", type=Path)
    cli.add_argument("--preuves", type=Path, default=DEST)
    args = cli.parse_args()
    if args.campagne:
        livrer(args.campagne, args.preuves)
    relire(args.preuves)
