#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check an 08C revision against 08B, the independently recovered delivery and two fresh exports."""
import argparse
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review import AREA, AUTH, BEFORE, LICENSE, PREFIX, check, decode, git, old_inputs, read, rows, sha

REMOVE = "8f78621d719b975ac40c5792bc7e00c45983e7cf"
BEFORE_TREE = "3328d2edd06589287bbcc5b494ba80b60ebbb01f"
BASE_INPUTS = "4d8375a145403280061eb683e45c159d454dc8c52791b13ff493c7ce5b643e5c"
OUT = AREA + "retrait/"
GUIDES = {"AGENTS.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
          "components/raccordement/README.en.md"}
RECEIPT = "components/.novacoreutils.json"
SUM = "components/.novacoreutils.sha256"


def changed(repo, a, b):
    fields = git(repo, "diff", "--no-renames", "--name-status", "-z", a, b).decode().split("\0")[:-1]
    result = dict(zip(fields[1::2], fields[::2], strict=True))
    check(len(result)*2 == len(fields), "change set")
    return result


def commits(repo, rev, lock, final):
    check(git(repo, "rev-parse", BEFORE+"^{tree}").decode().strip() == BEFORE_TREE, "08B tree")
    check(git(repo, "rev-list", "--parents", "-1", REMOVE).decode().split() == [REMOVE, BEFORE], "removal parent")
    deleted = {n:"D" for n in lock["files"]}
    check(changed(repo, BEFORE, REMOVE) == deleted, "removal must be isolated")
    lineage = git(repo, "rev-list", "--parents", BEFORE+".."+rev).decode().splitlines()
    check(lineage and lineage[0].split()[0] == rev and lineage[-1].split()[0] == REMOVE
          and all(len(r.split()) == 2 for r in lineage), "linear descent")
    delta = changed(repo, REMOVE, rev)
    check(all((p in GUIDES and op == "M") or (p.startswith(OUT) and op == "A") for p, op in delta.items()),
          "unexpected change after removal")
    check(changed(repo, BEFORE, rev) == deleted | delta, "net diff")
    retained = rows(repo, rev, PREFIX, LICENSE)
    expected = rows(repo, BEFORE, PREFIX, LICENSE)
    for n, row in lock["files"].items():
        check(expected.pop(n) == [row["mode"], "blob", row["blob"]], n)
    check(retained == expected and len(retained) == 80, "retained files")
    manifest = None
    if final:
        name = OUT+"SHA256SUMS"
        raw = git(repo, "show", rev+":"+name)
        pairs = [s.split("  ",1) for s in raw.decode().splitlines()]
        check(len(pairs) == len(delta)-1 and {p for _,p in pairs} == set(delta)-{name}, "manifest scope")
        for h,p in pairs:
            check(sha(git(repo, "show", rev+":"+p)) == h, p)
        manifest = sha(raw)
    return dict(lineage=lineage, retained=retained, changes=delta, manifest=manifest)


def receipt(cp, repo, root, revision, lock):
    sp.run([sys.executable, "-B", root/"components/novacoreutils.py", "check"], cwd=root,
           env=cp.nc.ENV, check=True, stdout=sp.DEVNULL)
    r = read(root/RECEIPT)
    check(r.pop("novaOS") == revision, "revision")
    check(len(r) == 8 and r["novaAuth"]["commit"] == AUTH, "provider set")
    cp.nc.auth.check_history(repo, revision, lock, r["novaAuth"], cp.nc.git)
    cp.nc.net.check_history(repo, revision, r["novaNet"], cp.nc.git)
    for provider in ("novaAuth","novaNet"):
        check(r[provider].pop("novaOS") == revision, "mixed revision")
    r["novaAuth"].pop("history")  # already validated against Git and by the offline check
    return r


def links_to_products(cp, repo, provider, original, current):
    def prior(n):
        return decode(git(repo, "show", BEFORE+":"+AREA+"evidence/"+n+".json"))
    report = prior("comparison")
    tech = "63c9a97284bc7325486a21bc8746229080efbd49"
    check(report["revision"] == tech and prior("checks")["historical_prefix_confirmed"] is True,
          "historical measurement")
    check(all(p in GUIDES or (p.startswith(AREA) and p not in cp.GATES)
              for p in changed(repo, tech, BEFORE)), "08B proof-only delta")
    check(set(report["changes"]) == cp.GATES, "08B gate scope")
    for root in (original, current):
        entries = cp.sources(root)
        stable = {n:v for n,v in entries.items() if n not in cp.GATES and n not in GUIDES
                  and not n.startswith(AREA)}
        check(cp.identity(stable) == report["stable_scope"], "transitive 08A/08B input scope")
        for path, pair in report["changes"].items():
            if path != SUM:
                check(entries[path] == pair[1], "measured 08B gate " + path)
    checked = cp.evidence(provider)
    data = decode(checked("migration/evidence/pairs.json"))
    old = decode(checked("migration/evidence/comparison.json"))
    records_hash = sha(json.dumps(data, sort_keys=True).encode())
    check(records_hash == old["reference"] == old["projection"] == report["old_record_sha256"], "08A record")
    env_bytes = checked("migration/evidence/environment.json")
    check(sha(env_bytes) == report["environment_sha256"], "environment reference")
    with tempfile.TemporaryDirectory(dir=current.parent) as tmp:
        tool = Path(tmp)/"environment.py"
        tool.write_bytes(checked("tools/environment.py"))
        for root in (original, current):
            result = sp.check_output([sys.executable, "-IB", tool, root], env=cp.nc.ENV)
            check(decode(result) == decode(env_bytes), "tool, dependency or target drift")
    products = report["products"]
    check({n:r["sha256"] for n,r in products.items()} == data["distinct_products"], "product set")
    groups = {n:[] for n in products}
    headers = {}
    check(report["profiles"].keys() == data["records"].keys(), "profile set")
    for tag, record in data["records"].items():
        profile = report["profiles"][tag]
        check(sha(json.dumps(record, sort_keys=True).encode()) == profile["record_sha256"], tag)
        check(record["inputs"] == report["before"], "08A input identity")
        group, arch = tag.split("-")
        for step, evidence in zip(record["records"],profile["steps"],strict=True):
            check(evidence["passes"] == len(step["passed"]) and all(
                step[k] == evidence[k] for k in evidence if k != "passes"), "command, flags or host scope")
            for key, value in step["products"].items():
                if key == "synthetic-pkg01-header":
                    headers[arch] = value
                    continue
                path = cp.product_path(group, arch, key)
                check(products[path]["sha256"] == value, path)
                groups[path].append([tag, step["label"]])
    for n, record in products.items():
        check(groups[n] and groups[n] == record["profiles"], n)
        check(record["rebuilt"] == any(tag.split("-")[0] in ("kernel","firmware","native")
                                      for tag,_ in groups[n]), n)
    check(headers == report["pkg01"] and len(headers) == 2, "pkg01")
    check(len(products) == 437 and sum(v["rebuilt"] for v in products.values()) == 175, "reuse")
    return dict(proof=AREA+"evidence/comparison.json", sha256=sha(git(repo,"show",BEFORE+":"+AREA+"evidence/comparison.json")),
                environment=sha(env_bytes), records=records_hash, technical_revision=tech,
                stable_since_08A=report["stable_scope"], products_from_08B=175,
                products_from_08A=262, newly_compiled=0, synthetic_headers=headers,
                profiles={n:row["record_sha256"] for n,row in report["profiles"].items()})


def verify(args):
    repo, original, current, other = args.repo, args.before, args.current, args.omitted
    rev = git(repo,"rev-parse",args.revision+"^{commit}").decode().strip()
    lock, _ = old_inputs(repo)
    result = commits(repo, rev, lock, args.final)
    sys.path.insert(0,str(repo/AREA))
    import compare as cp
    check(cp.nc.auth.pin() == lock, "current lock")
    previous = receipt(cp,repo,original,BEFORE,lock)
    now = receipt(cp,repo,current,rev,lock)
    check(previous == now == receipt(cp,repo,other,rev,lock), "provider or neighbour drift")
    for name in (RECEIPT,SUM):
        check((current/name).read_bytes() == (other/name).read_bytes(), "receipt bytes")
    omitted = read(args.omission)
    check(omitted["revision"] == rev and omitted["receipt_sha256"] == cp.sha(current/RECEIPT)
          and omitted["omitted"] == sorted(r["blob"] for r in lock["files"].values()), "fixture evidence")
    owners = {p:v["owner"] for p,v in now["novaAuth"]["mixed"].items()}
    check(owners == ({p:"NovaAuth" for p in lock["files"]} |
                     {p:"NovaOS" for p in result["retained"]} | {LICENSE:"NovaSDK"}), "owners")
    before = cp.sources(original)
    after = cp.sources(current)
    check(cp.identity(before) == dict(files=8240,sha256=BASE_INPUTS), "08B export")
    check(after == cp.sources(other), "fresh exports differ")
    changed_paths = {n for n in before.keys() | after.keys() if before.get(n) != after.get(n)}
    check(changed_paths == set(result["changes"]) | {SUM}, "unexpected assembled input drift")
    for n in result["changes"]:
        check(after[n] == ["100644", sha(git(repo, "show", rev+":"+n))], n)
    for n, row in lock["files"].items():
        check(after[n] == [row["mode"],row["sha256"]] and
              (current/n).read_bytes() == git(args.provider,"show",AUTH+":"+n), n)
    pins = read(original/(AREA+"evidence/checks.json"))["locks"]
    check(len(pins)==8 and all(after["components/"+n][1]==h for n,h in pins.items()), "locks")
    stable = lambda rows: {n:r for n,r in rows.items() if n not in GUIDES and n != SUM and not n.startswith(OUT)}
    check(stable(before)==stable(after), "including tool entries, kernel, manifests, clients and profiles")
    return dict(revision=rev, tree=git(repo,"rev-parse",rev+"^{tree}").decode().strip(), **result,
                providers={k:v["commit"] for k,v in now.items()}, pins=pins,
                receipt=cp.sha(current/RECEIPT), owners=owners, original=cp.identity(before),
                assembled=cp.identity(after), unchanged=cp.identity(stable(after)),
                reuse=links_to_products(cp,repo,args.provider,original,current))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("repo","provider","before","current","omitted","omission"):
        cli.add_argument("--"+key, type=Path, required=True)
    cli.add_argument("--revision", default="HEAD")
    cli.add_argument("--final", action="store_true")
    print(json.dumps(verify(cli.parse_args()), indent=2, sort_keys=True))
