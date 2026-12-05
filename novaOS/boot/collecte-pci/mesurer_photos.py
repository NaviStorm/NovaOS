# SPDX-License-Identifier: MIT
"""Rejeu privé sur raster, sans caméra. Seules les mesures agrégées sont publiables."""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import tempfile
import time
import zlib
from photos import lire
from relire import exiger, decoder, decompresser


def chrono(f):
    mesures=[]
    for _ in range(100):
        t=time.perf_counter_ns()
        b=f()
        mesures.append(time.perf_counter_ns()-t)
    return b,int(statistics.median(mesures))


def lz4(data):
    lib=c.CDLL("/opt/homebrew/opt/lz4/lib/liblz4.dylib")
    lib.LZ4_versionString.restype=c.c_char_p
    buf=c.create_string_buffer(lib.LZ4_compressBound(len(data)))
    dest=c.create_string_buffer(len(data))
    def comp():
        n=lib.LZ4_compress_default(data,buf,len(data),len(buf))
        exiger(n>0,"LZ4")
        return buf.raw[:n]
    def dec(b):
        n=lib.LZ4_decompress_safe(b,dest,len(b),len(data))
        exiger(n==len(data),"LZ4")
        return dest.raw
    return comp,dec,lib.LZ4_versionString().decode()


def convertir(source,dest,photo):
    options=["-resize","75%","-blur","0x0.45","-quality","80"] if photo else []
    subprocess.run(["magick",source,*options,dest],check=True)


def mesurer(racine,travail,source,codec,w,h):
    comp,dec,version=lz4(source)
    # Les comparateurs voyagent comme données brutes NVP2, sans changement de
    # format dans le noyau. Décompression externe pour ces deux témoins seulement.
    entree=source
    if codec=="lz4":
        entree,enc=chrono(comp)
    if codec=="deflate":
        version=zlib.ZLIB_RUNTIME_VERSION
        def deflate():
            z=zlib.compressobj(6,wbits=-15)
            return z.compress(source)+z.flush()
        entree,enc=chrono(deflate)
        dec=lambda b:zlib.decompress(b,-15)
    with tempfile.TemporaryDirectory(dir=travail) as temp:
        p=Path(temp)
        (p/"entree").write_bytes(entree)
        t=subprocess.check_output([racine/"cargo/release/rendu",p/"entree",p,str(w),str(h-36),
                                   "zstd" if codec=="zstd" else "brut"],text=True)
        if t.startswith("REFUS "):
            exiger(codec=="brut","Planche compressée impossible")
            return dict(codec=codec,octets=len(source),qr=0,refus=t.strip(),essais={})
        zippe,n,qr,pas,cols,calcul,rendu=map(int,t.split())
        exiger(zippe==(codec=="zstd"),"Sélection codec")
        flux=(p/"flux").read_bytes()
        if zippe:
            version="ruzstd 0.9.1 Fastest"
            enc=calcul
            dec=lambda b:decompresser(b,len(source))
        if codec=="brut":
            version="NVP2"
            enc=0
            dec=lambda b:b
        b,temps=chrono(lambda:dec(flux))
        exiger(b==source and len(flux)==n,"Retour codec")
        essais={}
        for vue,photo,mosaique in [("planche",False,True),("planche_jpeg",True,True),("individuelles_jpeg",True,False)]:
            images=[]
            for f in ([p/"planche.pgm"] if mosaique else sorted(p.glob("tuile-*.pgm"))):
                image=f.with_suffix(".jpg" if photo else ".png")
                convertir(f,image,photo)
                images.append(image)
            t=time.perf_counter_ns()
            try:
                retour=lire(racine/"lire-qr",images)
                exiger(retour==entree and (retour if zippe else dec(retour))==source,"Octets différents")
                etat="OK"
            except ValueError as e:
                etat=str(e)
            essais[vue]=dict(images=len(images),etat=etat,lecture_ns=time.perf_counter_ns()-t)
        return dict(codec=codec,version=version,octets=n,pourcent_restant=round(100*n/len(source),2),
                    qr=qr,pas=pas,colonnes=cols,encodage_ns=enc,decodage_ns=temps,rendu_ns=rendu,essais=essais)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("outils","collectes","sortie"):
        cli.add_argument(k,type=Path)
    a=cli.parse_args()
    bilan={}
    for nom in ("5684","5687"):
        b=(a.collectes/nom/"rapport.bin").read_bytes()
        bilan[nom]=dict(sha256=decoder(b)["sha256"],octets=len(b),ancien=(len(b)+479)//480)
        for w,h in ((1920,1080),(1366,768),(1024,768)):
            ligne=bilan[nom][f"{w}x{h}"]=[]
            for codec in ("zstd","deflate","lz4","brut"):
                r=mesurer(a.outils,a.sortie.parent,b,codec,w,h)
                ligne.append(r)
                print(nom,w,codec,r["octets"],r["qr"],[v["etat"] for v in r["essais"].values()],flush=True)
    a.sortie.write_text(json.dumps(bilan,indent=2)+"\n")
