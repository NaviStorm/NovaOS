"""Assembler ou vérifier hors ligne les preuves TCP IPv4/IPv6 et les non-régressions."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

from cycle_vie import domaines_arm
from pair_tcp import expected_retained
from port_qemu import vtd_trafic
from preuves_socle import NOVA, digest, public_bytes, replay, summary_bytes, write_archive
from relire_ipv4 import STATION, frames, require
from relire_socle import verify as verify_ip
from relire_tcp import verify as verify_tcp
from relire_udp import verify as verify_udp

DEST = NOVA / "docs/validation/tcp-natif"
BASE = "8e9377945125e0718e36e6c7e00efd135fb5b013"
CASES = ("tcp4", "tcp6", "udp", "reseau")
PROFILES = {f"{case}/{arch}" for case in CASES for arch in ("q35", "arm")}
FILES = ("campagne.json", "serie.log", "pair.pcap.gz", "qemu.trace", "reset.json",
         "fin.json", "tables.json", "tcp.json", "udp.json", "echo.json")
HEADER = ("frame", "offset_us", "ip", "sport", "dport", "seq", "ack", "flags", "window", "data_bytes")

def source_hashes():
    repo = NOVA.parent
    roots = ["novaOS/" + r for r in ("abi", "kernel", "libs/nova-system", "user/ethernet", "tests/ethernet_v1")]
    names = set()
    for args in (["diff", "--name-only", BASE], ["ls-files", "--others", "--exclude-standard"]):
        names.update(subprocess.check_output(["git", *args, "--", *roots], cwd=repo, text=True).splitlines())
    return {n: digest((repo/n).read_bytes()) for n in sorted(names)}

def check(case, capture):
    if case.startswith("tcp"):
        return verify_tcp(capture)
    return (verify_udp if case == "udp" else verify_ip)(capture)

def metric(pattern, text):
    values = re.findall(pattern, text, re.M)
    require(len(values) == 1, pattern)
    return values[0]

def ledger_csv(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return stream.getvalue().encode()

def tcp_result(arch, folder, report):
    serial = (folder / "serie.log").read_text()
    ledger = []
    flows = verify_tcp(folder / "pair.pcap.gz", ledger)
    peer = json.loads((folder / "tcp.json").read_bytes())
    require(len(peer) == 2 and {p["ip"] for p in peer} == {4, 6}, "familles du pair")
    for f in flows:
        p = next(p for p in peer if p["ip"] == f["ip"])
        require(p["finished"] and p["port"] == f["port"] and p["reordered"]
                and p["sha256_received"] == f["sha256_tx"] and p["sha256_sent"] == f["sha256_rx"],
                "contenus du pair et reconstruction indépendante")
        if p["active_guest"]:
            require(p["retransmission_ns"] > 0 and p["invalid_injected"] and p["zero_window"] == "reopened",
                    "chronométrie et incidents du flux actif")
    invalid, calls, segments = map(int, metric(r"TCP invalides=(\d+) requetes_ipc=(\d+) segments_rx=(\d+)", serial))
    require(invalid == 2 and calls > 0 and segments > 0, "traitement des témoins négatifs")
    roots = re.findall(r"TCP application=(\d) pid=(\d+) service=(\d+) racines=2", serial)
    require([r[0] for r in roots] == ["0","1"] and roots[0][1] != roots[1][1] and roots[0][2] == roots[1][2],
            "titulaires et service commun")
    require(f"TCP retrait externe pid={roots[1][1]} deux racines fermees" in serial
            and "TCP applications=[Exit(0), Exit(0)]" in serial
            and "materiel=Ok(()) retrait=Ok(0) acteurs=[Exit(0), Exit(0), Exit(0)]" in serial,
            "révocation et arrêts")
    returned = tuple(map(int, metric(r"RESEAU fermeture credits=(\d+) rx=(\d+) rendus=(\d+) tx_complets=(\d+)", serial)))
    require(returned == (8, report["trames_pair_vers_invite"], report["trames_pair_vers_invite"],
                         report["trames_invite_vers_pair"]), "crédits et descripteurs du port")
    app = metric(r"TCP IPC A=(\[[\d, ]+\]) B=(\[[\d, ]+\])", serial)
    ipc = metric(r"ETH3 IPC colonnes=send,receive,put,take,features,autres client=(\[[\d, ]+\]) service=(\[[\d, ]+\]) pilote=(\[[\d, ]+\])", serial)
    result = dict(flux=flows, pair=peer, refus=invalid, requetes_ipc=calls, segments_rx=segments,
                  memoire_sessions_octets=int(metric(r"TCP memoire_sessions=(\d+)", serial)),
                  ipc={k:json.loads(v) for k,v in zip(("application_a","application_b","ip","ethernet","pilote"), (*app,*ipc))},
                  fermeture=returned)
    if arch == "arm":
        domains = domaines_arm(folder, expected_retained(serial))
        require(summary_bytes(domains) == summary_bytes(report["domaines"]) and report["volume_relu_identique"]
                and report["stockage_arm"]["octets_ecrits"] == report["stockage_arm"]["ecritures"] == 0,
                "domaines Arm, compteurs de stockage et volume")
        result["cadres_retenus_total"] = int(metric(r"cadres_retenus=(\d+)",serial)) if domains["slots_retenus"] else 0
    else:
        tables = json.loads((folder / "tables.json").read_bytes())
        witness = report["temoin_q35"]
        require(vtd_trafic(folder) == report["dma"] and not report["dma"]["bme_final"]
                and tables["entrees"] == {} and tables["iqh"] == tables["iqt"] and report["preuve_qi"]["racine_vide"]
                and witness["intact"] and witness["lectures"] == witness["ecritures"] == 0
                and witness["sha256_avant"] == witness["sha256_apres"], "domaines Q35 et disque témoin")
    return result, ledger_csv(ledger)

def collect(campaign):
    members = {}
    summary = {"base":BASE, "profils":{}, "ipc_colonnes":["send","receive","put","take","features","autres"]}
    for name in sorted(PROFILES):
        case, arch = name.split("/")
        folder = campaign / "final" / name / "observation"
        report = json.loads((folder / "campagne.json").read_bytes())
        build = json.loads((folder.parent / "construction.json").read_bytes())
        require(report["succes"] and report.get("liberation") and report["cas"] == case and report["arch"] == arch
                and digest((folder / "novaos.elf").read_bytes()) == report["elf"] == build["elf"], name)
        meta = {k: report[k] for k in ("arch","elf","qemu","cpu_qemu","trames_invite_vers_pair","trames_pair_vers_invite",
                "temoin_q35","domaines","stockage_arm","volume_relu_identique","preuve_qi","dma") if k in report}
        if case.startswith("tcp"):
            metrics, ledger = tcp_result(arch, folder, report)
            require(len(set(v["sha256"] for v in build["applications"].values())) == 2, "ELF applicatifs distincts")
            meta.update(metrics)
            members[f"{name}/sequences.csv"] = ledger
        else:
            check(case, folder / "pair.pcap.gz")
        summary["profils"][name] = meta
        members[f"{name}/construction.json"] = (folder.parent / "construction.json").read_bytes()
        for f in FILES:
            if (folder/f).is_file():
                members[f"{name}/{f}"] = (folder/f).read_bytes()
    host = campaign / "hotes"
    for arch in ("aarch64","x86_64"):
        tests = host / f"tests-{arch}.log"
        require(re.search(r"test result: ok\. \d+ passed; 0 failed;", tests.read_text()), "suite hôte " + arch)
        members["hotes/" + tests.name] = tests.read_bytes()
        for proto in ("udp","tcp"):
            name = f"sdk-{proto}-{arch}"
            binaries = re.findall(r"^([0-9a-f]{64}) (\S+)$", (host / (name+".log")).read_text(), re.M)
            require({p for _,p in binaries} == {f"libnova_system_{proto}.rlib","app-a.elf","app-b.elf"}, name)
            require(all(digest((host/name/p).read_bytes()) == h for h,p in binaries), name)
            members["sdk/"+name+".txt"] = "".join(f"{h} {p}\n" for h,p in binaries).encode()
        for case in ("tcp4","tcp6"):
            folder = host / f"rpc-pcap-{arch}" / case
            verify_tcp(folder/"pair.pcap.gz")
            for f in ("pair.pcap.gz","service.txt","tcp.json"):
                members[f"hotes/{arch}/{case}/{f}"] = (folder/f).read_bytes()
    for f in ("slirp.log","slirp-version.txt","slirp.pcap"):
        members["interop/"+f] = (host/f).read_bytes()
    require("tx=4099 rx=4099" in members["interop/slirp.log"].decode(), "interopérabilité")
    for case, arch in (("tcp4","q35"),("tcp6","arm")):
        path = campaign / "controle-garde" / case / arch
        if not (campaign / "controle-garde").exists():
            continue
        serial = (path/"observation/serie.log").read_text()
        require("materiel=Err(3)" in serial, "contre-exemple de l'ancienne garde")
        capture = path/"observation/pair.pcap.gz"
        require(all(not (f[12:14] == b'\x08\x00' and f[23] == 6 or f[12:14] == b'\x86\xdd' and f[20] == 6)
                    for f in frames(capture) if f[6:12] == STATION), "TCP transmis par l'ancienne garde")
        for f in ("serie.log","pair.pcap.gz"):
            members[f"ancienne-garde/{arch}/{f}"] = (path/"observation"/f).read_bytes()
        members[f"ancienne-garde/{arch}/construction.json"] = (path/"construction.json").read_bytes()
    members["sources-sur-base.json"] = summary_bytes(source_hashes())
    for name,data in members.items():
        public_bytes(name,data)
    summary["membres_sha256"] = {k:digest(v) for k,v in sorted(members.items())}
    summary["sdk_source_sha256"] = digest((host/"sdk-source.tar.gz").read_bytes())
    return members, summary

def verify_sdk(archive):
    files = {}
    with tarfile.open(archive) as sdk:
        for member in sdk:
            name = member.name
            require(member.isfile() and 0 < member.size < 1 << 20 and name not in files
                    and not Path(name).is_absolute() and ".." not in Path(name).parts, "membre SDK")
            files[name] = public_bytes(name, sdk.extractfile(member).read())
    expected = {name: digest(v) for name,v in files.items() if name != "SHA256SUMS"}
    manifest = dict((name, h) for h,name in (line.split("  ",1) for line in files["SHA256SUMS"].decode().splitlines()))
    require(manifest == expected, "empreintes des sources et exemples du SDK")

def verify_delivery(directory, check_sources=False):
    replay(directory, PROFILES, check)
    summary = json.loads((directory/"resultats.json").read_bytes())
    require(digest((directory/"sdk-source.tar.gz").read_bytes()) == summary["sdk_source_sha256"], "SDK")
    verify_sdk(directory/"sdk-source.tar.gz")
    with tempfile.TemporaryDirectory(prefix="nova-tcp-verif-") as scratch:
        scratch = Path(scratch)
        with tarfile.open(directory/"preuves.tar.gz") as tar:
            tar.extractall(scratch, filter="data")
        if check_sources:
            require(json.loads((scratch/"sources-sur-base.json").read_bytes()) == source_hashes(), "sources du banc et du moteur")
        for name in sorted(PROFILES):
            case,arch = name.split("/")
            if case.startswith("tcp"):
                folder = scratch/name
                metrics, ledger = tcp_result(arch, folder, json.loads((folder/"campagne.json").read_bytes()))
                require(ledger == (folder/"sequences.csv").read_bytes(), "trace des séquences")
                require(all(summary_bytes(v) == summary_bytes(summary["profils"][name][k]) for k,v in metrics.items()), name)
        for capture in (scratch/"hotes").glob("*/*/pair.pcap.gz"):
            verify_tcp(capture)
        print("Quatre traces TCP invitées, quatre captures hôtes et restitutions DMA relues.")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--campagne", type=Path)
    cli.add_argument("--preuves", type=Path, default=DEST)
    cli.add_argument("--sources", action="store_true", help="comparer également l'arbre de travail à l'édition qualifiée")
    args = cli.parse_args()
    if args.campagne:
        members, summary = collect(args.campagne.resolve())
        write_archive(args.preuves, members, summary)
        shutil.copyfile(args.campagne/"hotes/sdk-source.tar.gz", args.preuves/"sdk-source.tar.gz")
    verify_delivery(args.preuves, args.sources)
