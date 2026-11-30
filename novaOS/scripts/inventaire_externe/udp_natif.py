"""Extraire les signatures du profil de laboratoire UDP et ses messages IPC."""
import argparse
import csv
import hashlib
import io
import re
import subprocess
import tomllib

from collecte import BASE, ROOT, FIELDS, csv_bytes, read_csv

RUST = "novaOS/libs/nova-system/src/udp.rs"
C = "novaOS/libs/nova-system/include/nova_udp_v1.h"
CPP = "novaOS/libs/nova-system/include/nova_udp_v1.hpp"
WIRE = "novaOS/abi/udp.rs"
WIRE_MAP = "novaOS/abi/services.toml"
NAMES = {"init": "new", "send": "send_to", "receive": "recv_from"}


def source(path):
    return (ROOT / path).read_text()


def row(path, identifier, module, kind, declaration, operation, registry, protocol="udp"):
    key = f"network.{protocol}-" + operation.replace("_", "-")
    contract = registry[key]
    data = (ROOT / path).read_bytes()
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    record = dict.fromkeys(FIELDS, "")
    record.update(id=identifier, provider="novaos", edition=f"v0.25.0-{protocol}-lab", module=module, kind=kind,
                  domain="network", declaration=" ".join(declaration.split()), architecture=contract["isa"],
                  native_ids=key, lifecycle=contract["stability"], implementation=contract["implementation"],
                  qualification=contract["qualification"], availability=f"{protocol}-lab / QEMU",
                  limits=contract["authority"], semantic_profile=contract["evidence"],
                  reference=f"https://api.github.com/repos/NaviStorm/NovaOS/git/blobs/{blob}",
                  evidence=f"sha256:{hashlib.sha256(data).hexdigest()}:{path}")
    return record


def observations():
    registry = {r["id"]: r for r in read_csv(BASE.parent / "registre.csv")}
    rows = []
    for match in re.finditer(r"^    pub fn (\w+)\([^{}]*?\) -> [^{}]+?(?= \{)", source(RUST), re.M):
        name = match[1]
        rows.append(row(RUST, "nova.sdk.rust.udp::Session::" + name, "nova-system/udp", "method",
                        match[0].strip(), name, registry))
    for match in re.finditer(r"^uint64_t (nova_udp_v1_(\w+))\([^;]+\);", source(C), re.M):
        name = match[2]
        rows.append(row(C, "nova.sdk.c." + match[1], "nova-system/udp-c", "function", match[0],
                        NAMES.get(name, name), registry))
    for match in re.finditer(r"^  uint64_t (\w+)\([^{}]*?\) noexcept(?= \{)", source(CPP), re.M):
        name = match[1]
        rows.append(row(CPP, "nova.sdk.cpp.nova::udp_v1::socket::" + name, "nova-system/udp-cpp",
                        "method", match[0].strip(), NAMES.get(name, name), registry))
    ipc = tomllib.loads(source(WIRE_MAP))["datagrammes"]
    codes = dict(re.findall(r"pub const (\w+): u8 = (\d+);", source(WIRE)))
    for name, sdk in ipc["api"].items():
        rows.append(row(WIRE, "nova.ipc.datagrammes." + name, "datagrammes", "message",
                        f"{name} = {codes[name]} (u8)", sdk.removeprefix("Session::"), registry))
    expected = {key for key in registry if key.startswith("network.udp-")}
    for module, subset in (("nova-system/udp", expected), ("nova-system/udp-c", expected),
                           ("nova-system/udp-cpp", expected - {"network.udp-new"})):
        found = [r["native_ids"] for r in rows if r["module"] == module]
        if set(found) != subset or len(found) != len(subset):
            raise ValueError(f"déclarations incomplètes ou doubles dans {module}")
    return sorted(rows, key=lambda r: r["id"])


def preserve_edition(entries, filename, qualified):
    """Compare les contrats et conserve la provenance de leur première édition qualifiée."""
    filename = (BASE / filename).relative_to(ROOT).as_posix()
    prior = subprocess.check_output(["git", "show", f"{qualified}:{filename}"], cwd=ROOT, text=True)
    historical = {x["id"]: x for x in csv.DictReader(io.StringIO(prior))}
    if set(historical) != {entry["id"] for entry in entries}:
        raise ValueError("le jeu de déclarations nécessite une nouvelle édition")
    for entry in entries:
        original = historical[entry["id"]]
        if any(entry[k] != original[k] for k in FIELDS if k not in ("reference", "evidence")):
            raise ValueError(f"contrat modifié : {entry['id']}")
        entry.update(reference=original["reference"], evidence=original["evidence"])
    return entries


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("build", "verify"))
    args = cli.parse_args()
    entries = observations()
    preserve_edition(entries,"udp-v1.csv","8e9377945125e0718e36e6c7e00efd135fb5b013")
    content = csv_bytes(FIELDS, entries)
    dest = BASE / "udp-v1.csv"
    if args.mode == "build":
        dest.write_bytes(content)
    elif dest.read_bytes() != content:
        raise ValueError("le catalogue UDP diverge des déclarations et du registre")
    print(f"{len(entries)} déclarations UDP v1 vérifiées")
