# SPDX-License-Identifier: MPL-2.0
"""Check the measured outputs before producing a redistributable manifest."""
from collections import Counter
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
from statistics import median
import sys
import zipfile

if not __debug__:
    raise RuntimeError("Qualification requires Python assertions")

ARCHES = ("aarch64", "x86_64")
COUNTS = {"FAULT": 4, "BOUNDARIES": 4, "VISIBLE": 4, "POOL": 2, "REUSE": 2,
          "FULL": 6, "BUDGET": 2}
BASE = "898ca9a7001d01b699c9e45a355e49267a0ccb06"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(folder, name, value):
    (folder / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def elf_objects(library, machine):
    # Rust's GNU ar container has 60-byte member headers and even alignment.
    raw = library.read_bytes()
    assert raw.startswith(b"!<arch>\n")
    at = 8
    objects = 0
    while at < len(raw):
        header = raw[at:at + 60]
        assert len(header) == 60 and header.endswith(b"`\n")
        size = int(header[48:58])
        start = at + 60
        assert size >= 0 and start + size <= len(raw)
        if raw[start:start+4] == b"\x7fELF":
            assert size >= 64 and raw[start+4:start+6] == b"\x02\x01"
            assert int.from_bytes(raw[start+16:start+18], "little") == 1
            assert int.from_bytes(raw[start+18:start+20], "little") == machine
            objects += 1
        at = start + size + size % 2
    assert at == len(raw) and objects > 0
    return objects


def q99(values):
    return sorted(values)[math.ceil(len(values)*0.99)-1]


def benchmark(data, arch):
    assert data["arch"] == arch and data["repetitions"] == 64
    coverage = {(s, f, c) for s in [512, 4096] for f in [1, 2, 4] for c in ["disabled", "default"]}
    summaries = []
    for g in data["groups"]:
        coverage.remove((g["sector"], g["files"], g["cache"]))
        assert len(g["samples"]) == len(g["conflict_ns"]) == 64
        assert g["cache"] != "disabled" or g["abort64_heap_delta"] == 0
        for prep, pub, peak, live, reads, files, meta, writes, flushes in g["samples"]:
            assert prep > 0 and pub > 0 and peak >= live
            assert files == g["files"] and reads >= 0 and meta > 0
            assert writes == files + meta + 1 and flushes == 2
        cols = list(zip(*g["samples"]))
        wasted, reject = zip(*g["conflict_ns"])
        summaries.append({"sector":g["sector"], "files":g["files"], "cache":g["cache"],
                          "p50":list(map(median, cols)), "p99":list(map(q99, cols)),
                          "max_prepare_heap_delta":max(cols[2]),
                          "conflict_prepare_p50_ns":median(wasted), "conflict_reject_p50_ns":median(reject),
                          "conflict_reject_p99_ns":q99(reject),
                          "useful_MiB_per_s":g["payload_bytes"]*64*1e9/(2**20*(sum(cols[0])+sum(cols[1])))})
    assert not coverage
    return summaries


def semantics(log):
    suites = re.findall(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;", log)
    assert len(suites) == 2 and all(f == "0" for _, f, _ in suites)
    by_kind = {k:[json.loads(s) for s in re.findall(r"\bT2_"+k+r" (\{[^\n]+\})",log)]
               for k in COUNTS}
    assert {k:len(v) for k,v in by_kind.items()} == COUNTS
    expected = {(s, slot) for s in [512,4096] for slot in [0,1]}
    for tag in ("BOUNDARIES", "FAULT", "VISIBLE"):
        assert {(r["sector"],r["slot"]) for r in by_kind[tag]} == expected
    for trace, summary in zip(by_kind["BOUNDARIES"],by_kind["FAULT"]):
        assert (trace["sector"],trace["slot"]) == (summary["sector"],summary["slot"])
        counts = Counter("".join(outcomes for _,outcomes in trace["rows"]))
        assert len(trace["rows"]) == summary["events"]
        assert all(len(s) == 5 for _,s in trace["rows"])
        assert counts == Counter(O=summary["old"],N=summary["new"],R=summary["refused"])
        assert summary["indeterminate_calls"] > 0 and all(counts[c] > 0 for c in "ONR")
    assert all(v["old_reads"] > 0 and v["new_reads"] > 0 and v["mixed_reads"] == 0
               for v in by_kind["VISIBLE"])
    anchors = re.findall(r"ANCRES secteur=(\d+) copie=(\w+) slot=(\d+) plages=(\d+) phases=(\d+) ancien=(\d+) nouveau=(\d+) refus=(\d+)",log)
    assert len(anchors) == 8 and sum(int(a[3])*int(a[4]) for a in anchors) == 2304
    return {"suites":[list(map(int,s)) for s in suites], "observations":by_kind,
            "historical_anchor_outcomes":[sum(int(a[i]) for a in anchors) for i in (5,6,7)]}


def archive_tests(out, evidence):
    # Keep harness output and scenario records. Cargo command paths stay local.
    with zipfile.ZipFile(evidence/"qualification-t2.zip", "w") as bundle:
        for arch in ARCHES:
            lines = (out/f"test-{arch}.log").read_text().splitlines()
            first = next(i for i, line in enumerate(lines) if re.fullmatch(r"running \d+ tests",line))
            kept = [line for line in lines[first:] if not line.lstrip().startswith("Running ")]
            payload = ("\n".join(kept).strip()+"\n").encode()
            assert b"/Users/" not in payload and b"/home/" not in payload
            name = zipfile.ZipInfo(f"{arch}/tests.txt")
            name.compress_type = zipfile.ZIP_DEFLATED
            name.external_attr = 0o100644 << 16
            bundle.writestr(name,payload)
    with zipfile.ZipFile(evidence/"qualification-t2.zip") as checked:
        assert checked.testzip() is None and len(checked.namelist()) == len(ARCHES)


def main(out):
    evidence = out/"evidence"
    target = Path(os.environ["CARGO_TARGET_DIR"])
    version = (out/"compiler.log").read_text().splitlines()
    assert (out/"native.log").read_text().strip() == (out/"rosetta.log").read_text().strip() == "1"
    abi = (out/"abi.log").read_text().strip()
    assert "48 sélecteurs" in abi
    report = {"base":BASE,"rustc":version,"abi":abi,"host":"Darwin ARM64",
              "rosetta_proc_translated":1, "targets":{}, "by_arch":{},
              "fault_policies_in_order":["None","Newest(2)","Sectors(slot,1)","Prefix(slot,80)","Prefix(slot,4096)"]}
    for bare in ("aarch64-unknown-none-softfloat","x86_64-unknown-none"):
        assert "Finished" in (out/f"build-{bare}.log").read_text()
        lib = target/bare/"release/libnovafs.rlib"
        machine = 183 if bare.startswith("aarch64") else 62
        report["targets"][bare] = {"rlib_sha256":sha(lib),"bytes":lib.stat().st_size,
                                   "ELF64_relocatable_objects":elf_objects(lib,machine),"e_machine":machine}
    interop = json.loads((evidence/"interop.json").read_text())
    assert interop["base"] == BASE and interop["witness_sha256"] == sha(Path(__file__).with_name("compat.rs"))
    for writers in interop["implicit_writers"].values():
        assert len(writers) == 4 and len(set(writers.values())) == 1
    assert set(interop["implicit_writers"]) == {"512", "4096"}
    for c in interop["cases"]:
        blob = (evidence/c["file"]).read_bytes()
        raw = gzip.decompress(blob)
        assert len(raw) == c["bytes"] and hashlib.sha256(raw).hexdigest() == c["image_sha256"]
        assert hashlib.sha256(blob).hexdigest() == c["gzip_sha256"] and len(c["readers"]) == 4
    assert len(interop["cases"]) == 4
    for arch, host in zip(ARCHES, ("arm64","x86_64")):
        log = (out/f"test-{arch}.log").read_text()
        observed = semantics(log)
        if arch == ARCHES[0]:
            save(evidence,"transactions.json",observed)
        else:
            assert json.loads((evidence/"transactions.json").read_text()) == observed
        assert (out/f"replay-{host}.log").read_text().strip() == "OK 23"
        groups = benchmark(json.loads((evidence/f"measure-{arch}.json").read_text()),arch)
        save(evidence,f"summary-{arch}.json",groups)
        regression = json.loads((evidence/f"regression-{arch}.json").read_text())
        assert regression["architecture"] == arch and "opérations=1000000" in regression["differentiel"]
        assert all(regression[s]["echecs"] == 0 for s in ["standard","sondes","modele","options"])
        binary = target/(arch+"-apple-darwin")/"release/examples/t2-measure"
        cpu = {"aarch64":0x0100000c,"x86_64":0x01000007}[arch]
        with binary.open("rb") as f:
            assert f.read(8) == bytes.fromhex("cffaedfe")+cpu.to_bytes(4,"little")
        report["by_arch"][arch] = {"mach_o_cpu_type":cpu, "measure_binary_sha256":sha(binary),
                                   "T1_negative_replays":23, "matching_semantics":True}
    save(evidence,"environment.json",report)
    archive_tests(out,evidence)
    entries = sorted(p for p in evidence.iterdir() if p.name != "SHA256SUMS")
    (evidence/"SHA256SUMS").write_text("".join(f"{sha(p)}  {p.name}\n" for p in entries))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
