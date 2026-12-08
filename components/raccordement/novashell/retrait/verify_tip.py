#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Verify the exact candidate, including the final evidence-only commit."""
import argparse
import json
import os
from pathlib import Path
from audit import BASE, HERE, LOCK, OLD, PREFIX, ROOT, SHELL, blob, digest, git, require, scan, tree
from navigation import assembled, verify as links
from qualify import RECEIPT, changes, read, verify as comparison

REVIEW = "004effa9d5e5ae290124cddcfd3ec0ced3be4c17"


def check(root, reference, shell, fs, rev):
    base, candidate = tree(BASE), tree(rev)
    manifest_name = PREFIX + "SHA256SUMS"
    manifest = blob(manifest_name, rev)
    require(manifest == (ROOT / manifest_name).read_bytes() == (root / manifest_name).read_bytes(), "manifest")
    names = set()
    for line in manifest.decode().splitlines():
        expected, name = line.split(maxsplit=1)
        require(name not in names and name in candidate, name)
        names.add(name)
        data = blob(name, rev)
        require(digest(data) == expected and data == (ROOT / name).read_bytes() == (root / name).read_bytes(), name)
    removed = set(json.loads(blob(LOCK))["files"])
    require(changes(base, candidate) == names | removed | {manifest_name}, "manifest scope")
    git("merge-base", "--is-ancestor", REVIEW, rev)
    navigation_rev = "618b40461d1052daa15163c7a7888992d240f949"
    git("merge-base", "--is-ancestor", navigation_rev, rev)
    require(changes(tree(REVIEW), tree(navigation_rev)) == {PREFIX + "navigation.py"}, "navigation scope")
    delta = changes(tree(navigation_rev), candidate)
    require(not any(os.environ.get(k) for k in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER",
                                                "RUSTC_WORKSPACE_WRAPPER", "CARGO_TARGET_DIR", "RUSTC")), "tool override")
    require(os.environ.get("CARGO_INCREMENTAL") == "0" and os.environ.get("RUSTUP_TOOLCHAIN") == "stable",
            "qualification environment")
    require(all(n.startswith(PREFIX + "evidence/") or n in {
        manifest_name, PREFIX + "verify_tip.py", PREFIX + "README.md", PREFIX + "README.en.md",
        PREFIX + "replay.md"} for n in delta), "post-review scope")
    result = comparison(root, reference, shell, rev)
    evidence = HERE / "evidence"
    earlier = read(evidence / "comparison.json")
    require(earlier["revision"] == REVIEW, "tested commit")
    for field in ("withdrawal", "providers", "targets", "network_reused", "tools", "before", "sdk_documents"):
        require(earlier[field] == result[field], field)
    require(read(HERE / "decisions.json") == scan(shell), "consumer inventory")
    restore = read(HERE / "restoration.json")
    lock = json.loads(blob(LOCK))
    require(restore["commit"] == SHELL and restore["fsck_full_strict"] == 0, "restore")
    require(restore["files"].keys() == removed | {"components/LICENSE"}, "restore scope")
    for name, row in restore["files"].items():
        require(candidate.get(name) == (base[name] if name not in removed else None), name)
        require(base[name] == [row["mode"], "blob", row["blob"]], name)
        require(digest(blob(name, SHELL, shell)) == row["sha256"] == digest((root / name).read_bytes()), name)
    navigation = links(shell, rev)
    require(assembled(root, fs) == read(evidence / "assembled-links.json"), "assembled navigation")
    rejected = read(evidence / "withdrawal.json")
    require(rejected["revision"] == REVIEW and rejected["recovered"], "withdrawal evidence")
    require(set(rejected["missing_refused_before_tool"]) == removed, "negative coverage")
    require(all(item["exit"] and item["provider_missing"]
                for item in rejected["missing_refused_before_tool"].values()), "failed negative case")
    origin = read(evidence / "origin.json")
    require(origin["revision"] == REVIEW and not origin["stderr_bytes"] and
            origin["omitted"] == sorted(row["blob"] for row in lock["files"].values()), "missing blobs")
    require(read(evidence / "admission.json") == json.loads(blob(OLD.rsplit("/", 1)[0] + "/admission.json")),
            "admission matrix drift")
    return dict(revision=rev, tree=git("rev-parse", rev + "^{tree}").decode().strip(),
                manifest=digest(manifest), verified=len(names), removed=len(removed),
                receipt=digest((root / RECEIPT).read_bytes()), assembly=result["after"],
                navigation=navigation, reused=sum(t["reused"] for t in result["targets"].values()),
                network_pairs=len(result["network_reused"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("assembly", "reference", "shell", "fs"):
        cli.add_argument(name, type=lambda s: Path(s).absolute())
    cli.add_argument("revision")
    args = cli.parse_args()
    print(json.dumps(check(args.assembly, args.reference, args.shell, args.fs, args.revision),
                     indent=2, sort_keys=True))
