"""Conserver les témoins DHCP/DNS et les vérifier hors VM, y compris les quatre profils historiques."""
import argparse
import gzip
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

from cycle_vie import domaines_arm
from pair_tcp import expected_retained, verify_isolation
from port_qemu import vtd_trafic
from preuves_config import ARCHS, FILES, KEYS, check as check_previous
from preuves_socle import NOVA, digest, public_bytes, summary_bytes, write_archive
from preuves_tcp import metric
from relire_auto import verify as check_capture
from relire_ipv4 import require
from reproduire_auto import CASES
from sdk_udp import package_bytes

BASE = "2fa57e6163e54c33b7d4ce8cd44f68442841ae60"
DEFAULT = NOVA / "docs/validation/dhcp-dns"
HOSTS = ("aarch64", "x86_64")
SDK_FILES = ("libnova_system_auto.rlib", "app-a.elf", "app-b.elf")
HOST_COUNTS = [11, 8, 9, 14, 7]


def source_manifest():
    paths = ["components", "novaOS/abi", "novaOS/kernel", "novaOS/libs/nova-system",
             "novaOS/user/ethernet", "novaOS/tests/ethernet_v1"]
    names = set()
    for command in (["diff", "--name-only", BASE], ["ls-files", "--others", "--exclude-standard"]):
        names.update(subprocess.check_output(["git", *command, "--", *paths],
                                             cwd=NOVA.parent, text=True).splitlines())
    return {n: digest((NOVA.parent / n).read_bytes()) for n in sorted(names)}


def verify_auto(folder, report):
    serial = (folder / "serie.log").read_text()
    verify_isolation(report, serial)
    wire = check_capture(folder / "pair.pcap.gz", serial)
    tx = report["trames_invite_vers_pair"]
    rx = report["trames_pair_vers_invite"]
    counts = metric(r"RESEAU fermeture credits=(\d+) rx=(\d+) rendus=(\d+) tx_complets=(\d+)", serial)
    require(tuple(map(int, counts)) == (8, rx, rx, tx), "retour des crédits, TX et RX")
    require(len(report["commandes"]) == 47 and "nsh> exit" in serial and
            all(text in serial for text in ("découverte 192.0.2.1", "Aucun serveur DNS",
                                             "Résoudre un nom DNS", "DNS : aucun serveur configuré")),
            "47 commandes et sortie du terminal bilingue")
    if report["arch"] == "arm":
        domains = domaines_arm(folder, expected_retained(serial))
        require(summary_bytes(domains) == summary_bytes(report["domaines"]), "tables VirtIO-IOMMU et reçus")
        storage = {**report["stockage_arm"], "volume_relu_identique": report["volume_relu_identique"]}
        retention = domains["slots_retenus"]
    else:
        require(vtd_trafic(folder) == report["dma"], "trace VT-d indépendante")
        storage = report["temoin_q35"]
        retention = []
    apps = metric(r"TCP IPC A=(\[[\d, ]+\]) B=(\[[\d, ]+\])", serial)
    actors = metric(r"ETH3 IPC colonnes=send,receive,put,take,features,autres client=(\[[\d, ]+\]) service=(\[[\d, ]+\]) pilote=(\[[\d, ]+\])", serial)
    invalid, requests, _ = metric(r"TCP invalides=(\d+) requetes_ipc=(\d+) segments_rx=(\d+)", serial)
    return dict(capture=wire, tx=tx, rx=rx, commandes=len(report["commandes"]), credits=int(counts[0]),
                stockage=storage, slots_retenus=retention, memoire_sessions=int(metric(r"TCP memoire_sessions=(\d+)", serial)),
                invalides=int(invalid), requetes_app=int(requests),
                ipc={k: json.loads(v) for k, v in zip(("app_A", "app_B", "ip", "ethernet", "pilote"), (*apps, *actors))})


def profile(folder, case, arch, report):
    return verify_auto(folder, report) if case == "auto-shell" else check_previous(folder, case, arch, report)


def check_host(data):
    runs = re.findall(rb"test result: ok\. (\d+) passed; (\d+) failed", data)
    require([int(n) for n, _ in runs] == HOST_COUNTS and all(f == b"0" for _, f in runs),
            "49 contrôles hôtes, dont 11 ciblés DHCP/DNS")


def collect(root, dest):
    members = {"sources-sur-base.json": summary_bytes(source_manifest())}
    profiles = {}
    for case in CASES:
        for arch in ARCHS:
            name = f"{case}/{arch}"
            folder = root / "invites" / name / "observation"
            report = json.loads((folder / "campagne.json").read_bytes())
            build = json.loads((folder.parent / "construction.json").read_bytes())
            require(report["succes"] and report["liberation"] and report["arch"] == arch and
                    report["elf"] == build["elf"] == digest((folder / "novaos.elf").read_bytes()), name)
            meta = {key: report[key] for key in KEYS if key in report}
            profiles[name] = profile(folder, case, arch, meta)
            members[f"{name}/campagne.json"] = summary_bytes(meta)
            members[f"{name}/construction.json"] = summary_bytes(build)
            for filename in FILES:
                if (folder / filename).is_file():
                    members[f"{name}/{filename}"] = (folder / filename).read_bytes()
    for arch in HOSTS:
        log = (root / "hotes" / f"{arch}.log").read_bytes()
        check_host(log)
        members[f"hotes/{arch}.log"] = log
        # Ne conserver du journal de compilation que l’outil et les sorties vérifiées.
        sdk = (root / f"sdk-{arch}.log").read_text().splitlines()
        versions = [s for s in sdk if s.startswith(arch + " rustc ")]
        require(len(versions) == 1, f"outil SDK {arch}")
        for filename in SDK_FILES:
            line = digest((root / "sdk" / arch / filename).read_bytes()) + " " + filename
            require(sdk.count(line) == 1, f"SDK {arch}/{filename}")
            versions.append(line)
        members[f"sdk/{arch}.log"] = ("\n".join(versions) + "\n").encode()
    package = (root / "sdk/sdk-source.tar.gz").read_bytes()
    require(package == package_bytes(), "kit SDK reproductible")
    public_bytes("sdk-source.tar.gz", package)
    for name, data in members.items():
        public_bytes(name, data)
    write_archive(dest, members, dict(base=BASE, profils=profiles, tests_hotes_par_arch=sum(HOST_COUNTS),
                                      membres_sha256={n: digest(v) for n, v in members.items()}))
    (dest / "sdk-source.tar.gz").write_bytes(package)
    with (dest / "SHA256SUMS").open("a") as out:
        out.write(f"{digest(package)}  sdk-source.tar.gz\n")


def replay(dest, current, tcpdump):
    lines = (dest / "SHA256SUMS").read_text().splitlines()
    names = {"preuves.tar.gz", "resultats.json", "sdk-source.tar.gz"}
    require(len(lines) == len(names), "nombre de sceaux")
    for line in lines:
        value, name = line.split("  ", 1)
        require(name in names and digest((dest / name).read_bytes()) == value, name)
        names.remove(name)
    summary = json.loads((dest / "resultats.json").read_bytes())
    expected = summary["membres_sha256"]
    require(summary["base"] == BASE and summary["tests_hotes_par_arch"] == sum(HOST_COUNTS), "base et tests")
    require(set(summary["profils"]) == {f"{c}/{a}" for c in CASES for a in ARCHS}, "matrice QEMU")
    with tempfile.TemporaryDirectory(prefix="nova-dhcp-dns-") as tmp:
        root = Path(tmp).resolve()
        seen = set()
        with tarfile.open(dest / "preuves.tar.gz") as archive:
            for info in archive:
                path = (root / info.name).resolve()
                require(info.isfile() and root in path.parents and info.name in expected and info.name not in seen and
                        info.size <= 16 << 20, "chemin, type ou taille du membre")
                data = public_bytes(info.name, archive.extractfile(info).read())
                require(digest(data) == expected[info.name], info.name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                seen.add(info.name)
        require(seen == set(expected), "archive incomplète")
        for name, recorded in summary["profils"].items():
            case, arch = name.split("/")
            folder = root / name
            report = json.loads((folder / "campagne.json").read_bytes())
            build = json.loads((folder / "construction.json").read_bytes())
            require(build["elf"] == report["elf"] and build["cas"] == case and report["arch"] == arch, name)
            require(summary_bytes(profile(folder, case, arch, report)) == summary_bytes(recorded), name)
            if tcpdump and case == "auto-shell":
                pcap = folder / "pair.pcap"
                pcap.write_bytes(gzip.decompress((folder / "pair.pcap.gz").read_bytes()))
                out = subprocess.run(["tcpdump", "-tt", "-nn", "-vv", "-r", str(pcap)], check=True,
                                     capture_output=True).stdout
                require(len(re.findall(rb"^\d+\.\d+ ", out, re.M)) == recorded["tx"] + recorded["rx"] and
                        b"incorrect" not in out, "deuxième lecture PCAP, trames et checksums")
        for arch in HOSTS:
            check_host((root / "hotes" / f"{arch}.log").read_bytes())
        if current:
            require(json.loads((root / "sources-sur-base.json").read_bytes()) == source_manifest(), "sources qualifiées")
            require((dest / "sdk-source.tar.gz").read_bytes() == package_bytes(), "kit SDK")
    print("10 profils QEMU et 2 × 49 tests hôtes vérifiés.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--campagne", type=Path)
    cli.add_argument("--preuves", type=Path, default=DEFAULT)
    cli.add_argument("--sources", action="store_true")
    cli.add_argument("--tcpdump", action="store_true")
    opts = cli.parse_args()
    if opts.campagne:
        collect(opts.campagne, opts.preuves)
    replay(opts.preuves, opts.sources, opts.tcpdump)
