"""Conserver une collecte optique incomplète sans lui attribuer le SHA du flux entier."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from relire import CHUNK, MAXIMUM, HEADER, assembler, decoder, decoder_enregistrements, exiger, topologie


def analyser(lignes):
    pages = {}
    ident = None
    lectures = 0
    for ligne in lignes:
        match = re.fullmatch(r"NVP1:([0-9A-F]{64}):(0|[1-9][0-9]{0,3}):([1-9][0-9]{0,3}):((?:[0-9A-F]{2}){1,480})", ligne.strip())
        exiger(match, "Syntaxe QR")
        sha, idx, total, texte = match.groups()
        i, n, data = int(idx), int(total), bytes.fromhex(texte)
        exiger(0 <= i < n <= (MAXIMUM + CHUNK-1)//CHUNK and (i == n-1 or len(data) == CHUNK), "Bornes")
        if ident is None:
            ident = (sha, n)
        exiger(ident == (sha, n) and pages.setdefault(i, data) == data, "Pages contradictoires")
        lectures += 1
    exiger(0 in pages, "Page initiale absente")
    sha, n = ident
    manque = sorted(set(range(n)) - pages.keys())
    fin = manque[0] if manque else n
    prefixe = b"".join(pages[i] for i in range(fin))
    exiger(len(prefixe) >= 16 and prefixe[:8] == b"NVPCID01", "En-tête de flux")
    taille, perte = struct.unpack_from("<II", prefixe, 8)
    exiger(len(prefixe) <= taille <= MAXIMUM and perte in (0, 1) and (taille+CHUNK-1)//CHUNK == n, "Taille annoncée")
    if n-1 in pages:
        exiger(len(pages[n-1]) == taille-(n-1)*CHUNK, "Page finale tronquée")
    meta = dict(lectures=lectures, pages_uniques=len(pages), pages_attendues=n,
                pages_manquantes_base_1=[i+1 for i in manque], sha256_annonce=sha.lower(),
                sha256_integral_verifie=not manque, octets_annonces=taille,
                octets_prefixe=len(prefixe), sha256_prefixe=hashlib.sha256(prefixe).hexdigest())
    if not manque:
        brut = assembler(f"NVP1:{sha}:{i}:{n}:{data.hex().upper()}" for i, data in pages.items())
        return meta, brut, decoder(brut)
    pos = 16
    while pos + HEADER.size <= len(prefixe):
        z = HEADER.unpack_from(prefixe, pos)[3]
        exiger(z <= taille-pos-HEADER.size, "TLV hors flux")
        suivant = pos + HEADER.size + z
        if suivant > len(prefixe):
            break
        pos = suivant
    enregistrements = decoder_enregistrements(prefixe, pos)
    return meta, prefixe, dict(schema="NovaOS/PCI/prefixe/1", budget_epuise_annonce=bool(perte),
                               octets_tlv_incomplet=len(prefixe)-pos, topologie=topologie(enregistrements),
                               enregistrements=enregistrements)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sortie", type=Path, help="Nouveau dossier privé")
    cli.add_argument("pages", nargs="+", type=Path)
    args = cli.parse_args()
    lignes = [l for p in args.pages for l in p.read_text().splitlines()]
    meta, brut, doc = analyser(lignes)
    args.sortie.mkdir(mode=0o700, exist_ok=False)
    nom = "collecte" if meta["sha256_integral_verifie"] else "prefixe"
    (args.sortie / (nom + ".bin")).write_bytes(brut)
    (args.sortie / (nom + ".json")).write_text(json.dumps(doc, indent=2) + "\n")
    (args.sortie / "couverture.json").write_text(json.dumps(meta, indent=2) + "\n")
    (args.sortie / "pages.txt").write_text("\n".join(dict.fromkeys(lignes)) + "\n")
    print(json.dumps(meta))
