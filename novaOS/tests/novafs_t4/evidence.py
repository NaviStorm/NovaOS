# SPDX-License-Identifier: MIT
"""Build the shareable T4 bundle from synthetic media and lab observations."""
from argparse import ArgumentParser
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import gzip
import hashlib
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "26414c40dcd3ed919e6f183dbe1d2228fc64f3fd"
ARCHES = ("aarch64", "x86_64")
SECTORS = (512, 4096)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))+"\n").encode()


def scenarios():
    for arch in ARCHES:
        for sector in SECTORS:
            yield "replay", arch, sector, 0, f"t4-replay-{arch}-{sector}"
            for name in ("prepare-death", "publication-death"):
                yield name, arch, sector, 0, f"t3-{name}-{arch}-{sector}"
            for stage in (1, 2):
                for name, prefix in (("service", "t4"), ("relay", "t4-relay")):
                    yield name, arch, sector, stage, f"{prefix}-f{stage}-{arch}-{sector}"
                for name in ("withdraw", "loss"):
                    yield name, arch, sector, stage, f"t4-flight-{arch}-{sector}-f{stage}-{name}"


def artifacts(row, kind, isa, stage):
    """Yield the exact executable and boot-media digest recorded for each boot."""
    def boot(profile, kernel, data):
        media = data.get("boot_media_sha256") or data["boot_media"]
        return profile, isa, kernel, media
    if kind in ("service", "relay"):
        profile = "exit" if kind == "service" else "relay"
        yield boot(f"novafs-t4-{profile}-f{stage}", row["crash_kernel"], row["stopped_service"])
        yield boot("novafs-transactions-t3", row["recovery_kernel"], row["fresh_vm"])
    elif kind in ("withdraw", "loss"):
        yield boot("novafs-t4-flight", row["kernel"], row)
    elif kind == "replay":
        for b in row["boots"]:
            yield boot("novafs-t4-replay", row["kernel"], b)
    else:
        yield boot(kind, row["kernel"], row["boot"])


def write_zip(path, members):
    with ZipFile(path, "x") as z:
        for name, data in sorted(members.items()):
            info = ZipInfo(name)
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, data)


def logs(work):
    for name in ("exclusive", "t3-host"):
        yield work/"logs"/(name+".log")
    for isa in ARCHES:
        for kind in ("t4", "t2", "p9-security", "admin", "t3-before"):
            yield work/"logs"/f"{kind}-{isa}.log"
        yield work/f"tests-{isa}-apple-darwin.log"
    for name in ("6f.log","6f1.log","t1-arm64.log","t1-x86_64.log","t1-sha.log","t2-sha.log",
                 "t2-aarch64-apple-darwin.log","t2-x86_64-apple-darwin.log"):
        yield work/"prior"/name


def pack(work, output):
    files = {}
    binaries = set()
    monitor = {r["case"]: r for r in map(json.loads,(work/"coexistence.jsonl").read_text().splitlines())}
    chosen = []
    for kind, isa, sector, stage, stem in scenarios():
        row = json.loads((work/(stem+".json")).read_bytes())
        files[stem+".json"] = encoded(row)
        files[stem+".img.gz"] = (work/(stem+".img.gz")).read_bytes()
        monitored = f"T3/{kind}/{isa}/{sector}" if stem.startswith("t3-") else stem
        chosen.append(monitor[monitored])
        for b in [row.get("fresh_vm",{}), row.get("boot",{}), *row.get("boots",[])]:
            if "trace_file" in b:
                name = b["trace_file"]
                need(Path(name).name == name, "invalid trace name")
                raw = (work/name).read_bytes()
                need(sha(raw) == b["trace_sha256"], name)
                files[name] = raw
        binaries.update(artifacts(row, kind, isa, stage))
    host_names = ["costs.json"]
    for sector in SECTORS:
        host_names.extend(f"history-{action}-{sector}.raw" for action in ("aborted", "confirmed", "restored"))
        host_names.append(f"history-confirmed-{sector}.receipt")
        for slot in (0, 1):
            host_names.append(f"boundaries-{sector}-{slot}.json")
            host_names.extend(f"crash-{sector}-{slot}-{view}.raw" for view in ("old", "new", "RecoveryRequired"))
    for isa in ARCHES:
        for name in host_names:
            files[f"host/{isa}/{name}"] = (work/"host"/isa/name).read_bytes()
    for p in logs(work):
        lines = p.read_text().splitlines()
        lines = [line for line in lines if line.startswith(("test ", "test_", "Ran ", "OK", "T2_", "T3_", "T4_",
                 "running ", "38 functional", "{", "API", "207 fonctions", "T3_BASE ", "assertion ", "  left:", " right:")) or line.endswith(": OK")]
        files[f"logs/{p.parent.name if p.parent!=work else 'host'}/{p.name}"] = ("\n".join(lines)+"\n").encode()
    files["functional-monitor.json"] = encoded(chosen)
    files["exclusive-monitor.json"] = encoded(json.loads((work/"exclusive.jsonl").read_text().splitlines()[-1]))
    historical = {}
    for lot in ("t1","t2","t3"):
        p = ROOT/"novaFS/docs/transactions-natives"/lot/"evidence/SHA256SUMS"
        historical[lot] = sha(p.read_bytes())
    control = work/"observer-controls/wrong-flush.json"
    if control.exists():
        files["controls/wrong-flush.json"] = encoded(json.loads(control.read_bytes()))
    for profile, arch, kernel, medium in binaries:
        frozen = work/"frozen"/profile/arch
        need(sha((frozen/"novaos.elf").read_bytes()) == kernel, f"{profile}/{arch}: kernel")
        path = frozen/"boot.iso" if arch=="aarch64" else work/("boot-q35-"+medium+".fat")
        need(sha(path.read_bytes()) == medium, f"{profile}/{arch}: actual medium")
    for name, data in files.items():
        raw = gzip.decompress(data) if name.endswith(".gz") else data
        for private in (b"/Users/", b"BEGIN PRIVATE KEY", b"BEGIN OPENSSH PRIVATE KEY", b"ghp_", b"github_pat_"):
            need(private not in raw, "private data in "+name)
    files["manifest.json"] = encoded(dict(base=BASE, historical_lists=historical,
        format="novafs-t4-evidence-1", binaries=sorted(binaries),
        sha256={name:sha(data) for name,data in files.items()}))
    write_zip(output, files)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("new_archive", type=Path)
    a = p.parse_args()
    pack(a.work.resolve(strict=True), a.new_archive)
