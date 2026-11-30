"""Reconstitue les vues natives depuis des objets Git immuables (stdlib)."""
import argparse
import csv
import io
import json
import posixpath
import re
import subprocess
import sys
import tomllib
from functools import lru_cache

from collecte import BASE, ROOT, FIELDS, csv_bytes

REVISIONS = {
    "0.21.0-phase4": "1ea146d1a4451cac5ef9698f00f3efb0894053c9",
    "0.24.0-tickets": "6b27826f5357acda63f6e21223d32a184ca952c1",
    "abi-v1-erratum": "a94b4a6e869122edde227ebdd293aedbcf5dc43f",
    "audit-cc4f800": "cc4f80099881c580d7c8d3632b55a0ee641fa7be",
}
SYSCALLS = "novaOS/abi/syscalls.toml"
SERVICES = "novaOS/abi/services.toml"
REGISTER = "novaOS/docs/api-publiques/registre.csv"


@lru_cache
def blob(rev, path):
    return subprocess.check_output(["git", "show", rev + ":" + path], cwd=ROOT).decode()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def row(edition, path, **fields):
    rev = REVISIONS[edition]
    record = dict.fromkeys(FIELDS, "")
    record.update(provider="novaos", edition=edition, architecture="x86_64+aarch64",
                  reference=f"https://github.com/NaviStorm/NovaOS/blob/{rev}/{path}",
                  evidence=rev + ":" + path)
    record.update(fields)
    return record


def snapshots():
    rows = []
    for edition, rev in REVISIONS.items():
        abi = tomllib.loads(blob(rev, SYSCALLS))
        for name, call in abi["call"].items():
            variants = {k: v for k, v in abi.get("variant", {}).items() if v["call"] == name}
            behavior = {"rights":call["rights"], "errors":call["errors"], "return":call["result"],
                        "historical":abi.get("historical", {}).get(name), "variants":variants}
            rows.append(row(edition, SYSCALLS, id="nova.sys."+name, module="selectors",
                            kind="syscall", domain=call["group"], introduced=call["since"],
                            declaration=f"{call['number']:#x} ({call['arguments']}) -> {call['result']}",
                            availability="ABI v"+str(abi["abi_version"]), limits=json_text(behavior),
                            implementation="dispatched", lifecycle=call.get("status",abi["default_status"])))
        for service, spec in tomllib.loads(blob(rev, SERVICES)).items():
            source = posixpath.normpath("novaOS/" + spec["source"])
            code = blob(rev, source)
            width = spec.get("wire_type", "u8")
            consts = dict(re.findall(rf"pub const (\w+): {width} = (\d+);", code))
            for handler, operations in spec["groups"]:
                for name in operations.split():
                    rows.append(row(edition, source, id=f"nova.ipc.{service}.{name}", module=service,
                                    kind="message", domain="IPC", declaration=f"{width} {consts[name]}",
                                    implementation="dispatched", availability=SERVICES,
                                    limits="SDK: "+spec["api"][name] if name in spec.get("api",{}) else ""))
    edition = "audit-cc4f800"
    for rec in csv.DictReader(io.StringIO(blob(REVISIONS[edition], REGISTER))):
        rows.append(row(edition, REGISTER, id="nova."+rec["id"], module=rec["owner"], kind="contract",
                        domain=rec["domain"], declaration=rec["api"], architecture=rec["isa"],
                        limits=json_text({k:rec[k] for k in ("authority","mode","abi","dependencies","native_selectors")}),
                        availability=rec["evidence"], planned_target=rec["target"] if rec["target"] not in ("never","delivered","-") else "",
                        native_ids=rec["id"], lifecycle=rec["stability"], implementation=rec["implementation"],
                        qualification=rec["qualification"]))
    return sorted(rows, key=lambda r: (r["id"], list(REVISIONS).index(r["edition"])))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build","verify"))
    args = p.parse_args()
    path = BASE/"historique-natif.csv"
    rows = snapshots()
    data = csv_bytes(FIELDS, rows)
    if args.mode == "build":
        path.write_bytes(data)
    elif path.read_bytes() != data:
        raise ValueError("instantanés natifs divergents")
    print(f"{len(rows)} observations, {len({r['id'] for r in rows})} identifiants natifs")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
