# SPDX-License-Identifier: MIT
"""Lire deux instantanés data.js sans les exécuter. Read two inert benchmark snapshots."""
import json
from pathlib import Path
import sys

SOURCES = (
    ("82d6cee6619d1c14ea9eaf438542e2122908de58", "ML-KEM-768", ("keypair", "encaps", "decaps")),
    ("9c64c0f20528aa0393b374c0ed4e992aadf52219", "ML-DSA-65", ("keypair", "sign", "verify")),
)
PLATFORMS = ("Graviton3", "Intel Xeon 6 (c8i)")


def extract(path, revision, algorithm, operations):
    data = json.loads(Path(path).read_text().split("=", 1)[1].strip().rstrip(";"))
    out = {}
    for cpu in PLATFORMS:
        for mode in ("", " (no-opt)"):
            key = cpu + mode
            run, = [x for x in data["entries"][key] if x["commit"]["id"] == revision]
            values = {}
            for op in operations:
                row, = [x for x in run["benches"] if x["name"] == algorithm + " " + op]
                if row["unit"] != "cycles" or type(row["value"]) != int or row["value"] <= 0:
                    raise ValueError(key)
                values[op] = row["value"]
            out[key] = values
    return dict(commit=revision, algorithm=algorithm, cycles=out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("cycles.py mlkem-data.js mldsa-data.js")
    print(json.dumps([extract(path, *spec) for path, spec in zip(sys.argv[1:], SOURCES)], indent=2))
