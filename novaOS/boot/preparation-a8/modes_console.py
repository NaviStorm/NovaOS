"""Contrôle du framebuffer Limine à nova_start et variantes exclusivement Q35."""
from hashlib import blake2b
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from support_a8 import construire, require, verifier


def mesurer(debug, requete, lire):
    def mots(adresse, nombre):
        require(adresse >= 0xffff800000000000 and nombre <= 512,
                "Pointeur ou nombre hors profil d'observation Q35")
        return struct.unpack(f"<{nombre}Q", lire(debug, adresse, nombre*8))

    reponse, = mots(requete+40, 1)
    rev, nombre, liste = mots(reponse, 3)
    require(rev == 1 and nombre == 1, "Framebuffer unique de la VM")
    fb, = mots(liste, 1)
    _, w, h, pitch = mots(fb, 4)
    taille, edid, compte, modes = mots(fb+48, 4)
    require(w > 0 and h > 0 and pitch >= w*4 and 0 < compte <= 512,
            "Géométrie ou énumération GOP")
    natif = None
    if taille or edid:
        require(taille == 128 and edid >= 0xffff800000000000, "Bloc EDID")
        e = lire(debug, edid, taille)
        require(e[:8] == bytes.fromhex("00ffffffffffff00") and not sum(e)%256,
                "Checksum EDID")
        if e[24]&2 and any(e[54:56]):
            natif = [e[56]+((e[58]&240)<<4), e[59]+((e[61]&240)<<4)]
    disponibles = []
    for mode in mots(modes, compte):
        p, x, y = mots(mode, 3)
        bpp, = struct.unpack("<H", lire(debug, mode+24, 2))
        require(x and y and p >= 4*x and bpp == 32, "Mode incompatible annoncé")
        disponibles.append([x, y])
    require([w,h] in disponibles, "Mode sélectionné absent de la liste")
    return dict(largeur=w, hauteur=h, pitch=pitch, natif=natif, modes=disponibles)


def construire_mode(root, largeur, hauteur):
    require(root.name=="vtd-mmio-physique" and root.parent.name=="OS-build" and
            not root.stat().st_mode & 0o077 and largeur>0 and hauteur>0,
            "Répertoire privé du banc")
    nom=f"{largeur}x{hauteur}"
    stage=root/"modes"/nom
    base=root/"final/stage"
    conf=(base/"limine.conf").read_bytes()
    require(conf.count(b"    protocol: limine\n")==1 and b"resolution:" not in conf,
            "Configuration de base")
    conf+=f"    resolution: {nom}x32\n".encode("ascii")
    chargeur=root/"limine-qualifie/bin"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        pe=Path(tmp)/"BOOTX64.EFI"
        shutil.copyfile(chargeur/"BOOTX64.EFI",pe)
        subprocess.run([chargeur/"limine","enroll-config",pe,blake2b(conf).hexdigest()],check=True)
        contenus={"limine.conf":conf,"BOOTX64.EFI":pe.read_bytes(),
                  **{n:(base/n).read_bytes() for n in ("NOVAOS.ELF","TIERS.TXT")}}
        if stage.exists():
            require(all((stage/n).read_bytes()==v for n,v in contenus.items()),"Variante vidéo périmée")
            return verifier(stage.with_suffix(".img"),stage)
        stage.mkdir(parents=True)
        for n,v in contenus.items():
            with (stage/n).open("xb") as f:
                f.write(v)
    return construire(stage.with_suffix(".img"),stage,68<<20)
