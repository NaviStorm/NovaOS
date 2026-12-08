#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Adapted from NovaKernel f3efc891 tools/compare.py, MIT, NaviStorm.
"""Compare two cold builds made successively at one absolute path."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tomllib

TARGETS = {"aarch64-unknown-none-softfloat": 183, "x86_64-unknown-none": 62}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dependencies(release, original):
    words = (release / "novaos.d").read_text().split()
    require(words[0] == str(original / release.relative_to(release.parents[3]) / "novaos") + ":",
            "different build path")
    inputs = set()
    for word in words[1:]:
        if word.endswith(":"):
            continue
        path = Path(os.path.normpath(word))
        require(path.is_relative_to(original), f"unexpected dependency {word}")
        inputs.add(path.relative_to(original).as_posix())
    return sorted(inputs)


def products(release, expected):
    catalog, = (release / "build").glob("novaos-*/out/cli_catalog.rs")
    group = {name: (release if name == "novaos" else catalog.parent) / name for name in expected}
    group["libnova_system.rlib"] = release / "libnova_system.rlib"
    for path in (release / "deps").glob("*.rlib"):
        group["deps/" + path.name] = path
    return group


def compare(before, after, original):
    report = Path("components/raccordement/novasdk/retrait/comparison.json")
    require((before / report).read_bytes() == (after / report).read_bytes(), "reference report")
    baseline = json.loads((before / report).read_bytes())
    targets = {}
    require(set(baseline["products"]) == TARGETS.keys(), "targets")
    for isa, machine in TARGETS.items():
        expected = baseline["products"][isa]
        require(len(expected) == 42 and "novaos" in expected, "03C inventory")
        a, b = [root / "novaOS/target" / isa / "release" for root in (before, after)]
        inputs = dependencies(a, original)
        require(inputs == dependencies(b, original), "dependency mismatch")
        left, right = products(a, expected), products(b, expected)
        require(left.keys() == right.keys(), "output list")
        hashes = {}
        for name, path in sorted(left.items()):
            require(path.read_bytes() == right[name].read_bytes(), f"different {isa} {name}")
            hashes[name] = digest(path)
        # Cross-path differences are reported separately from pair equality.
        historical = dict(expected, **{"libnova_system.rlib": baseline["workspace_libraries"][isa]})
        differences = sorted(n for n, value in historical.items() if hashes[n] != value)
        header = left["novaos"].read_bytes()[:20]
        require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == machine,
                "wrong ELF machine")
        targets[isa] = dict(machine=machine, sha256=hashes, inputs=inputs, differences_vs_03C=differences)
    metadata = {}
    for name in ("novaOS/Cargo.toml", "novaOS/Cargo.lock", "novaOS/.cargo/config.toml",
                 "novaOS/rust-toolchain.toml", "novaOS/kernel/Cargo.toml", "novaOS/kernel/build.rs",
                 "novaOS/kernel/linker.ld", "components/Cargo.toml",
                 "components/Cargo.lock", "components/novacoreutils.lock.json",
                 "components/novafs.lock.json", "components/novasdk.lock.json"):
        require((before / name).read_bytes() == (after / name).read_bytes(), name)
        metadata[name] = digest(after / name)
    features = tomllib.loads((after / "novaOS/kernel/Cargo.toml").read_text())["features"]
    return dict(targets=targets, inputs=metadata, features=features, reference=digest(before / report))



def sources(root):
    rows = {}
    for here, dirs, names in os.walk(root):
        path = Path(here)
        for directory in list(dirs):
            item = path / directory
            require(not item.is_symlink(), str(item))
            if item.relative_to(root).as_posix() in ("novaOS/target", "novaOS/build"):
                dirs.remove(directory)
        for name in names:
            item = path / name
            require(item.is_file() and not item.is_symlink(), str(item))
            rel = item.relative_to(root).as_posix()
            if rel != "components/.novacoreutils.json":
                rows[rel] = ["100755" if item.stat().st_mode & 0o111 else "100644", digest(item)]
    return rows


def extra(before, after, original):
    paths = ["novaOS/build/04b-5w/x86_64-unknown-uefi/release/standard.efi"]
    paths += [f"novaOS/build/04b-5u/{t}/release/libnovaos_vtd_multi.rlib"
              for t in (*TARGETS, "x86_64-unknown-uefi")]
    out = {}
    for name in paths:
        require((before / name).read_bytes() == (after / name).read_bytes(), name)
        dep = Path(name).with_suffix(".d")
        require((before / dep).read_bytes() == (after / dep).read_bytes(), str(dep))
        words = (after / dep).read_text().splitlines()[0].split()
        require(words[0] == str(original / name) + ":", "different extra build path")
        inputs = sorted({Path(os.path.normpath(w)).relative_to(original).as_posix() for w in words[1:]})
        require("novaOS/boot/diagnostic-5e/topologie5i.rs" in inputs, name)
        out[name] = dict(sha256=digest(after / name), inputs=inputs)
    return out


def qualify(before, after, original, kernel):
    import sys
    sys.path.insert(0, str(after / "components"))
    import novacoreutils as nc

    nc.verify(after / "components")
    lock = nc.kernel.pin()
    baseline = json.loads(nc.git(kernel, "show", lock["commit"] + ":migration/evidence/comparison.json"))
    result = compare(before, after, original)
    for isa, row in result["targets"].items():
        require(row["inputs"] == baseline["targets"][isa]["inputs"], isa + " depfile")
        row["differences_vs_04A"] = sorted(n for n, value in row["sha256"].items()
                                            if baseline["targets"][isa]["sha256"].get(n) != value)
        require(row["sha256"].keys() == baseline["targets"][isa]["sha256"].keys(), isa + " inventory")
    require(result["features"] == baseline["features"], "feature declarations")
    a, b = sources(before), sources(after)
    require(a.keys() <= b.keys(), "removed inputs")
    previous = json.loads((before / "components/.novacoreutils.json").read_bytes())
    current = json.loads((after / "components/.novacoreutils.json").read_bytes())
    require(previous["novaOS"] == "f1b0373a5811287064add8238c3b1483e42e60bd", "reference")
    for key in ("novaSDK", "novaFS", "coreutils"):
        require(previous[key] == current[key], key)
    changes = {n: dict(before=a.get(n), after=b[n]) for n in b if a.get(n) != b[n]}
    allowed = {"components/" + n for n in ("novacoreutils.py", "test_novacoreutils.py",
               "check_sdk_registry.py", "novakernel.lock.json", "novakernel_source.py")}
    allowed.update(("README.md", "novaOS/Makefile", "novaOS/boot/diagnostic-5w/construire.sh"))
    for name in changes:
        require(name in allowed or name.startswith("components/raccordement/novakernel/")
                or name in ("components/raccordement/README.md", "components/raccordement/README.en.md"), name)
    for n, row in (lock["files"] | lock["notices"]).items():
        require(a[n] == b[n] == [row["mode"], row["sha256"]], n)
    readers = {}
    for isa in ("aarch64", "x86_64"):
        name = "novaOS/build/relire-" + isa + "-apple-darwin"
        require((before / name).read_bytes() == (after / name).read_bytes(), name)
        readers[name] = digest(after / name)
    result.update(extra=extra(before, after, original), readers=readers, receipt=current, differences=changes,
                  source_counts=[len(a), len(b)])
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("before", "after", "original", "kernel"):
        cli.add_argument(name, type=lambda s: Path(s).resolve(strict=True))
    args = cli.parse_args()
    print(json.dumps(qualify(**vars(args)), indent=2, sort_keys=True))
