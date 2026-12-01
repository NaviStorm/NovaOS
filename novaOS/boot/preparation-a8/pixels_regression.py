"""Recomposer la totalité de chaque capture à partir du journal et des glyphes publics."""

import argparse
import gzip
import json
import re
from pathlib import Path


def comparer(ppm, journal, police):
    typ, dims, maxval, rgb = ppm.split(b"\n", 3)
    w, h = map(int, dims.split())
    if (typ, maxval, len(rgb)) != (b"P6", b"255", w * h * 3):
        raise ValueError("Format PPM")
    table = (
        police.read_text()
        .split("pub const BASIC_LEGACY:", 1)[1]
        .split(" = [", 1)[1]
        .split("];", 1)[0]
    )
    glyphes = [
        bytes(8)
        if "NOTHING_TO_DISPLAY" in row
        else bytes.fromhex("".join(re.findall(r"0x([a-fA-F0-9]{2})", row)))
        for row in table.splitlines()
        if "NOTHING_TO_DISPLAY" in row or "[" in row
    ]
    if len(glyphes) != 128 or any(len(g) != 8 for g in glyphes):
        raise ValueError("Police de référence")
    lignes = [s[3:] for s in journal if s.startswith("A8 ")]
    papier, encre = bytes((16, 24, 39)), bytes((232, 241, 251))
    for scale in (2, 1):
        col = w // (8 * scale) - 2
        if col < 1:
            continue
        rows = [s[i : i + col] for s in lignes for i in range(0, len(s), col)]
        if (8 + 10 * len(rows)) * scale <= h:
            break
    else:
        raise ValueError("Rapport trop grand")
    oracle = bytearray(papier * (w * h))
    for n, line in enumerate(rows):
        for c, ch in enumerate(line):
            for j, bits in enumerate(glyphes[ord(ch)]):
                for i in range(8):
                    if bits & 1 << i:
                        x = scale * (8 + c * 8 + i)
                        y = scale * (8 + n * 10 + j)
                        for dy in range(scale):
                            pos = 3 * ((y + dy) * w + x)
                            oracle[pos : pos + 3 * scale] = encre * scale
    differences = sum(
        any(rgb[o + k] != oracle[o + k] for k in range(3))
        for o in range(0, len(rgb), 3)
    )
    return {
        "largeur": w,
        "hauteur": h,
        "echelle": scale,
        "lignes": len(rows),
        "pixels": w * h,
        "divergents": differences,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ppm", type=Path)
    p.add_argument("json", type=Path)
    p.add_argument("police", type=Path)
    p.add_argument("--ancien", action="store_true")
    a = p.parse_args()
    raw = a.ppm.read_bytes()
    if a.ppm.suffix == ".gz":
        raw = gzip.decompress(raw)
    resultat = comparer(raw, json.loads(a.json.read_bytes())["journal"], a.police)
    print(json.dumps(resultat))
    if (resultat["divergents"] > 0) != a.ancien:
        raise SystemExit(1)
