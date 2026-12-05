"""Comparer le préfixe EFI du retour optique au tampon lu avant le noyau."""
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess

from lecture import decoder, exiger, MAXIMUM
from relire import assembler


def capturer(q, d, live, elf, terminal, decodeur):
    nom = "novaos::boot::collecte_pci::REQUEST"
    req = live.symboles(elf, (nom,))[nom]
    addr, = struct.unpack("<Q", live.gmem(d, req+40, 8))
    hdr = live.gmem(d, addr, 16)
    taille, perte = struct.unpack_from("<II", hdr, 8)
    exiger(hdr[:8] == b"NVPCID01" and not perte and 16 <= taille <= MAXIMUM, "Remise PCI")
    brut = b"".join(live.gmem(d,addr+i,min(512,taille-i)) for i in range(0,taille,512))
    live.atteindre(d, terminal)
    q.call("screendump", filename="qr-0001.ppm")
    journal=Path("serie.log").read_bytes()
    plan,=re.findall(rb"(?m)^NVPLAN (?:Zstd|brut) [0-9]+ [0-9]+ ([0-9]+) [0-9]+\r?$",journal)
    total=int(plan)
    images = []
    for p in sorted(Path(".").glob("qr-*.ppm")):
        png = p.with_suffix(".png")
        subprocess.run(["magick", p, png], check=True)
        images.append(png)
    lignes = subprocess.check_output([decodeur, *images], text=True).splitlines()
    reconstruit = assembler(lignes)
    doc = decoder(reconstruit)
    exiger(len(images)==1 and len(lignes)==total and doc.get("sha256_efi",doc["sha256"]) == sha256(brut).hexdigest()
           and not doc["budget_epuise"], "Collecte optique divergente")
    Path("pages-qr.txt").write_text("\n".join(lignes)+"\n")
    return dict(pages=total, octets=len(reconstruit), sha256=doc["sha256"],
                fonctions=len(doc["topologie"]))
