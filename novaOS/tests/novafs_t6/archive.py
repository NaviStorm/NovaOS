# SPDX-License-Identifier: MIT
"""Package only T6's synthetic observations. Preserve the actual boot media separately."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "novafs_t5"))
from evidence import CELLS, encoded, need, sha, write_zip

BASE = "7677bdf0090d9f559d508e4930253a11d8cc14dd"


def collect(work, public, private):
    logs = work / "logs"
    members = {}
    media = {}

    def add(name, path):
        need(name not in members and path.is_file() and not path.is_symlink(), name)
        members[name] = path.read_bytes()

    add("inputs.json", logs / "inputs.json")
    add("abi.log", logs / "abi.log")
    add("catalog.log", logs / "catalog.log")
    for name in ("coexistence.jsonl", "exclusive.jsonl"):
        add(name, work / name)
    for arch, sector in CELLS:
        cell = f"{arch}-{sector}"
        for stage in ("save", "reboot"):
            stem = ("t6-" if stage == "save" else "cold-t6-") + cell
            for suffix in (".json", ".serial", ".img.gz"):
                add(stage + "/" + stem + suffix, logs / (stem + suffix))
            name = f"boot-{stage}-{cell}.json"
            add(name, logs / name)
            digest = json.loads(members[name])["media_sha256"]
            src = work / "media" / (digest + ".iso")
            media["uart/" + src.name] = src
        for stage, stem, folder in (("full", "t3-full-" + cell, work / "saturation/1"),
                                    ("tx", "t5-tx-" + cell, logs)):
            add(stage + "/" + stem + ".json", folder / (stem + ".json"))
            source = folder if stage == "full" else work
            add(stage + "/" + stem + ".img.gz", source / (stem + ".img.gz"))
            if arch == "x86_64":
                row = json.loads(members[stage + "/" + stem + ".json"])["boot"]
                name = row["trace_file"]
                need(Path(name).name == name, "trace path")
                add(stage + "/" + name, source / name)
                f = work / ("boot-q35-" + row["boot_media"] + ".fat")
                need(sha(f.read_bytes()) == row["boot_media"], "boot FAT")
                media["hid/" + row["boot_media"] + ".fat"] = f
    private.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    private_members = {name: path.read_bytes() for name, path in media.items()}
    for name, data in private_members.items():
        need(sha(data) == Path(name).stem, "media integrity")
    write_zip(private, private_members)
    with ZipFile(private) as z:
        need(set(z.namelist()) == set(private_members) and
             all(z.read(name) == data for name, data in private_members.items()), "media archive read-back")
    members["media.json"] = encoded(dict(archive=private.name, sha256=sha(private.read_bytes()),
                                          files={n: sha(d) for n, d in private_members.items()}))
    members["manifest.json"] = encoded(dict(base=BASE, files={k: sha(v) for k, v in members.items()}))
    public.parent.mkdir(parents=True, exist_ok=True)
    write_zip(public, members)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("work", "public", "private"):
        p.add_argument(field, type=Path)
    args = p.parse_args()
    collect(args.work, args.public, args.private)
