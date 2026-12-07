# SPDX-License-Identifier: MIT
"""Relecture privée des quatre planches 4f137611, en lecture seule sur les originaux."""
import argparse, hashlib, json, subprocess, sys, tempfile
from pathlib import Path

def ouvrir(source, vision, p, n, nb, x, y, dx, dy, pente, gauche):
    def lire(f):
        return {s for s in subprocess.check_output([vision, f],text=True).splitlines() if s.startswith("NVP2:")}
    def lus():
        return {int.from_bytes(bytes.fromhex(s[5:])[6:8],"big") for s in pages}
    pages=lire(source)
    img=p/"original.png"
    subprocess.run(["sips","-s","format","png",source,"--out",img],check=True,stdout=subprocess.DEVNULL)
    for i in range(nb):
        if i in lus():continue
        row,col=divmod(i,8)
        a=round((x+col*dx-row*gauche)*4032/650)
        b=round((y+row*dy+col*pente)*4032/650)
        for marge in (0,-2,2,4):
            size=round((dx+marge)*4032/650)
            tile=p/"q.png"
            subprocess.run(["magick",img,"-crop",f"{size}x{size}+{a-size//2}+{b-size//2}",
                            "+repage","-colorspace","gray",*(["-contrast-stretch","5%x5%"] if n==5697 else []),"-bordercolor","white","-border","60",tile],check=True)
            for style in ("","-contrast-stretch 5%x5% -resize 180%","-normalize -resize 240%",
                          "-unsharp 0x1+1.3+0.02 -resize 170%","-auto-level -threshold 50% -scale 200%",
                          "-lat 23x23+4% -scale 240%","-resize 200% -rotate 90"):
                v=p/"v.png"
                subprocess.run(["magick",tile,*style.split(),v],check=True)
                pages.update(lire(v))
                if i in lus():break
            if i in lus():break
        print(n,i,sorted(lus()),file=sys.stderr,flush=True)
    if lus()!=set(range(nb)) or len(pages)!=nb:raise ValueError(f"Planche incomplète {n}, pages {lus()}")
    return sorted(pages)

def projection(n,b,j,pages):
    def groupe(t):
        return [r for r in j["enregistrements"] if r["type"]==t]
    bilan,=groupe("bilan_natif")
    usb,=groupe("origine_usb")
    cartes,=groupe("cartes_natives")
    fs=groupe("fonction_native")
    def mot(f,o):
        valeurs=[int(x["brut"],16) for x in f["mots"] if x["offset"]==o]
        if len(valeurs)>1:raise ValueError("mot ambigu")
        return valeurs[0] if valeurs else None
    if bilan["retrait_incertain"] or bilan["arret"] or any(mot(f,4) is None for f in fs):
        raise ValueError("inventaire incomplet")
    def utile(r):
        return {k:v for k,v in r.items() if k not in ("brut","champ_natif","type","index","indicateur")}
    ponts={}
    for f in fs:
        if f["ident_efi"] in ("a1108086","a1138086"):
            if mot(f,0x140)!=0x2201000d or mot(f,0x144)!=15 or mot(f,0x148) is not None:
                raise ValueError("écart ACS Intel")
            ponts[f["bdf"]]=dict(cap=15,controle=None,offset_manquant="148")
    return dict(photo=n,pages=pages,octets=len(b),sha256=j["sha256"],efi=j["sha256_efi"],
        bilan=utile(bilan),usb=utile(usb),acs=ponts,
        fonctions={f["bdf"]:dict(id=f["ident_efi"],classe=f["classe_efi"],commande_012=mot(f,4)&7,
                   bus_18=mot(f,0x18) if int(f["classe_efi"],16)>>16==0x0604 else None,
                   veto=f["motif"]) for f in fs},
        affectations={g["base"]:sorted(g["fonctions_declarees"]) for g in cartes["groupes"] if g["cible"]=="DRHD"},
        unites=[utile(r) for r in groupe("unite_native")])

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ("codec","photos","vision","sortie"):cli.add_argument(arg,type=Path)
    args=cli.parse_args()
    sys.path.insert(0,str(args.codec.resolve()))
    from relire import assembler,decoder
    resultats=[]
    for params in [(5700,3,175,203,164,0,2,0),(5696,2,200,218,282,0,-2,0),
                   (5701,25,94,110,73.5,73,.15,1),(5697,19,88,129,72.7,71.6,-.72,.5)]:
        n=params[0]
        source=args.photos/f"IMG_{n}.HEIC"
        r=args.sortie/str(n)
        r.mkdir(mode=0o700)
        with tempfile.TemporaryDirectory(dir=r) as t:
            pages=ouvrir(source,args.vision,Path(t),*params)
        b=assembler(pages)
        j=decoder(b)
        if j["budget_epuise"] or j["sha256"]!=hashlib.sha256(b).hexdigest():raise ValueError(n)
        (r/"pages.txt").write_text("\n".join(pages)+"\n")
        (r/"rapport.bin").write_bytes(b)
        (r/"rapport.json").write_text(json.dumps(j,indent=2)+"\n")
        resultats.append(projection(n,b,j,len(pages)))
        print(n,len(pages),len(b),j["sha256"],flush=True)
    for n in (5696,5700):
        if (args.sortie/str(n)/"rapport.bin").read_bytes()!=(args.sortie/str(n+1)/"rapport.bin").read_bytes():
            raise ValueError("écart entre les deux transports")
    texte=json.dumps(sorted(resultats,key=lambda x:x["photo"]),indent=2,sort_keys=True)+"\n"
    if texte!=Path(__file__).with_name("physique.json").read_text():raise ValueError("projection différente")
    print("4/4, paires identiques")

if __name__=="__main__":main()
