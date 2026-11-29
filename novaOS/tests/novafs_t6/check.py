# SPDX-License-Identifier: MIT
"""Replay T6 without QEMU. Use a pinned T4 reader for both graphs and every byte."""
import argparse
import gzip
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from prepare import HISTORY
from archive import BASE
from evidence import CELLS, need, sha
from verify import protected, verify_media, monitor
from read_meter import parse
from volume import fill_payload
import vi_volumes


def content_proof(reader, data, sector, original, restarted):
    with tempfile.TemporaryFile() as image:
        image.write(data)

        def read(op, *args, check=True):
            image.seek(0)
            return subprocess.run([reader, op, str(len(data) // 4096), str(sector), *args],
                                  stdin=image, capture_output=True, check=check)
        info = read("inspect").stdout
        fs, lv = re.search(rb"FS=([0-9a-f]{32}) LV=([0-9a-f]{32})", info).groups()
        anchors = dict(re.findall(r"slot=(\d+) génération=(\d+)".encode(), info))
        need(set(anchors) == {b"0", b"1"}, "two anchors")
        slot = max(anchors, key=lambda key: int(anchors[key]))
        read("verify", fs, lv)
        expected = {"/f4194304": original, "/c4194304": b"X" + original}
        if restarted:
            expected["/temoin6"] = b"X" + original
        else:
            absent = read("salvage", fs, lv, slot, "/temoin6", check=False)
            need(absent.returncode == 1 and not absent.stdout and
                 absent.stderr.splitlines()[-1:] == [b"NovaFS : NotFound"], "pre-existing cold witness")
        for path, content in expected.items():
            need(read("salvage", fs, lv, slot, path).stdout == content, "cold comparison " + path)
        return dict(fs=fs.decode(), lv=lv.decode(), generation=int(anchors[slot]),
                    files={name: sha(content) for name, content in expected.items()})


def check_guest(z, reader, arch, sector, stage, inputs, media):
    stem = ("t3-full-" if stage == "full" else "t5-tx-") + f"{arch}-{sector}"
    prefix = stage + "/" + stem
    row = json.loads(z.read(prefix + ".json"))
    b = row["boot"]
    kernel = inputs["nominal/" + arch + "/novaos.elf"]
    need(row.get("kernel", row.get("kernel_sha256")) == kernel and
         b.get("kernel", b.get("kernel_sha256")) == kernel and
         (row["arch"], row["sector"]) == (arch, sector), "nominal guest identity")
    boot = b.get("boot_media", b.get("boot_media_sha256"))
    if arch == "aarch64":
        need(boot == inputs["nominal/aarch64/boot.iso"], "ARM boot medium")
    else:
        need(media["hid/" + boot + ".fat"] == boot, "Q35 medium")
    protected(z, stage, b, arch)
    content = {"/t3a": b"alphaT3", "/t3b": b"bravoT3"}
    absent = ["/t3-private"]
    if stage == "full":
        f = b["saturation"]
        n = f["copies_before_full"]
        need(n > 0 and f["status"] == 23 and f["remove_status"] == f["create_status"] == 0
             and f["space_recovered"], "FULL -> unlink -> create")
        content.update({"/reprise": b"", "/trace": b"persistant\n", "/charge": fill_payload(), "/bloc1": fill_payload()})
        absent.extend((f"/bloc{n}", f"/bloc{n+1}"))
        need(row["marker"] in b["serial"] and "legacy_busy=1 replay=1 private_read=1 peer_sdk=1 queued=1" in row["marker"]
             and "clients=3 shared_pair=1 legacy_stage=1" in row["marker"]
             and "T3 PEER C11 C++20 READY exit" in b["serial"], "admission and SDK witnesses")
        outcome = f
    else:
        marker = re.fullmatch(r"T5 explicit bytes=4194304 objects=2 before=(\d+) generation=(\d+) commit_replay=1", row["marker"])
        need(marker and marker[0] in b["serial"] and int(marker[2]) == int(marker[1]) + 1
             and row["commit_costs"][-1][0] == 0 and row["commit_costs"][-1][3] == 2, "one-generation commit")
        original = vi_volumes.contents(4 << 20)
        content.update({"/f4194304": original, "/t5out": original, "/t5mark": b"4MiBdone"})
        outcome = dict(before=int(marker[1]), committed=int(marker[2]), flush=2)
    verify_media(reader, gzip.decompress(z.read(prefix + ".img.gz")), sector, row["after"], content, absent)
    return outcome


def check(path, reader):
    original = vi_volumes.contents(4 << 20)
    with ZipFile(path) as z:
        obj = lambda key: json.loads(z.read(key))
        manifest = obj("manifest.json")
        need(manifest["base"] == BASE and len(z.namelist()) == len(set(z.namelist())) and
             set(z.namelist()) == set(manifest["files"]) | {"manifest.json"}, "archive inventory")
        for name, digest in manifest["files"].items():
            need(sha(z.read(name)) == digest, name)
        provenance = obj("inputs.json")
        for phase in ("t1", "t2", "t3", "t4", "t5"):
            folder = HISTORY / phase / "evidence"
            sums = (folder / "SHA256SUMS").read_bytes()
            need(sha(sums) == provenance["history"][phase], "historical manifest " + phase)
            for line in sums.decode().splitlines():
                digest, filename = line.split(maxsplit=1)
                need(Path(filename).name == filename and sha((folder / filename).read_bytes()) == digest, filename)
        inputs = provenance["inputs"]
        need(provenance["binary_archive"] == json.loads((HISTORY / "t5/evidence/artefacts.json").read_bytes()), "T5 binary archive")
        trusted = json.loads((HISTORY / "t5/evidence/relectures.json").read_bytes())
        need(sha(reader.read_bytes()) in (trusted["native"], trusted["rosetta"]), "qualified independent reader")
        resources = [json.loads(line) for file in ("coexistence.jsonl", "exclusive.jsonl")
                     for line in z.read(file).splitlines()]
        expected = {key for arch, s in CELLS for key in (f"T3/full/{arch}/{s}", f"t5-tx-{arch}-{s}",
                    f"t6-{arch}-{s}", f"cold-t6-{arch}-{s}")}
        need(len(resources) == len(expected) and {r["case"] for r in resources} == expected, "one monitor per boot")
        for r in resources:
            monitor(r)
            need(r["official_timing"] == r["case"].startswith("t6-"), "timed window")
        media = obj("media.json")["files"]
        cells = []
        for arch, s in CELLS:
            label = f"t6-{arch}-{s}"
            save = "save/" + label
            cold = "reboot/cold-" + label
            row = obj(save + ".json")
            restart = obj(cold + ".json")
            kernel = inputs[f"meter-t5/{arch}/novaos.elf"]
            need(row["kernel_sha256"] == restart["kernel_sha256"] == kernel and
                 (row["arch"], row["sector"]) == (arch, s) == (restart["arch"], restart["sector"]), "save and reboot provenance")
            for stage in ("save", "reboot"):
                boot = obj(f"boot-{stage}-{arch}-{s}.json")
                digest = boot["media_sha256"]
                need(boot["kernel_sha256"] == kernel and (boot["stage"], boot["arch"], boot["sector"]) == (stage, arch, s)
                     and media["uart/" + digest + ".iso"] == digest, "measured ISO")
            meter = parse(z.read(save + ".serial").decode(), row)
            need(meter["bytes_source"] == len(original) and meter["passes_time"] and meter["passes_ipc"]
                 and meter["disk_ops"]["flush"] == 2 and math.isclose(row["wall_save_ms"], row["transfert_avant_oui_ms"]
                 + row["publication_apres_oui_ms"], abs_tol=0.001), "vi acceptance")
            before = gzip.decompress(z.read(save + ".img.gz"))
            after = gzip.decompress(z.read(cold + ".img.gz"))
            need(sha(before) == row["volume_sha256"] == restart["input_sha256"] and
                 sha(after) == restart["output_sha256"], "cold handover")
            serial = z.read(cold + ".serial")
            terms = [b"nsh> cp /c4194304 /temoin6", b"nsh> wc -c /temoin6", b"4194305", b"BLOC session terminee ok=true"]
            pos = 0
            for word in terms:
                pos = serial.index(word, pos) + len(word)
            first = content_proof(reader, before, s, original, False)
            last = content_proof(reader, after, s, original, True)
            need((first["fs"], first["lv"]) == (last["fs"], last["lv"]) and last["generation"] > first["generation"],
                 "same writable lineage on cold boot")
            cells.append(dict(arch=arch, sector=s, save=meter, cold_reads=last["files"],
                              generations=[first["generation"], last["generation"]],
                              saturation=check_guest(z, reader, arch, s, "full", inputs, media),
                              explicit=check_guest(z, reader, arch, s, "tx", inputs, media)))
        need(b"48 s\xc3\xa9lecteurs" in z.read("catalog.log") and re.search(rb"Ran 9 tests.*?\n\nOK\s*$", z.read("abi.log"), re.S),
             "native API and ABI")
    return dict(base=BASE, sha256=sha(path.read_bytes()), members=len(manifest["files"]) + 1,
                boots=len(resources), min_disk_free_bytes=min(r["min_disk_free_bytes"] for r in resources), cells=cells)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("reader", type=Path)
    args = p.parse_args()
    print(json.dumps(check(args.archive, args.reader.resolve(strict=True)), indent=2))
