"""Recomposer la totalité de chaque capture à partir du journal et des glyphes publics."""

import argparse
import gzip
import json
import re
from pathlib import Path


def comparer(ppm, journal, police, *, lignes_qmp_alignees=False):
    typ, dims, maxval, rgb = ppm.split(b"\n", 3)
    w, h = map(int, dims.split())
    if lignes_qmp_alignees and len(rgb) != w*h*3:
        # Le screendump QMP peut inclure le bourrage Pixman de chaque ligne.
        utile = 3*w
        pas = (utile+3) & ~3
        if w <= 0 or h <= 0 or len(rgb) != pas*h or any(
            any(rgb[i+utile:i+pas]) for i in range(0,len(rgb),pas)
        ):
            raise ValueError("Stride QMP ou bourrage inattendu")
        rgb = b"".join(rgb[i:i+utile] for i in range(0,len(rgb),pas))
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
    compacte="Console paginee Spleen compacte | journal RAM" in lignes
    fine="Console paginee Spleen fine | journal RAM" in lignes
    native="Console paginee Spleen native | journal RAM" in lignes
    moderne=native or fine or compacte or "Console paginee Spleen | journal RAM" in lignes
    if moderne or "Console paginee 8x8 | journal RAM" in lignes:
        scale=1
        cols,corps=w//8,h//8-1
        if moderne:
            papier,encre=bytes((5,12,22)),bytes((255,255,255))
            largeur,scale=max(((8,max(1,min(w//960,h//680))),(12,min(w//1440,h//960))),
                              key=lambda v:(v[0]*v[1],v[0]))
            if compacte:
                largeur,scale=max([(8,1)]+[(g,min(w//x,h//y)) for g,x,y in
                    ((8,1200,828),(10,1500,1012),(12,1800,1196))],key=lambda t:(t[0]*t[1],t[0]))
            if fine or native:
                largeur,scale=max([(8,1)]+[(g,min(w//x,h//y)) for g,x,y in
                    ((8,1440,972),(9,1600,1080),(10,1760,1188),(12,2080,1404))],key=lambda t:(t[0]*t[1],t[0]))
            if native and (largeur,scale)==(9,1) and h<1200:
                largeur=8
            hauteur=2*largeur
            dx,dy=(largeur+1)*scale,(hauteur+2)*scale
            cols,corps=w//dx,h//dy-1
            police_binaire=Path(__file__).resolve().parents[2]/"kernel/src/hardware/framebuffer"/f"spleen-{largeur}x{hauteur}.bin"
            trame=police_binaire.read_bytes()
            plans=[s for s in journal if s.startswith("NVPLAN ")]
            if plans:
                # Le contenu binaire est contrôlé par Vision sur la capture
                # terminale puis par rendu intégral dans verifier_planche.py.
                import hashlib
                plan,=plans
                _,codec,avant,apres,n,pas=plan.split()
                titre=f"NovaOS QR fixes | {codec} {avant} -> {apres} octets | {n} codes a photographier"
                chronos=[s.removeprefix("NVCHRONO ") for s in journal if s.startswith("NVCHRONO ")]
                if chronos:
                    t,=chronos
                    if not re.fullmatch(r"Zstd (?:[0-9]+|\?) us [|] rendu (?:[0-9]+|\?) us",t):
                        raise ValueError("mesure QR")
                    long=titre+" | "+t
                    court=f"NovaOS {codec} {n} QR | {t}"
                    titre=next(x for x in (long,court,titre) if len(x)<=cols)
                attendu=bytearray([255])*(w*2*dy*3)
                for r,ligne in enumerate((titre,lignes[-1])):
                    if len(ligne)>cols:
                        raise ValueError("Pied optique tronqué")
                    for c,ch in enumerate(ligne):
                        stride=(largeur+7)//8
                        for j in range(hauteur):
                            for i in range(largeur):
                                if trame[((ord(ch)-32)*hauteur+j)*stride+i//8] & (128>>(i%8)):
                                    for y in range(r*dy+j*scale,r*dy+(j+1)*scale):
                                        pos=3*(y*w+c*dx+i*scale)
                                        attendu[pos:pos+3*scale]=bytes(3*scale)
                planche=rgb[:-len(attendu)]
                if set(planche)!={0,255} or int(pas)<2:
                    raise ValueError("Contraste ou pas optique")
                pied=rgb[-len(attendu):]
                return dict(largeur=w,hauteur=h,echelle=scale,lignes=2,pixels=w*2*dy,
                    hauteur_planche=h-2*dy,planche=hashlib.sha256(planche).hexdigest(),
                    divergents=sum(pied[i:i+3]!=attendu[i:i+3] for i in range(0,len(pied),3)))
        if cols<20 or corps<2:
            raise ValueError("Surface incompatible")
        rows=[part for line in lignes for part in
              ([line[j:j+cols] for j in range(0,len(line),cols)] or [""])]
        pages=max(1,(len(rows)+corps-1)//corps)
        verdict="OK" if lignes[-1].startswith("VERDICT PASSIF OK") else "REFUS"
        premier=(pages-1)*corps
        titre="NovaOS | Diagnostic passif des decodeurs VT-d"
        if titre in rows:
            # Le noyau ouvre la synthèse avant ses mesures. Les anciennes
            # captures commencent directement au titre. Compter le repli.
            indice=lignes.index(titre)
            while indice and lignes[indice-1].startswith("Temps inclusifs us/appels | "):
                indice-=1
            debut=sum(max(1,(len(line)+cols-1)//cols) for line in lignes[:indice])
            premier=max(debut,len(rows)-corps)
        vue=list(enumerate(rows[premier:]))
        vue.append((corps,f"{verdict} | {premier//corps+1}/{pages}"))
        oracle=bytearray(papier*(w*h))
        for row,line in vue:
            for col,ch in enumerate(line[:cols]):
                if moderne:
                    if not " " <= ch <= "~":
                        raise ValueError("Caractère inattendu dans le diagnostic ASCII")
                    pas=(largeur+7)//8
                    debut=(ord(ch)-32)*hauteur*pas
                    for j in range(hauteur):
                        for i in range(largeur):
                            if trame[debut+j*pas+i//8] & (128>>(i%8)):
                                for y in range(row*dy+j*scale,row*dy+(j+1)*scale):
                                    pos=3*(y*w+col*dx+i*scale)
                                    oracle[pos:pos+3*scale]=encre*scale
                    continue
                for j,bits in enumerate(glyphes[ord(ch)]):
                    for i in range(8):
                        if bits & 1<<i:
                            pos=3*((8*row+j)*w+8*col+i)
                            oracle[pos:pos+3]=encre
    else:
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
    differences = 0 if rgb == oracle else sum(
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
