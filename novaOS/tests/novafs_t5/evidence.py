# SPDX-License-Identifier: MIT
"""Package acquired observations and the exact stopped volumes. Never collect a home directory."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "8ae6dd5918aa382e5c5a70bb2b3f3cecc9c9ca92"
ARCHES = ("aarch64", "x86_64")
SECTORS = (512, 4096)
CELLS = tuple((a, s) for a in ARCHES for s in SECTORS)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def public_text(path):
    return "\n".join(s for s in path.read_text().splitlines()
                     if s.startswith(("test ", "T2_", "T3_", "T4_", "T5_", "running ", "P3 "))) + "\n"


def write_zip(output, members):
    with ZipFile(output, "x") as z:
        for name, data in sorted(members.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data)


def pack(work, output, historical=None):
    members = {}
    logs = work / "logs"
    decision = work / "series-selection.json"
    choice = json.loads(decision.read_bytes()) if decision.is_file() else {"first":1,"excluded":[],"reason":""}
    accepted = list(range(choice["first"],choice["first"]+5))
    excluded = choice["excluded"]
    need(not set(accepted).intersection(excluded), "overlapping series")
    def add(name, path):
        need(name not in members, "duplicate archived file " + name)
        members[name] = path.read_bytes()

    baseline = {f"before/boot-{n}.json": logs/f"before-{n}.json" for n in range(1,11)}
    baseline.update({f"before/traced-{n}.json": logs/f"traced-{n}.json" for n in range(1,4)})
    baseline["before/traced-3.img.gz"] = work/"before-traced/volume.img.gz"
    if historical is None:
        for name, file in baseline.items():
            add(name, file)
    else:
        with ZipFile(historical) as old:
            previous = json.loads(old.read("manifest.json"))
            need(previous["base"] == BASE, "T4 baseline provenance")
            for name in baseline:
                data = old.read(name)
                need(sha(data) == previous["files"][name], "T4 baseline member")
                members[name] = data
    for arch, sector in CELLS:
        for n in range(1, 4):
            folder = work / "saturation" / str(n)
            stem = f"t3-full-{arch}-{sector}"
            for ext in (".json", ".img.gz"):
                add(f"saturation/{n}/" + stem + ext, folder / (stem + ext))
            if arch == "x86_64":
                trace = f"trace-t3-full-{sector}-0.txt.gz"
                add(f"saturation/{n}/" + trace, folder / trace)
        for scenario in ("t5-tx", "tx-cost", "hid-copy", *(f"cut-{arch}-{sector}-{i}" for i in range(1,5))):
            cut = scenario.startswith("cut-")
            stem = scenario if cut else f"{scenario}-{arch}-{sector}"
            for ext in (".json", ".img.gz"):
                add("guest/" + stem + ext, (logs if ext == ".json" else work) / (stem + ext))
            if not cut and arch == "x86_64":
                trace = json.loads(members["guest/" + stem + ".json"])["boot"]["trace_file"]
                need(Path(trace).name == trace, "trace name")
                add("guest/" + trace, work / trace)
        for index in sorted(accepted + excluded):
            for version in ("base", "t5"):
                stem = f"series-{index:02}-{version}-{arch}-{sector}"
                for ext in (".serial", ".json", ".result.json", ".img.gz"):
                    add("save/" + stem + ext, logs / (stem + ext))
    # Optional observations from the measured intermediate implementation.
    # Reproduction from the final checkout needs no intermediate build.
    first = work / "first-pass"
    if first.is_dir():
        with ZipFile(work/"qualification-original-t5.zip") as previous:
            before = json.loads(previous.read("manifest.json"))
            for a, s in CELLS:
                stem = f"tx-cost-{a}-{s}"
                row = json.loads((first/(stem+".json")).read_bytes())
                need(before["kernels"]["costs/"+a] == row["kernel_sha256"], "comparison kernel")
                names=[stem+".json",stem+".img.gz"]
                if a == "x86_64":
                    names.append(row["boot"]["trace_file"])
                for name in names:
                    data=previous.read("guest/"+name)
                    need(Path(name).name==name and before["files"]["guest/"+name]==sha(data),"comparison evidence")
                    members["comparison/"+name]=data
    for arch in ARCHES:
        for profile in ("host", "block-wire"):
            name = f"{profile}-{arch}-apple-darwin.log"
            members["host/" + name] = public_text(logs / name).encode()
        add(f"host/heap-{arch}.jsonl", logs / f"heap-{arch}.jsonl")
    add("host/catalog.txt", logs / "catalog.log")
    log = (logs / "abi.log").read_text()
    need(re.search(r"Ran 9 tests in .+\n\nOK\s*$", log), "ABI validation")
    members["host/abi.txt"] = log.encode()
    # Retain the monitors corresponding to the delivered executions. Earlier
    # trials reused case names. Select the last instance of each timing label.
    resources = [json.loads(s) for s in (work / "exclusive.jsonl").read_text().splitlines()]
    exact = {r["case"]: r for r in resources if r["case"].startswith("series-")}
    labels = {f"series-{i:02}-{v}-{a}-{s}" for i in accepted+excluded for v in ("base","t5") for a,s in CELLS}
    need(labels.issubset(exact), "missing timed boot")
    exact = {label:exact[label] for label in labels}
    members["save/selection.json"] = encoded(dict(accepted=accepted,excluded=excluded,reason=choice["reason"]))
    members["save/exclusive.json"] = encoded(exact)
    members["host/exclusive.json"] = encoded([r for r in resources if r["case"] in ("large","stat-latency")][-5:])
    functional = [json.loads(s) for s in (work/"coexistence.jsonl").read_text().splitlines()]
    selected = []
    for a,s in CELLS:
        for name,n in [(f"T3/full/{a}/{s}",3),(f"t5-tx-{a}-{s}",1),(f"tx-cost-{a}-{s}",1),
                       *((f"cut-{a}-{s}-{i}",1) for i in range(1,5))]:
            matches = [r for r in functional if r["case"] == name][-n:]
            need(len(matches)==n, "monitor " + name)
            selected.extend(matches)
    members["guest/resources.json"] = encoded(selected)
    kernels = {}
    for a in ARCHES:
        for profile in ("nominal","cuts","costs"):
            kernels[f"{profile}/{a}"] = sha((work / "frozen" / profile / a / "novaos.elf").read_bytes())
    members["manifest.json"] = encoded({"base":BASE,"kernels":kernels,
                                       "files":{k:sha(v) for k,v in members.items()}})
    write_zip(output, members)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--historical-baseline", type=Path, help="reuse only T4 observations from a verified archive")
    opts = parser.parse_args()
    pack(opts.work.resolve(strict=True), opts.output, opts.historical_baseline)
