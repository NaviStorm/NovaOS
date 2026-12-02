"""Comparer le retour optique au tampon du chargeur lu avant la première instruction noyau."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import time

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
    total = (taille+479)//480
    def pixels():
        for i in range(1, total+1):
            attendu = f"NVQR {i}/{total}".encode()
            fin = time.monotonic()+15
            while attendu not in Path("serie.log").read_bytes().splitlines():
                if time.monotonic() >= fin:
                    raise TimeoutError("Page optique absente")
                time.sleep(0.03)
            q.call("screendump", filename=f"qr-{i:04d}.ppm")
    with ThreadPoolExecutor(max_workers=1) as pool:
        capture = pool.submit(pixels)
        live.atteindre(d, terminal)
        capture.result()
    images = []
    for p in sorted(Path(".").glob("qr-*.ppm")):
        png = p.with_suffix(".png")
        subprocess.run(["magick", p, png], check=True)
        images.append(png)
    lignes = subprocess.check_output([decodeur, *images], text=True).splitlines()
    reconstruit = assembler(lignes)
    exiger(len(images) == total and reconstruit == brut, "Collecte optique divergente")
    Path("pages-qr.txt").write_text("\n".join(lignes)+"\n")
    return dict(pages=total, octets=taille, sha256=sha256(brut).hexdigest(),
                fonctions=len(decoder(reconstruit)["topologie"]))
