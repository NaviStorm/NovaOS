# SPDX-License-Identifier: MPL-2.0
"""Prepare a fresh, offline sparse crates.io cache from the checked-in lockfile."""
import hashlib
from pathlib import Path
import re
import shutil
import sys
import tomllib

if not __debug__:
    raise RuntimeError("Qualification requires Python assertions")

LOCK = Path(__file__).resolve().parents[2] / "Cargo.lock"
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"


def index_key(name):
    if len(name) <= 2:
        return Path(str(len(name)), name)
    if len(name) == 3:
        return Path("3", name[0], name)
    return Path(name[:2], name[2:4], name)


def main(source, dest):
    data = tomllib.loads(LOCK.read_text())
    dest.mkdir(exist_ok=False)
    verified = 0
    for pkg in data["package"]:
        if "source" not in pkg:
            continue
        assert pkg["source"] == REGISTRY
        name, version = pkg["name"], pkg["version"]
        assert re.fullmatch(r"[a-z0-9_-]+", name)
        assert re.fullmatch(r"[A-Za-z0-9.+-]+", version)
        name_version = f"{name}-{version}.crate"
        for reg in sorted((source / "registry/index").glob("index.crates.io-*")):
            entry = Path(".cache") / index_key(name)
            archive = source / "registry/cache" / reg.name / name_version
            if not archive.is_file() or not (reg / entry).is_file():
                continue
            packed = archive.read_bytes()
            if hashlib.sha256(packed).hexdigest() != pkg["checksum"]:
                raise ValueError(f"checksum {name_version}")
            target = dest / "registry/cache" / reg.name
            target.mkdir(parents=True, exist_ok=True)
            (target / name_version).write_bytes(packed)
            index = dest / "registry/index" / reg.name
            (index / entry).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(reg / entry, index / entry)
            shutil.copyfile(reg / "config.json", index / "config.json")
            verified += 1
            break
        else:
            raise FileNotFoundError(name_version)
    print(f"{verified} locked archives verified")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
