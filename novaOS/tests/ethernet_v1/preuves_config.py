"""Assembler et relire les consoles, les captures des deux liens et les preuves DMA du profil NCFG."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

from cycle_vie import domaines_arm
from config_console import verify_addresses
from pair_tcp import expected_retained
from port_qemu import vtd_trafic
from preuves_socle import NOVA, digest, public_bytes, summary_bytes, write_archive
from preuves_tcp import metric
from relire_config import verify as verify_routing
from relire_ipv4 import require, timed_frames
from relire_socle import verify as verify_ip, verify_legacy
from relire_tcp import verify as verify_tcp
from relire_udp import verify as verify_udp
from sdk_udp import package_bytes

BASE = "396b6ae51be8f6557d9b080a284404fd081cbac6"
DEFAULT = NOVA / "docs/validation/reseau-configurable"
CASES = ("config4", "config6", "config-shell", "config-shell-fr", "config-shell-icmp",
         "reseau", "udp", "tcp4", "historique-88b5")
ARCHS = ("q35", "arm")
FILES = ("serie.log", "pair.pcap.gz", "arriere.pcap.gz", "qemu.trace", "reset.json", "fin.json",
         "tables.json", "tcp.json", "udp.json", "echo.json")
KEYS = ("arch","elf","qemu","cpu_qemu","trames_invite_vers_pair","trames_pair_vers_invite",
        "dma","preuve_qi","temoin_q35","domaines","stockage_arm","volume_relu_identique","commandes",
        "elf_relu_esp","firmware","limine_arm","modele","nombre_cycles","erreur_pair")


def sources():
    names=set()
    paths=["components", "novaOS/abi", "novaOS/kernel", "novaOS/libs/nova-system", "novaOS/user/ethernet",
           "novaOS/scripts/licences_service.py", "novaOS/tests/ethernet_v1"]
    for command in (["diff","--name-only",BASE],["ls-files","--others","--exclude-standard"]):
        names.update(subprocess.check_output(["git",*command,"--",*paths],text=True,cwd=NOVA.parent).splitlines())
    return {n:digest((NOVA.parent/n).read_bytes()) for n in sorted(names)}


def check(folder, case, arch, report):
    serial=(folder/"serie.log").read_text()
    capture=folder/"pair.pcap.gz"
    if case=="historique-88b5":
        verify_legacy(capture)
        return {"historique":True}
    result={}
    if case in ("config4","config6"):
        result.update(verify_routing(folder,case))
        require("NC ephemeral port released and reused" in serial and "NC A routes verified" in serial and "NC A simultaneous UDP/TCP" in serial,
                "témoin de l'application après les refus et la réception UDP")
    elif case.startswith("config-shell"):
        require("nsh> netctl --version" in serial and "nsh> exit" in serial, "transcription du terminal")
        if case == "config-shell-icmp":
            verify_addresses(capture)
        else:
            require(not list(timed_frames(capture)), "silence du lien pendant la configuration")
        if case != "config-shell-fr":
            require(len(report["commandes"]) == 11 and "2001:db8:1::4/125" in serial
                    and "198.51.100.0/24 via 192.0.2.3" in serial, "console anglaise")
        else:
            require(len(report["commandes"]) == 12 and "Consulter ou configurer" in serial
                    and "erreur : argument invalide (3)" in serial and "erreur : accès refusé (5)" in serial
                    and serial.count("net1 192.0.2.1/29  génération 1") == 2
                    and "2001:db8:2::/64 via 2001:db8:1::3 net1" in serial
                    and "net1 192.0.2.4/29  génération 3" in serial, "manuel français, refus et atomicité")
        result["commandes"]=report["commandes"]
    elif case=="reseau":
        verify_ip(capture)
    elif case=="udp":
        verify_udp(capture)
    else:
        verify_tcp(capture)
    if case.startswith("config") or case=="tcp4":
        require("TCP applications=[Exit(0), Exit(0)]" in serial and
                "materiel=Ok(()) retrait=Ok(0) acteurs=[Exit(0), Exit(0), Exit(0)]" in serial and
                "deux racines fermees" in serial,"arrêt et révocation")
        invalid,requests,segments=map(int,metric(r"TCP invalides=(\d+) requetes_ipc=(\d+) segments_rx=(\d+)",serial))
        result.update(requetes_app=requests, invalides=invalid, segments_rx=segments)
        # Le noyau relève le témoin mémoire lors de la première publication Ethernet.
        if not case.startswith("config-shell"):
            result["memoire_sessions"]=int(metric(r"TCP memoire_sessions=(\d+)",serial))
        app=metric(r"TCP IPC A=(\[[\d, ]+\]) B=(\[[\d, ]+\])",serial)
        actors=metric(r"ETH3 IPC colonnes=send,receive,put,take,features,autres client=(\[[\d, ]+\]) service=(\[[\d, ]+\]) pilote=(\[[\d, ]+\])",serial)
        result["ipc"]={k:json.loads(v) for k,v in zip(("app_A","app_B","ip","ethernet","pilote"),(*app,*actors))}
        if arch=="arm":
            domains=domaines_arm(folder,expected_retained(serial))
            require(summary_bytes(domains)==summary_bytes(report["domaines"]),"permissions IOMMU et reçus Arm")
            result["slots_quarantaine"]=domains["slots_retenus"]
    if arch=="q35":
        witness=report["temoin_q35"]
        require(vtd_trafic(folder)==report["dma"] and not report["dma"]["bme_final"] and
                report["preuve_qi"]["racine_vide"] and witness["intact"] and
                witness["lectures"]==witness["ecritures"]==0 and witness["sha256_avant"]==witness["sha256_apres"],
                "VT-d et témoin SATA")
        result["stockage"]=witness
    else:
        require(report["volume_relu_identique"], "relecture du témoin Arm")
        result["stockage"] = {"volume_relu_identique": True}
        if case.startswith("config") or case == "tcp4":
            storage = report["stockage_arm"]
            require(storage["octets_ecrits"] == storage["ecritures"] == 0, "compteurs bloc Arm")
            result["stockage"].update(storage)
    returned=tuple(map(int,metric(r"RESEAU fermeture credits=(\d+) rx=(\d+) rendus=(\d+) tx_complets=(\d+)",serial)))
    # Le scénario historique « reseau » injecte aussi deux trames rejetées au filtre Ethernet.
    admitted = report["trames_pair_vers_invite"] - (2 if case == "reseau" else 0)
    require(returned == (8, admitted, admitted, report["trames_invite_vers_pair"]),
            f"{case}/{arch} : crédits, restitution RX et complétions TX")
    result["fermeture"]=list(returned)
    return result


def collect(root, dest):
    members={}
    profiles={}
    for case in CASES:
        for arch in ARCHS:
            name=f"{case}/{arch}"
            if case in ("config-shell-fr","config-shell-icmp"):
                run = "operateur" if case == "config-shell-fr" else "sonde"
                folder = root / run / "config-shell" / arch / "observation"
            else:
                folder = root / "final" / name / "observation"
            report=json.loads((folder/"campagne.json").read_bytes())
            build=json.loads((folder.parent/"construction.json").read_bytes())
            require(report["succes"] and report["liberation"] and report["arch"]==arch and
                    report["elf"]==build["elf"]==digest((folder/"novaos.elf").read_bytes()),name)
            meta={k:report[k] for k in KEYS if k in report}
            profiles[name]=check(folder,case,arch,meta)
            members[f"{name}/campagne.json"]=summary_bytes(meta)
            members[f"{name}/construction.json"]=summary_bytes(build)
            for filename in FILES:
                file=folder/filename
                if file.is_file():
                    members[f"{name}/{filename}"]=public_bytes(filename,file.read_bytes())
    members["sources-sur-base.json"]=summary_bytes(sources())
    for arch in ("aarch64","x86_64"):
        members[f"hotes/{arch}.log"]=(root/"hotes"/f"{arch}.log").read_bytes()
        link = (root / "sdk" / f"{arch}.log").read_bytes()
        for filename in ("libnova_system_config.rlib", "app-a.elf", "app-b.elf"):
            expected = digest((root / "sdk" / arch / filename).read_bytes())
            require(f"{expected} {filename}".encode() in link, f"édition de liens {arch}/{filename}")
        members[f"sdk/{arch}.log"] = link
    for name,data in members.items():
        public_bytes(name,data)
    write_archive(dest,members,dict(base=BASE,profils=profiles,
                  membres_sha256={n:digest(data) for n,data in members.items()}))
    package = (root / "sdk/sdk-source.tar.gz").read_bytes()
    require(package == package_bytes(), "archive SDK du test conforme aux sources")
    (dest / "sdk-source.tar.gz").write_bytes(public_bytes("sdk-source.tar.gz", package))
    with (dest / "SHA256SUMS").open("a") as manifest:
        manifest.write(f"{digest(package)}  sdk-source.tar.gz\n")


def tcpdump(folder, profile):
    """Un second décodeur reconstruit les captures depuis des fichiers ordinaires."""
    for stem, count, bad in (("pair", profile["front"], 1), ("arriere", profile["back"], 0)):
        path = folder / f"{stem}.pcap"
        path.write_bytes(gzip.decompress((folder / f"{stem}.pcap.gz").read_bytes()))
        output = subprocess.run(["tcpdump", "-tt", "-nn", "-vv", "-r", str(path)], check=True,
                                capture_output=True, env={**os.environ, "LC_ALL": "C"}).stdout
        require(len(re.findall(rb"^\d+\.\d+ ", output, re.M)) == count and output.count(b"incorrect") == bad,
                f"tcpdump : nombre de trames et erreurs de checksum dans {stem}")


def verify(directory, current=False, external=False):
    summary=json.loads((directory/"resultats.json").read_bytes())
    expected=summary["membres_sha256"]
    seals={name:value for value,name in
           (line.split("  ",1) for line in (directory/"SHA256SUMS").read_text().splitlines())}
    require(set(seals)=={"preuves.tar.gz","resultats.json","sdk-source.tar.gz"} and all(
        digest((directory/n).read_bytes())==v for n,v in seals.items()),"empreintes de livraison")
    seen=set()
    with tempfile.TemporaryDirectory(prefix="nova-net-config-") as tmp:
        root=Path(tmp).resolve()
        with tarfile.open(directory/"preuves.tar.gz") as archive:
            for member in archive:
                p=root/member.name
                require(member.isfile() and member.name in expected and member.name not in seen and
                        p.resolve().is_relative_to(root) and member.size<=16<<20,"membre d’archive")
                data=public_bytes(member.name,archive.extractfile(member).read())
                require(digest(data)==expected[member.name],member.name)
                p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data);seen.add(member.name)
        require(set(expected)==seen and set(summary["profils"])=={f"{c}/{a}" for c in CASES for a in ARCHS},"matrice complète")
        for name,metrics in summary["profils"].items():
            case,arch=name.split("/")
            folder=root/name
            report=json.loads((folder/"campagne.json").read_bytes())
            require(summary_bytes(metrics)==summary_bytes(check(folder,case,arch,report)),name)
            if case in ("config-shell-fr", "config-shell-icmp"):
                original = json.loads((root / "config-shell" / arch / "construction.json").read_bytes())
                repeat = json.loads((folder / "construction.json").read_bytes())
                require(original == repeat and report["elf"] == original["elf"], "même noyau pour les deux dialogues")
            if case in ("config4", "config6") and external:
                tcpdump(folder, metrics)
        for arch in ("aarch64","x86_64"):
            runs = re.findall(r"test result: ok\. (\d+) passed; (\d+) failed", (root/"hotes"/f"{arch}.log").read_text())
            require(runs == [("8","0"),("9","0"),("14","0"),("7","0")], "38 contrôles hôtes par architecture")
        if current:
            require(json.loads((root/"sources-sur-base.json").read_bytes())==sources(),"sources qualifiées")
            require((directory/"sdk-source.tar.gz").read_bytes()==package_bytes(),"sources SDK")
    print(f"{len(summary['profils'])} démarrages, empreintes et captures relus.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--campagne",type=Path)
    cli.add_argument("--preuves",type=Path,default=DEFAULT)
    cli.add_argument("--sources",action="store_true")
    cli.add_argument("--tcpdump",action="store_true",help="relire les huit captures de routage aussi avec tcpdump")
    args=cli.parse_args()
    if args.campagne:collect(args.campagne,args.preuves)
    verify(args.preuves,args.sources,args.tcpdump)
