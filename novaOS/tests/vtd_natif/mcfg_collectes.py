"""Relecture privée sur place. Seuls les segments et les géométries MCFG sont exportés."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"ethernet_pci/vtd_collectes"))
from rejouer import FIXTURES, private, require


def mesures(racine):
    resultats = {}
    for nom in ("msi-ge62-6qc", "dynabook-tecra-a50-j"):
        # Contrôle CRC, membres, six empreintes et identification du manifeste.
        private(racine, FIXTURES/nom)
        with zipfile.ZipFile(racine/(nom+".zip")) as z:
            blob = z.read("ACPI/MCFG.bin")
            h = hashlib.sha256(blob).hexdigest()
            require(f"{h}  ACPI/MCFG.bin" in z.read("SHA256SUMS").decode().splitlines(), "MCFG modifiée")
        require(len(blob) >= 60 and blob[:4] == b"MCFG" and int.from_bytes(blob[4:8],"little")==len(blob)
                and sum(blob)%256 == 0 and not any(blob[36:44]) and (len(blob)-44)%16 == 0, "Table MCFG")
        plages = []
        for b,seg,debut,fin,reserve in struct.iter_unpack("<QHBBI",blob[44:]):
            require(b and b%(1<<20)==0 and fin>=debut and reserve==0, "Géométrie MCFG")
            plages.append(dict(base=hex(b),segment=seg,premier_bus=debut,dernier_bus=fin))
        resultats[nom] = dict(octets=len(blob),sha256=h,plages=plages)
    return resultats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archives_privees",type=Path)
    print(json.dumps(mesures(cli.parse_args().archives_privees),indent=2,sort_keys=True))
