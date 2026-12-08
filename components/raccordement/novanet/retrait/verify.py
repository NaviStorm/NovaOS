#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""07C. Check the removal, both exports and applicability of the earlier evidence."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review as r
from review import c, git, require

WITHDRAWAL = "c2cc2f1e405ae28c66d6d3871f984492f8e9bb9c"
REF_INPUTS = "af525c35ea41a41b2ecc716de7716e67fc348abeedd5db4e62ee739a91ddb329"
REF_RECEIPT = "4ccea0f7e9e3118c07e778f4118ca9db95ed78ae8670a1a670537fc3bc946d09"
GUIDES = c.GUIDES | {"README.md", "novaOS/AGENTS.md"}


def history(revision, lock):
    old, new = r.tracked(c.ROOT, r.OS), r.tracked(c.ROOT, revision)
    paths = set(lock["files"])
    require(git(c.ROOT, "show", "-s", "--format=%P", WITHDRAWAL).decode().strip() == r.OS, "parent")
    require(r.tracked(c.ROOT, WITHDRAWAL) == {n: v for n, v in old.items() if n not in paths},
            "removal must be the only change in its commit")
    git(c.ROOT, "merge-base", "--is-ancestor", WITHDRAWAL, revision)
    require(old.keys() - new.keys() == paths, "exact removal")
    require(not any(os.path.lexists(c.ROOT / n) for n in paths), "historical copy still present")
    require(not {v.split()[2] for v in new.values()} & {v["blob"] for v in lock["files"].values()},
            "duplicate blob under another name")
    allowed = GUIDES | {p for p in new if p.startswith(r.PREFIX)}
    require(all(new[n] == old.get(n) for n in new.keys() - allowed), "unexpected source change")
    pins = sorted(p for p in new if p.startswith("components/nova") and p.endswith(".lock.json"))
    require(len(pins) == 7 and all(c.blob(c.ROOT, revision, p) == (c.ROOT / p).read_bytes()
                                  for p in pins), "seven pins")
    return allowed, pins


def applicability(foundation, assembly, inputs):
    evidence = c.read(HERE.parent / "evidence/comparison.json")
    previous = json.loads(c.blob(foundation / "NovaNet", c.NET, "migration/evidence/comparison.json"))
    shell = c.read(assembly / c.RECEIPT)["novaShell"]["commit"]
    cache = c.blob(foundation / "NovaShell", shell, "migration/evidence/cache.json")
    require(c.digest(cache) == previous["records"][shell + ":migration/evidence/cache.json"], "cache record")
    tools = c.tools(assembly, previous["tools"], json.loads(cache))
    require(tools == evidence["tools"], "toolchain change")
    require(os.environ.get("CARGO_NET_OFFLINE") == "true" and os.environ.get("CARGO_INCREMENTAL") == "0",
            "use the recorded offline non-incremental profile")
    for key in ("CARGO_TARGET_DIR", "RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS",
                "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER", "NOVAOS_ETH3_CASE",
                "NOVAOS_TCP_ENTROPY", "NOVAOS_ETH3B_DETAIL"):
        require(not os.environ.get(key), key)
    # No recompilation is claimed. Check previously measured maps at their
    # original prefix and profiles, including the transitive input records.
    for path in c.TECH:
        require(inputs[path] == evidence["changes"][path][1], path)
    products = {}
    for key, row in evidence["profiles"].items():
        old = previous["fresh_byte_pairs"][key]
        require(all(row[k] == old[k] for k in ("products", "target", "command")), key)
        require(row["linked"] == old["kernel_network_inputs"], key)
        products[key] = len(row["products"])
    for isa, row in evidence["ordinary"].items():
        old = previous["ordinary_reused_only"][isa]
        require(row["products"] == old["products"] and row["nova_cli_rlib"] == old["nova_cli_rlib"]
                and row["reused_vi_compile_only"] == old["vi_compile_only"], isa)
        require(all(inputs[n] == pair for n, pair in old["closure"].items()), isa)
        products[isa] = len(row["products"]) + 1
    require(evidence["readers"] == previous["readers_rebuilt_against_previous"], "SDK and Shell")
    for key, row in evidence["readers"].items():
        require(all(inputs[n][1] == h for n, h in row["inputs"].items()), key)
        products[key] = 2
    require(sum(products.values()) == 271, "07B product comparisons")
    hosts = {}
    for arch, row in evidence["host_history_only"].items():
        old = previous["fresh_byte_pairs"][arch]
        require(row["reused_pairs"] == old["products"], arch)
        require(inputs[r.T + "vecteurs.bin"][1] == old["corpus"], "binary corpus")
        require(sp.check_output(["clang", "-dumpversion"], text=True).strip() == old["clang"], arch)
        if arch == "aarch64":
            require(sp.check_output(["pkg-config", "--modversion", "slirp"], text=True).strip()
                    == old["slirp"], "ARM libslirp")
        count = sum(map(len, old["tests"].values()))
        require(count == row["historical_passes_per_tree"] == 82 and row["historical_trees"] == 2, arch)
        hosts[arch] = dict(pairs=len(old["products"]), earlier_passes=2 * count)
    require(sum(v["pairs"] for v in hosts.values()) == 24, "Darwin")
    return dict(tools=tools, comparisons_07B=products, Darwin_07A=hosts,
                vi_compile_only=len(evidence["ordinary"]), newly_compiled_products=0, new_Rust_suite_runs=0)


def verify(args):
    old, new, foundation = args.reference, args.assembly, args.foundation
    revision = git(c.ROOT, "rev-parse", "HEAD").decode().strip()
    lock = c.nc.net.pin()
    allowed, pins = history(revision, lock)
    for name, value in r.review(old, foundation).items():
        require((HERE / name).read_bytes() == value.encode(), name)
    a, b = c.sources(old), c.sources(new)
    require(c.identity(a) == dict(files=8201, sha256=REF_INPUTS) and c.sha(old / c.RECEIPT) == REF_RECEIPT,
            "07B reference prefix inputs")
    require(a.keys() <= b.keys(), "missing assembled file")
    require(b.keys() - a.keys() == allowed - a.keys(), "unexpected assembled additions")
    changes = sorted(p for p in b if a.get(p) != b[p])
    require(set(changes) <= allowed | {c.SUM}, "changed build input")
    for path in allowed | set(pins):
        require((new / path).read_bytes() == c.blob(c.ROOT, revision, path), path)
    receipts = []
    for root, rev in ((old, r.OS), (new, revision)):
        c.nc.verify(root / "components")
        rec = c.read(root / c.RECEIPT)
        c.nc.net.check_history(c.ROOT, rev, rec["novaNet"], git)
        require(rec.pop("novaOS") == rec["novaNet"].pop("novaOS") == rev, "receipt revision")
        receipts.append(rec)
    require(receipts[0] == receipts[1], "only integrator revision may differ")
    mixed = receipts[1]["novaNet"]["mixed"]
    counts = dict(Counter(v["owner"] for v in mixed.values()))
    require(counts == dict(NovaNet=71, NovaOS=45, NovaSDK=11, NovaDrivers=1), "owners")
    for path, entry in mixed.items():
        require(a[path] == b[path] == [entry["mode"], entry["sha256"]], path)
    require(a["novaOS/LICENSE"] == b["novaOS/LICENSE"] and
            git(c.ROOT, "show", revision + ":novaOS/LICENSE") == (new / "novaOS/LICENSE").read_bytes(),
            "shared SDK notice")
    result = dict(revision=revision, tree=git(c.ROOT, "rev-parse", "HEAD^{tree}").decode().strip(),
                  reference=r.OS, removed=len(lock["files"]), owners=counts, inputs=c.identity(b),
                  changed_from_07B=changes, receipt=c.sha(new / c.RECEIPT),
                  pins={p: b[p][1] for p in pins}, reused=applicability(foundation, new, b))
    if args.origin:
        proof = c.read(args.origin)
        require(proof["revision"] == revision and proof["receipt_sha256"] == result["receipt"]
                and proof["stderr_bytes"] == 0 and
                proof["omitted"] == sorted(row["blob"] for row in lock["files"].values()), "fixture")
        require(c.sources(args.blind) == b and c.sha(args.blind / c.RECEIPT) == result["receipt"], "two exports")
        c.nc.verify(args.blind / "components")
        result["absent_blobs"] = len(proof["omitted"])
    if args.manifest:
        prior = c.read(HERE / "evidence/comparison.json")
        require(prior["revision"] == WITHDRAWAL and prior["reference"] == r.OS, "recorded revisions")
        require(prior["changed_from_07B"] == [c.SUM], "withdrawal input delta")
        for field in ("pins", "owners", "removed", "absent_blobs", "reused"):
            require(prior[field] == result[field], "evidence applicability " + field)
        name = r.PREFIX + "SHA256SUMS"
        wanted = (allowed | set(pins)) - {name}
        for line in (c.ROOT / name).read_text().splitlines():
            h, p = line.split("  ", 1)
            require(p in wanted and h == b[p][1] == c.sha(c.ROOT / p), p)
            wanted.remove(p)
        require(not wanted, "incomplete manifest")
        result["manifest"] = c.sha(c.ROOT / name)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "assembly", "foundation"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    for name in ("origin", "blind"):
        cli.add_argument("--" + name, type=lambda s: Path(s).resolve(strict=True))
    cli.add_argument("--manifest", action="store_true")
    args = cli.parse_args()
    require(bool(args.origin) == bool(args.blind), "supply both --origin and --blind")
    require(not args.manifest or args.origin, "final check requires the independent export")
    print(r.encoded(verify(args)), end="")
