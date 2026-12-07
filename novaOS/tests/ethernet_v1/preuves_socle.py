"""Assembler les preuves minimales du socle réseau, ou relire une livraison hors ligne."""
import argparse
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import tarfile
import tempfile

from relire_ipv4 import verify as verify_ipv4
from relire_socle import verify as verify_dual, verify_legacy

SCENARIOS = ("reseau", "reseau-data", "reseau-revocation", "ipv4", "ipv4-data",
             "ipv4-revocation", "historique-88b5")
NOVA = Path(__file__).resolve().parents[2]
EVIDENCE = NOVA / "docs/validation/socle-reseau"
PRIVATE = re.compile(rb"/Users/|/Volumes/|/private/var/|/home/|-----BEGIN [^\n]*PRIVATE KEY|"
                     rb"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}")


def digest(data):
    return sha256(data).hexdigest()


def summary_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)+"\n").encode()


def check_capture(case, capture):
    if case.startswith("reseau") or case == "duo":
        verify_dual(capture)
    else:
        verify_ipv4(capture)
    if case == "historique-88b5":
        verify_legacy(capture)


def public_bytes(name, data):
    clear = gzip.decompress(data) if name.endswith(".gz") else data
    if PRIVATE.search(clear):
        raise ValueError(f"donnée privée dans {name}")
    return data


def collect(root):
    members = {}
    summary = {"base":"d50d39a1b998e41a5b8ee3397b9aee6e68d446e9","profils":{}}
    for case in (*SCENARIOS, "duo"):
        for arch in (("q35",) if case=="duo" else ("q35","arm")):
            prefix = f"{case}/{arch}"
            run = root / "duo" if case == "duo" else root / "final" / case / arch
            observation = run / "observation"
            check_capture(case, observation / "pair.pcap.gz")
            report = json.loads((observation / "campagne.json").read_bytes())
            if not report["succes"] or "liberation" not in report:
                raise ValueError(prefix)
            build = "sources.json" if case=="duo" else "construction.json"
            source = run / build
            construction = json.loads(source.read_bytes())
            elf_hash = construction["elf"]["reseau"] if case=="duo" else construction["elf"]
            if elf_hash!=report["elf"] or digest((observation/"novaos.elf").read_bytes())!=elf_hash:
                raise ValueError(f"identité du binaire dans {prefix}")
            members[f"{prefix}/{build}"] = source.read_bytes()
            for name in ("campagne.json","serie.log","pair.pcap.gz","qemu.trace",
                         "reset.json","fin.json","tables.json","echo.json"):
                f = observation / name
                if f.is_file():
                    members[f"{prefix}/{name}"] = f.read_bytes()
            summary["profils"][prefix] = {k:report[k] for k in (
                "elf","modele","qemu","succes","trames_invite_vers_pair","trames_pair_vers_invite",
                "transport_client","ipc","pages_4k_port","memoire_etat_reseau","fermeture",
                "reception_reseau","aller_retour_pair_ns","temoin_q35","volume_relu_identique",
                "domaines","stockage","p9_final") if k in report}
            if case != "duo":
                summary["profils"][prefix]["acteur_charge"] = construction["acteur"]
    for arch in ("aarch64","x86_64"):
        for suite in ("socle","ipv4"):
            name = f"{suite}-{arch}.log"
            result = (root/name).read_bytes()
            if b"test result: ok." not in result or b"0 failed;" not in result:
                raise ValueError(name)
            members["hotes/"+name] = result
    for name,data in members.items():
        public_bytes(name,data)
    summary["membres_sha256"] = {name:digest(data) for name,data in sorted(members.items())}
    return members, summary


def archive(root, output):
    members, summary = collect(root)
    write_archive(output, members, summary)


def write_archive(output, members, summary):
    output.mkdir(parents=True,exist_ok=True)
    path = output / "preuves.tar.gz"
    with path.open("wb") as stream, gzip.GzipFile(fileobj=stream,filename="",mode="wb",mtime=0) as gz:
        with tarfile.open(fileobj=gz,mode="w|") as tar:
            for name,data in sorted(members.items()):
                info=tarfile.TarInfo(name)
                info.size=len(data)
                tar.addfile(info,io.BytesIO(data))
    (output/"resultats.json").write_bytes(summary_bytes(summary))
    (output/"SHA256SUMS").write_text("".join(
        f"{digest((output/name).read_bytes())}  {name}\n" for name in ("preuves.tar.gz","resultats.json")))


def replay(directory, profiles=None, check=check_capture):
    pending={"preuves.tar.gz","resultats.json"}
    for line in (directory/"SHA256SUMS").read_text().splitlines():
        wanted,name=line.split("  ",1)
        if name not in pending or digest((directory/name).read_bytes())!=wanted:
            raise ValueError(name)
        pending.remove(name)
    if pending:
        raise ValueError("empreinte de livraison manquante")
    summary=json.loads((directory/"resultats.json").read_bytes())
    expected=summary["membres_sha256"]
    observed=set()
    with tempfile.TemporaryDirectory(prefix="nova-net-pcap-") as tmp:
        with tarfile.open(directory/"preuves.tar.gz") as tar:
            for member in tar:
                name=member.name
                parts=Path(name).parts
                if (not member.isfile() or name not in expected or name in observed or
                        Path(name).is_absolute() or ".." in parts or member.size>16<<20):
                    raise ValueError(name)
                data=tar.extractfile(member).read()
                if digest(public_bytes(name,data))!=expected[name]:
                    raise ValueError(name)
                observed.add(name)
                if parts[-1] in ("pair.pcap.gz","echo.json","campagne.json"):
                    dest=Path(tmp)/name
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    dest.write_bytes(data)
        if observed!=set(expected):
            raise ValueError("membres manquants")
        if profiles is None:
            profiles={f"{case}/{arch}" for case in SCENARIOS for arch in ("arm","q35")}|{"duo/q35"}
        if set(summary["profils"])!=profiles:
            raise ValueError("matrice incomplète")
        for name in sorted(profiles):
            report=json.loads((Path(tmp)/name/"campagne.json").read_bytes())
            if not report["succes"] or report["elf"]!=summary["profils"][name]["elf"]:
                raise ValueError(name)
            check(name.split("/")[0],Path(tmp)/name/"pair.pcap.gz")
    print(f"{len(profiles)} captures relues, {len(observed)} membres SHA-256 vérifiés")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campagne",type=Path,help="assembler depuis les sorties privées sous OS-build")
    parser.add_argument("--preuves",type=Path,default=EVIDENCE)
    options=parser.parse_args()
    if options.campagne:
        archive(options.campagne,options.preuves)
    replay(options.preuves)
