"""Contre-lecture des pixels de la ligne de persistance, par lecture externe de la surface GOP."""
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"live-6a"))
from pixels import FONT, lire, png


def controler(data, texte):
    w,h,rgb=lire(data)
    z=min(3,w//256,h//379)
    if not z:
        raise ValueError("Surface absente")
    haut=(4+13*28)*z
    fond,encre=bytes((16,24,39)),bytes((240,244,248))
    for y in range(10*z):
        for x in range(256*z):
            dx=x//z-4
            dy=y//z
            bit=False
            if dy<8 and 0<=dx<8*len(texte):
                bit=FONT[ord(texte[dx//8])*8+dy]&(1<<(dx%8))
            p=((haut+y)*w+x)*3
            if rgb[p:p+3]!=(encre if bit else fond):
                raise ValueError("Pixels du statut USB discordants")
    return dict(texte=texte,dimensions=[w,h],echelle=z,ligne=28,
                pixels_controles=256*10*z*z,sha256_ppm=sha256(data).hexdigest())
