#!/usr/bin/env python3
"""Teste le collecteur avec des fournisseurs fictifs et une relecture ZIP indépendante."""
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import zipfile


def main():
    test = pathlib.Path(__file__).with_name("essai-inventaire-materiel.ps1")
    with tempfile.TemporaryDirectory(prefix="novaos-inventaire-fictif-") as directory:
        subprocess.run(
            [sys.argv[1] if len(sys.argv) > 1 else "pwsh", "-NoProfile", "-NonInteractive",
             "-File", str(test), "-SortieFictive", directory],
            check=True,
        )
        archive, = pathlib.Path(directory).iterdir()
        with zipfile.ZipFile(archive) as z:
            expected = {"inventaire.json", "rapport.txt", "SHA256SUMS"}
            tables = ("DMAR", "MCFG", "APIC", "HPET")
            expected.update(f"ACPI/{sig}.bin" for sig in tables)
            assert len(z.infolist()) == len(expected) and set(z.namelist()) == expected
            assert z.testzip() is None
            sums = {}
            for line in z.read("SHA256SUMS").decode("ascii").splitlines():
                digest, name = line.split("  ", 1)
                assert name not in sums
                sums[name] = digest
            assert sums.keys() == expected - {"SHA256SUMS"}
            for name, digest in sums.items():
                assert hashlib.sha256(z.read(name)).hexdigest() == digest
            inventory = json.loads(z.read("inventaire.json"))
            for table, sig in zip(inventory["ACPI"], tables, strict=True):
                raw = z.read(f"ACPI/{sig}.bin")
                assert raw[:4] == sig.encode() and sum(raw) % 256 == 0
                assert int.from_bytes(raw[4:8], "little") == table["Octets"] == len(raw)
                assert table["SHA256"] == sums[f"ACPI/{sig}.bin"]
            assert inventory["VTd"]["NombreDRHD"] == 1
            assert inventory["VTd"]["TraductionsActivesParUnite"] == "indetermine"
            assert inventory["Plateforme"]["SecureBoot"] == "indisponible"
            rows = {r["Noeud"]: r for r in inventory["Topologie"]["Fonctions"]}
            wifi, = (r for r in rows.values() if r["Role"] == "Wi-Fi")
            assert rows[wifi["Parent"]]["Role"] == "Pont_PCI"
            for name in z.namelist():
                assert b"PRIVE_SENTINELLE" not in z.read(name)
        print("OK relecture Python independante : ZIP, CRC, SHA-256, ACPI, topologie, confidentialite")


if __name__ == "__main__":
    main()
