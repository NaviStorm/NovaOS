"""Assembler les preuves du transport UDP, puis relire chaque capture indépendamment."""
import argparse
import json
from pathlib import Path
import re

from preuves_socle import NOVA, check_capture, digest, public_bytes, replay, write_archive
from relire_udp import verify as verify_udp

PROFILES = ("udp", "udp-data", "reseau", "ipv4", "historique-88b5")
RUNS = [f"{case}/{arch}" for case in PROFILES for arch in ("q35", "arm")]
EVIDENCE = NOVA / "docs/validation/udp-natif"
FIELDS = ("elf", "arch", "modele", "qemu", "succes", "applications", "memoire_sessions_octets",
          "pages_4k", "pages_4k_port", "transport_client", "ipc", "fermeture", "decode", "latences",
          "trames_invite_vers_pair", "trames_pair_vers_invite", "temoin_q35", "preuve_qi",
          "dma", "domaines", "volume_relu_identique")


def check(case, path):
    if case in ("udp", "udp-data"):
        return verify_udp(path)
    return check_capture(case, path)


def collect(root):
    members = {}
    summary = {"profils": {}, "tests_hotes": {}, "colonnes_ipc":
               ["send", "receive", "put", "take", "features", "autres"]}
    for run in RUNS:
        case, arch = run.split("/")
        obs = root / run / "observation"
        capture = check(case, obs / "pair.pcap.gz")
        report = json.loads((obs / "campagne.json").read_bytes())
        construction = root / run / "construction.json"
        build = json.loads(construction.read_bytes())
        if (not report["succes"] or not report["liberation"] or report["arch"] != arch
                or report["elf"] != build["elf"]
                or digest((obs / "novaos.elf").read_bytes()) != build["elf"]):
            raise ValueError(f"identité du noyau ou clôture incorrecte dans {run}")
        result = {field: report[field] for field in FIELDS if field in report}
        result["acteur_charge"] = build["acteur"]
        if case.startswith("udp"):
            apps = build["applications"]
            if (set(apps) != {"udp_app_a", "udp_app_b"}
                    or len({a["sha256"] for a in apps.values()}) != 2
                    or not all(a["segments"] for a in apps.values())
                    or report["decode"] != [5, 0, 9, 0]
                    or report["fermeture"] != [8, 16, 16, 9]
                    or report["latences"] != json.loads((obs / "udp.json").read_bytes())):
                raise ValueError(f"applications, paquets, chronométrie ou crédits dans {run}")
            if arch == "q35":
                disk = report["temoin_q35"]
                if (disk["lectures"] or disk["ecritures"] or disk["sha256_avant"] != disk["sha256_apres"]
                        or not report["preuve_qi"]["racine_vide"] or report["dma"]["bme_final"]):
                    raise ValueError(f"stockage témoin ou retrait VT-d dans {run}")
            elif (not report["volume_relu_identique"] or report["domaines"]["slots_retenus"]
                  or report["domaines"]["domaines_finaux"]):
                raise ValueError(f"stockage témoin ou retrait SMMU dans {run}")
            result.update(lecture_pcap=capture, elf_applications=apps)
        summary["profils"][run] = result
        members[f"{run}/construction.json"] = construction.read_bytes()
        for path in ("campagne.json", "serie.log", "pair.pcap.gz", "qemu.trace",
                     "reset.json", "fin.json", "tables.json", "udp.json", "echo.json"):
            source = obs / path
            if source.is_file():
                members[f"{run}/{path}"] = source.read_bytes()
    for suite in ("udp_tests", "socle", "ipv4", "sdk_tests"):
        for arch in ("aarch64", "x86_64"):
            name = f"{suite}-{arch}.log"
            log = (root / name).read_bytes()
            result = [line for line in log.decode().splitlines() if line.startswith("test result:")]
            if len(result) != 1 or not result[0].startswith("test result: ok.") or "0 failed;" not in result[0]:
                raise ValueError(name)
            members["hotes/" + name] = log
            summary["tests_hotes"][name] = result[0]
    for arch in ("aarch64", "x86_64"):
        name = f"sdk-{arch}-autonome.log"
        lines = (root / name).read_text().splitlines()
        stamps = [line for line in lines if re.fullmatch(r"[a-f0-9]{64} (libnova_system_udp\.rlib|app-[ab]\.elf)", line)]
        if len(stamps) != 3 or len({line.split()[1] for line in stamps}) != 3:
            raise ValueError(f"liaison du SDK extrait incomplète : {arch}")
        members["sdk/" + name] = ("\n".join(stamps) + "\n").encode()
    for name, data in members.items():
        public_bytes(name, data)
    summary["membres_sha256"] = {name: digest(data) for name, data in sorted(members.items())}
    return members, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campagne", type=Path)
    parser.add_argument("--preuves", type=Path, default=EVIDENCE)
    parser.add_argument("--sdk-source", type=Path, default=EVIDENCE / "sdk-source.tar.gz")
    args = parser.parse_args()
    sdk_hash = digest(args.sdk_source.read_bytes())
    if args.campagne:
        members, summary = collect(args.campagne)
        summary["sdk_source_sha256"] = sdk_hash
        write_archive(args.preuves, members, summary)
    replay(args.preuves, set(RUNS), check)
    if json.loads((args.preuves / "resultats.json").read_bytes())["sdk_source_sha256"] != sdk_hash:
        raise ValueError("empreinte du SDK source")
