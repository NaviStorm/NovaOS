"""Fixture Q35 : scinder la description Limine, en conservant tous les octets et types."""
import mmap
import struct
import subprocess
from hashlib import sha256
from verifier5n import geometry, fat_files

def symboles_image(image):
    with image.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as data:
        elf=fat_files(data,geometry(data)['NOVAOS'],'NOVAOS')['NOVAOS.ELF']
    ident=struct.pack('<4Q',0xc7b1dd30df4c8b88,0x0a82e883a194f07b,
                      0x67cf3d9d378a806f,0xe304acdfc50c3c62)
    if elf[:6]!=b'\x7fELF\x02\x01' or elf.count(ident)!=1:
        raise ValueError('ELF ou requête Limine ambiguë')
    pos=elf.index(ident)
    entry,ph=struct.unpack_from('<QQ',elf,24)
    step,count=struct.unpack_from('<HH',elf,54)
    request,=[va+pos-off for t,_,off,va,_,size,_,_ in
              (struct.unpack_from('<II6Q',elf,ph+i*step) for i in range(count))
              if t==1 and off<=pos and pos+48<=off+size]
    nm=subprocess.check_output(['llvm-nm','--defined-only','-'],input=elf).decode().splitlines()
    terminal,=[int(l.split()[0],16) for l in nm if l.endswith(' nova_a8_terminal')]
    return {'nova_start':entry,'novaos::boot::MAP':request,'nova_a8_terminal':terminal}

def observer(d,read,req):
    def u64(addr):
        return int.from_bytes(read(d,addr,8),'little')
    resp=u64(req+40)
    count=u64(resp+8)
    pointers=u64(resp+16)
    if not 0<count<=1024: raise ValueError('Nombre de descripteurs Limine')
    desc=[struct.unpack('<3Q',read(d,u64(pointers+8*i),24)) for i in range(count)]
    return dict(descripteurs=desc,sha256=sha256(b''.join(struct.pack('<3Q',*e) for e in desc)).hexdigest())

def partage(d,read,req):
    def u64(addr):
        return int.from_bytes(read(d,addr,8),'little')
    def put(addr,data):
        if d.command(f'M{addr:x},{len(data):x}:{data.hex()}')!='OK' or read(d,addr,len(data))!=data:
            raise ValueError('Relecture de la fixture Limine')
    resp=u64(req+40)
    count=u64(resp+8)
    pointers=u64(resp+16)
    # Limine 10.8.5 réserve exactement 1024 entrées et 1024 pointeurs.
    if not 0<count<1024: raise ValueError('Capacité de la remise')
    slots=[u64(pointers+8*i) for i in range(count)]
    if slots!=[slots[0]+24*i for i in range(count)]: raise ValueError('Remise non contiguë')
    for i,slot in enumerate(slots):
        base,size,kind=struct.unpack('<QQQ',read(d,slot,24))
        if kind==6 and size>=8192: break
    else: raise ValueError('Entrée noyau absente')
    cut=4096+128
    extra=slots[-1]+24
    put(extra,struct.pack('<3Q',base+cut,size-cut,kind))
    put(slot+8,struct.pack('<Q',cut))
    for j in range(count,i+1,-1):
        put(pointers+8*j,struct.pack('<Q',slots[j-1]))
    put(pointers+8*(i+1),struct.pack('<Q',extra))
    put(resp+8,struct.pack('<Q',count+1))
    return dict(base=base,longueur=size,coupure=cut,type=kind,entrees_avant=count)


def frontiere(q, d, lire, symboles, carte):
    """Constat indépendant avant la première instruction du noyau."""
    import re
    from pages_cpu import registres, MASQUE

    def mot(adresse):
        return int.from_bytes(lire(d,adresse,8),"little")

    offset=mot(mot(symboles["novaos::boot::HHDM"]+40)+8)
    p=1<<32
    va=offset+p
    regions=[e for e in carte["descripteurs"] if e[0]<=p<e[0]+e[1]]
    if len(regions)!=1 or regions[0][2]!=0:
        raise ValueError("La frontière doit être de la RAM utilisable")
    table=registres(q)["CR3"] & MASQUE
    chemin=[]
    resolution=None
    for shift in (39,30,21,12):
        if not any(b<=table and table+4096<=b+n and t==5 for b,n,t in carte["descripteurs"]):
            raise ValueError("Table hors des cadres du chargeur")
        adresse=table+8*((va>>shift)&511)
        brut=q.call("human-monitor-command",**{"command-line":f"xp /1gx {adresse:#x}"})
        entree=int(re.search(r":\s*(0x[0-9a-fA-F]+)",brut)[1],16)
        chemin.append([shift,adresse,entree])
        if not entree&1:
            break
        if shift==12 or (shift in (21,30) and entree&128):
            masque=(1<<shift)-1
            resolution=(entree&MASQUE&~masque)|(va&masque)
            break
        table=entree&MASQUE
    efi=mot(symboles["novaos::boot::EFI_MAP"]+40)
    base,n,pas=(mot(efi+i) for i in (8,16,24))
    if not 40<=pas<=256 or n%pas or n>16<<20:
        raise ValueError("Carte EFI")
    voisins=[]
    for i in range(0,n,pas):
        genre,_,debut,_,pages,attr=struct.unpack("<II4Q",lire(d,base+i,40))
        if debut<=p+4096 and debut+4096*pages>=p-4096:
            voisins.append([genre,debut,pages,attr])
    return dict(offset=offset,va=va,ram=regions[0],efi=voisins,chemin=chemin,physique=resolution)


def instantane_test(q, carte):
    """Relire uniquement les sept mots du témoin dans la RAM noyau/modules."""
    import re

    def mot(p):
        texte = q.call("human-monitor-command", **{"command-line": f"xp /1gx {p:#x}"})
        return int(re.search(r":\s*(0x[0-9a-fA-F]+)", texte)[1], 16)

    for base, taille, genre in carte["descripteurs"]:
        if genre != 6 or base % 4096 or taille % 4096 or not taille:
            continue
        for p in (base, base+taille-4096):
            if mot(p) == 0x5445535448444d32:
                noms = ("avant", "dernier_avant", "apres", "dernier_apres", "copies", "dernier_copie")
                return {nom: mot(p+8*i) for i, nom in enumerate(noms, 1)}
    raise ValueError("Témoin descripteurs absent des bords des modules")
