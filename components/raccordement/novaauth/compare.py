#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""08B differential evidence. Run outside production. No checkout of NovaAuth is read."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "components"))
import novacoreutils as nc

BASE = "af302a9b0b63df88b9b808914c21ad4ffd4691de"
TECH = "63c9a97284bc7325486a21bc8746229080efbd49"
VERSION = "f435bae92ba42df60faebb8021a97232b0546ce2"
MANIFEST = "dc4e8318d59e56f286c8f8d7436e269b6775e9b6554919d27bdd29bd610831cb"
AREA = "components/raccordement/novaauth/"
GATES = {"novaOS/Makefile", "components/.novacoreutils.sha256",
         *("components/" + s for s in ("novaauth.lock.json", "novaauth_source.py", "novacoreutils.py",
                                       "test_novacoreutils.py", "check_sdk_registry.py")),
         AREA + "prove_origin.py", AREA + "test_assembly.py"}
check = nc.require
digest = nc.projection.digest


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=nc.projection.unique)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sources(root):
    check(root.resolve(strict=True) == root, "physical path")
    rows = {}
    def fail(error):
        raise error
    for where, dirs, files in os.walk(root, onerror=fail):
        directory = Path(where)
        for name in list(dirs):
            path = directory / name
            check(not path.is_symlink(), name)
            if path.relative_to(root).as_posix() in ("novaOS/target", "novaOS/build"):
                dirs.remove(name)
        for name in files:
            path = directory / name
            rel = path.relative_to(root).as_posix()
            if rel == "components/.novacoreutils.json":
                continue
            info = path.lstat()
            check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                  info.st_mode & 0o7111 in (0, 0o111), rel)
            rows[rel] = ["100755" if info.st_mode & 0o111 else "100644", sha(path)]
    return rows


def identity(rows):
    return dict(files=len(rows), sha256=digest(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()))


def evidence(repo):
    def blob(name):
        return nc.git(repo, "show", VERSION + ":" + name)
    manifest = blob("migration/SHA256SUMS")
    check(digest(manifest) == MANIFEST, "08A manifest")
    sums = {n: h for h, n in (line.split("  ", 1) for line in manifest.decode().splitlines())}

    def checked(name):
        raw = blob(name)
        check(digest(raw) == sums[name], name)
        return raw
    return checked


def compare_inputs(reference, candidate, repo, revision):
    get = evidence(repo)
    earlier = json.loads(get("migration/source.lock.json"))
    check(earlier["revision"] == BASE, "reference")
    before, after = sources(reference), sources(candidate)
    check(identity(before) == earlier["assembled_inputs"], "08A reference inputs")
    def outside_assemble(root):
        body = (root / "novaOS/Makefile").read_text().splitlines(keepends=True)
        i = body.index("assemble:\n") + 1
        check(all(s.startswith("\t") for s in body[i:i+2]) and
              not body[i+2].startswith("\t"), "review assembly recipe")
        return body[:i] + body[i+2:]
    check(outside_assemble(reference) == outside_assemble(candidate), "review Make targets")
    old = read(reference / "components/.novacoreutils.json")
    check(old == earlier["assembly"], "seven reference receipts")
    sp.run([sys.executable, "-B", candidate / "components/novacoreutils.py", "check"],
           cwd=candidate, env=nc.ENV, check=True, stdout=sp.DEVNULL)
    current = read(candidate / "components/.novacoreutils.json")
    check(current.pop("novaOS") == revision and old.pop("novaOS") == BASE, "revision")
    auth = current.pop("novaAuth")
    check(auth["commit"] == VERSION and auth["novaOS"] == revision, "provider")
    nc.auth.check_history(ROOT, revision, nc.auth.pin(), auth, nc.git)
    check(current["novaNet"].pop("novaOS") == revision and old["novaNet"].pop("novaOS") == BASE, "Net revision")
    check(current == old, "seven providers, mixed inputs and optional components")
    for path, h in earlier["locks"].items():
        check(after[path][1] == before[path][1] == h, path)
    delta = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    check(GATES <= delta, "missing expected difference")
    for p in delta - GATES:
        check(p in {"AGENTS.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
                    "components/raccordement/README.en.md"} or p.startswith(AREA), "unexpected difference " + p)
    for p in delta - {"components/.novacoreutils.sha256"}:
        check(p in after and digest(nc.git(ROOT, "show", revision + ":" + p)) == after[p][1], p)
    same = {p: v for p, v in before.items() if p not in delta}
    check(same == {p: v for p, v in after.items() if p not in delta}, "common inputs")
    env_bytes = get("migration/evidence/environment.json")
    with tempfile.TemporaryDirectory(dir=candidate.parent) as tmp:
        tool = Path(tmp) / "environment.py"
        tool.write_bytes(get("tools/environment.py"))
        for directory in (reference, candidate):
            fresh = sp.check_output([sys.executable, "-IB", tool, directory], env=nc.ENV)
            check(json.loads(fresh) == json.loads(env_bytes), "toolchain or dependency drift")
    unchanged_scope = {p: v for p, v in same.items() if not p.startswith(AREA) and p not in
                       ("AGENTS.md", "novaOS/AGENTS.md", "components/raccordement/README.md",
                        "components/raccordement/README.en.md")}
    return dict(base=BASE, revision=revision, delivery=VERSION, before=identity(before), after=identity(after),
                stable_scope=identity(unchanged_scope),
                common=identity(same), environment_sha256=digest(env_bytes),
                changes={n: [before.get(n), after.get(n)] for n in sorted(delta)},
                owners={p: r["owner"] for p, r in auth["mixed"].items()},
                providers={k: v["commit"] for k, v in current.items()} | {"novaAuth": VERSION})


def product_path(group, arch, key):
    if key == "kernel":
        triple = arch + "-unknown-none" + ("-softfloat" if arch == "aarch64" else "")
        prefix = "novaOS/target" if group == "kernel" else "novaOS/build/auth08/lab"
        return f"{prefix}/{triple}/release/novaos"
    return "novaOS/build/auth08/" + key if key.startswith("transport-") else key


def compare_products(args, result):
    get = evidence(args.auth)
    pairs = json.loads(get("migration/evidence/pairs.json"))
    comparison = json.loads(get("migration/evidence/comparison.json"))
    h = digest(json.dumps(pairs, sort_keys=True).encode())
    check(h == comparison["reference"] == comparison["projection"], "08A product records")
    embedded = json.loads(get("migration/evidence/embedded-inputs.json"))["occurrences"]
    check(len(embedded) == 13 and sum(embedded.values()) == 18, "private profile scope")
    for n, count in embedded.items():
        check((args.candidate / n).read_text().count("include_bytes!") == count, n)
    result["embedded_review"] = embedded
    products, profiles, headers = {}, {}, {}
    for tag, record in pairs["records"].items():
        group, arch = tag.split("-")
        check(record["inputs"] == result["before"], tag)
        rebuild = group in ("kernel", "firmware", "native")
        if group == "native":
            fresh = json.loads((args.logs / ("candidate-" + tag + ".log")).read_text().splitlines()[-1])
            expected = {step["label"]: {k: step[k] for k in ("products", "command", "rustflags")}
                        for step in record["records"]}
            check(len(expected) == len(record["records"]) and fresh == expected, "native rebuild " + tag)
        elif rebuild:
            row = json.loads((args.logs / ("candidate-" + tag + ".log")).read_text().splitlines()[-1])
            check(row["group"] == group and row["arch"] == arch, tag)
            check(len(record["records"]) == 1, tag)
            old = record["records"][0]
            check(all(row[k] == old[k] for k in ("products", "command", "rustflags")), "rebuild " + tag)
            if group == "kernel":
                text = (args.logs / ("base-" + tag + ".log")).read_text()
                check(json.loads(text.split("RESULT ")[1]) == record, "fresh reference kernel")
        profiles[tag] = dict(record_sha256=digest(json.dumps(record, sort_keys=True).encode()),
                             treatment="rebuilt" if rebuild else "08A only", steps=[])
        if group in ("host", "python"):
            ids = [name for step in record["records"] for name in step["passed"]]
            counts = (len(ids), len(set(ids)), sum(step["empty"] for step in record["records"]))
            check(counts == ((68, 67, 3) if group == "host" else (83, 65, 0)), tag)
            profiles[tag]["historical_counts"] = dict(passes=counts[0], identifiers=counts[1], empty=counts[2])
        for step in record["records"]:
            profiles[tag]["steps"].append({k: step[k] for k in ("label", "command", "cwd", "rustflags",
                                         "distinct", "empty", "ignored")} | {"passes": len(step["passed"])})
            for key, value in step["products"].items():
                if key == "synthetic-pkg01-header":
                    headers[arch] = value
                    continue
                path = product_path(group, arch, key)
                check(pairs["distinct_products"][path] == value, path)
                if rebuild:
                    check(sha(args.candidate / path) == value, "current " + path)
                    if group == "kernel":
                        check(sha(args.reference / path) == value, "reference " + path)
                item = products.setdefault(path, dict(sha256=value, profiles=[], rebuilt=rebuild))
                check(item["sha256"] == value, path)
                item["rebuilt"] |= rebuild
                item["profiles"].append([tag, step["label"]])
    check(products.keys() == pairs["distinct_products"].keys() and len(products) == 437, "path coverage")
    check(sum(v["rebuilt"] for v in products.values()) == 175, "fresh coverage")
    check(set(headers) == {"aarch64", "x86_64"}, "pkg01 coverage")
    result.update(products=products, profiles=profiles, pkg01=headers, old_record_sha256=h,
                  rebuilt=sum(v["rebuilt"] for v in products.values()),
                  reused=sum(not v["rebuilt"] for v in products.values()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference", "candidate", "auth"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--revision", required=True)
    cli.add_argument("--logs", type=Path)
    cli.add_argument("--technical", type=Path)
    args = cli.parse_args()
    result = compare_inputs(args.reference, args.candidate, args.auth, args.revision)
    if args.logs:
        check(args.revision == TECH and set(result["changes"]) == GATES, "technical scope")
        compare_products(args, result)
    if args.technical:
        old = read(args.technical)
        check(old["revision"] == TECH and all(result[k] == old[k] for k in
              ("base", "delivery", "stable_scope", "environment_sha256", "owners", "providers")), "applicability")
        for p in GATES - {"components/.novacoreutils.sha256"}:
            check(result["changes"][p] == old["changes"][p], "technical drift " + p)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
