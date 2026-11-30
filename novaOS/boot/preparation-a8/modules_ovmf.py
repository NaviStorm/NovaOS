"""Extraction reproductible des modules DXE du firmware exact observé sur Q35."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from virt.firmware.dump import Edk2FfsFile, Edk2Image, walk_tree
from virt.firmware.efi import ucs16

NOMS = {"XhciDxe", "PciBusDxe", "PciHostBridgeDxe"}
FIRMWARE = "32807682a9e5c0e2d192ecb6077941d4be8bcfa6b9cd6e60830c3a9f48c0555a"


def extraire(firmware, dossier):
    raw = firmware.read_bytes()
    if sha256(raw).hexdigest() != FIRMWARE:
        raise ValueError("Firmware différent du modèle observé")
    dossier.mkdir(mode=0o700)
    vus = {}

    def prendre(item, _indent):
        if isinstance(item, Edk2FfsFile) and item.secname is not None:
            nom = str(ucs16.from_ucs16(item.secname.blob, 0))
            if nom in NOMS:
                section, = [s for s in item if s.typeid == 0x10]
                pe = section.blob[:section.tlen-section.hlen]
                if nom in vus or not pe.startswith(b"MZ"):
                    raise ValueError("Module absent ou ambigu")
                with (dossier/(nom + ".efi")).open("xb") as f:
                    f.write(pe)
                vus[nom] = dict(guid=str(item.guid), octets=len(pe), sha256=sha256(pe).hexdigest())
        return 0
    walk_tree(Edk2Image(data=raw), prendre)
    if set(vus) != NOMS:
        raise ValueError("Modules DXE attendus")
    return vus


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("firmware", type=Path)
    parser.add_argument("dossier", type=Path)
    args = parser.parse_args()
    print(json.dumps(extraire(args.firmware, args.dossier), indent=2))
