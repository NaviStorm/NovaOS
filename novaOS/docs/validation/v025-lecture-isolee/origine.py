# SPDX-License-Identifier: MIT
"""Comparer les deux rapports privés au stimulus. Check both private reports."""
from pathlib import Path
from hashlib import sha256
import sys

BOOT = Path(__file__).resolve().parents[3] / "boot"
sys.path.insert(0, str(BOOT / "collecte-pci"))
from relire import decoder


def verify(folder):
    fixture = BOOT / "preparation-a8/rejeu_bar/peg.pci"
    expected = {}
    for line in fixture.read_text().splitlines():
        if line.startswith("#"):
            continue
        bdf, *words = line.split()
        expected[bdf] = [(int(k, 16), int(v, 16)) for k, v in
                         (word.split("=") for word in words)]
    if set(expected) != {"0000:00:01.0", "0000:01:00.0"}:
        raise ValueError("BDF")
    for photo in ("5696", "5697"):
        raw = (folder / photo / "rapport.bin").read_bytes()
        if sha256(raw).hexdigest() != "23ecbeb9e031d7d59c166a54298c896438550c6eddced7e2f89faa4aca220c81":
            raise ValueError("SHA-256")
        seen = set()
        for record in decoder(raw)["enregistrements"]:
            if record["type"] != "fonction_native" or record["bdf"] not in expected:
                continue
            words = [(m["offset"], int(m["brut"], 16)) for m in record["mots"]]
            if words != expected[record["bdf"]]:
                raise ValueError(record["bdf"])
            seen.add(record["bdf"])
            print(photo, record["bdf"], len(words))
        if seen != set(expected):
            raise ValueError("Fonction absente / missing function")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
