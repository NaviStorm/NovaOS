# SPDX-License-Identifier: MIT
"""Pair privé supplémentaire. Les charges proviennent d'une graine tirée par
le pair après construction. La même trace doit se relire octet par octet.
"""
import hashlib
import struct

from liaison_pci import Connexion, Liaison, MASQUE, PORT, PREFIXE
from suite_ip import DEBUT, LOCAL, PEER, checksum, ip, parse, repondre, tcp, verifier

LL=ip("fe80::5054:ff:fe12:3456")
GW=ip("fe80::2")
A=ip("2001:db8:30:0:5054:ff:fe12:3456")
B=ip("2001:db8:40::2")


def somme(s,d,b):
    return checksum(s+d+struct.pack("!I3xB",len(b),58)+b)


def icmp(s,d,b,hop):
    b=b[:2]+struct.pack("!H",somme(s,d,b))+b[4:]
    return LOCAL+PEER+b"\x86\xdd"+struct.pack("!IHBB",6<<28,len(b),58,hop)+s+d+b


def annonce(duree):
    pio=struct.pack("!BBBBIII",3,4,64,192,60,40,0)+ip("2001:db8:30::")
    return icmp(GW,LL,struct.pack("!BBHBBHII",134,0,0,64,0,duree,0,0)+b"\x01\x01"+PEER+pio,255)


def route(f,i):
    s,d,b=f[22:38],f[38:54],f[54:]
    verifier(f[6:14]==LOCAL+b"\x86\xdd" and f[14]>>4==6 and f[20]==58 and
             len(b)==int.from_bytes(f[18:20],"big") and not somme(s,d,b) and b[1]==0,"ICMPv6")
    if i in (0,2,4):
        verifier((s,d,f[:6],f[21])==(LL,ip("ff02::2"),bytes.fromhex("333300000002"),255)
                 and b[0]==133 and b[4:]==bytes(4)+b"\x01\x01"+LOCAL,"sollicitation")
        return annonce(0 if i==4 else 30)
    if i==1:
        verifier((s,d,f[:6],f[21])==(bytes(16),ip("ff02::1:ff12:3456"),bytes.fromhex("3333ff123456"),255)
                 and b[0]==135 and b[4:]==bytes(4)+A and A not in (GW,B,LL),"sonde adresse privée")
        return None
    verifier(i==3 and (s,d,f[:6],f[21])==(A,B,PEER,64) and b[0]==128 and
             len(b)==12 and b[8:]==b"Nova","source SLAAC et route hors préfixe")
    # La passerelle et la destination sont deux rôles du même pair privé.
    return icmp(B,A,b"\x81\0\0\0"+b[4:],63)


class Flux:
    def __init__(self,graine,i,port,n):
        self.port,self.n,self.i=port,n,i
        self.graine=graine
        self.x=None
        self.y=0x47100000+100000*i
        self.tours=self.octets=0
        self.fin=False
        self.reste=b""

    def paquet(self,flags,b=b""):
        return tcp(6,PORT,self.y,self.x or 0,flags,b,source=self.port)

    def suite(self):
        if self.tours==self.n:
            return self.paquet(17)
        bloc=hashlib.shake_256(self.graine+struct.pack("!II",self.i,self.tours)).digest(48)
        self.reste=bloc[1:2+bloc[0]%47]
        return self.paquet(16,self.reste)

    def recevoir(self,f):
        v,port,seq,ack,flags,_,b=parse(f,distant=self.port)
        verifier(v==6 and port==PORT and not self.fin,"tuple IPv6")
        if self.x is None:
            verifier(flags==18 and not b and ack==self.y+1,"SYN-ACK")
            self.x=(seq+1)&MASQUE
            self.y=ack
            return self.suite()
        verifier(seq==self.x,"séquence IPv6")
        if flags==17:
            verifier(not b and self.tours==self.n and ack==self.y+1,"fermeture")
            self.fin=True
            self.x=(seq+1)&MASQUE
            self.y=ack
            return self.paquet(16)
        verifier(flags in (16,24),"drapeaux IPv6")
        if not b:
            verifier(ack in (self.y,self.y+len(self.reste),self.y+int(self.tours==self.n)),"ACK")
            return None
        verifier(ack==self.y+len(self.reste) and self.reste.startswith(b),"charge ou ACK IPv6")
        self.octets+=len(b)
        self.x=(self.x+len(b))&MASQUE
        self.y+=len(b)
        self.reste=self.reste[len(b):]
        if self.reste:
            return self.paquet(16)
        self.tours+=1
        return self.suite()


class Longue(Liaison):
    secours=True

    def __init__(self,graine,capture=None):
        super().__init__(capture)
        verifier(len(graine)==32,"graine")
        self.graine=graine
        self.v4=Connexion(4,0)
        self.flux=[Flux(graine,i,p,n) for i,(p,n) in enumerate(
            ((43100,240),(43101,72),(43102,64),(43100,128)))]
        self.ra=self.essais=0
        self.debut=self.libre=self.repos=None
        self.reutilise=self.sonde_envoyee=False
        self.perte6=None
        self.reprise6=self.progres6=False
        self.concurrence=False
        self.en_transit={}
        self.doublons=0

    def entrer(self,f):
        if len(self.prefixe)<len(PREFIXE):
            return super().entrer(f)
        verifier(f[6:12]==LOCAL and not self.final,"origine et fin")
        self.tx+=1
        a,b,c,d=self.flux
        # Le RTO du banc est en secondes entières. Un segment peut
        # revenir avant la sortie de son ACK, même sans nouvelle perte.
        # Seule la réplique exacte, avec réponse encore en file, est admise.
        if f in self.en_transit:
            verifier(self.en_transit[f] in self.file,"réponse en transit absente")
            self.livrer(f)
            self.doublons+=1
            return
        if self.ra<5:
            rep=route(f,self.ra)
            self.ra+=1
        elif self.v4.fin and all(x.fin for x in self.flux):
            rep=repondre(f,[None]*DEBUT.index("dns4"))
            self.final=True
        elif f[12:14]==b"\x08\x00":
            v=parse(f)
            if v[-1] and self.perdu is None:
                self.perdu=v
                self.pertes.append(self.tx)
                return
            if v[-1] and not self.repris:
                verifier(v==self.perdu,"reprise IPv4")
                self.repris=True
            rep=self.v4.recevoir(f)
        else:
            port=int.from_bytes(f[56:58],"big")
            verifier(port in (43100,43101,43102),"port IPv6")
            x=(d if self.reutilise else a,b,c)[port-43100]
            verifier(x!=c or self.essais>=2,"troisième SYN admis avant libération")
            v=parse(f,distant=port)
            if v[-1] and x==b and self.perte6 is None:
                self.perte6=v
                self.pertes.append(self.tx)
                return
            if v[-1] and x==b and not self.reprise6:
                verifier(v==self.perte6,"reprise IPv6")
                self.reprise6=True
            if v[-1] and x==a:
                self.concurrence |= b.x is not None and not b.fin
                self.progres6 |= self.perte6 is not None and not self.reprise6
                self.simultane |= self.perdu is not None and not self.repris
            rep=x.recevoir(f)
        self.livrer(f)
        if rep:
            self.file.append(rep)
            self.en_transit[f]=rep

    def sortir(self,t):
        if t<self.prochaine:
            return None
        self.prochaine=t+.035
        a,b,c,d=self.flux
        if self.ra==5 and not self.file:
            if a.x is None and t>=self.syn_a:
                self.syn_a=t+1
                return a.paquet(2)
        if self.ra==5 and a.x is not None and b.x is None and self.debut is None:
            self.debut=t
            return b.paquet(2)
        if b.x is not None and self.essais==0:
            verifier(not a.fin and not b.fin,"deux enfants vivants")
            self.essais=1
            return c.paquet(2)
        if self.libre is not None and t>=self.libre+2 and self.essais==1:
            self.essais+=1
            return c.paquet(2)
        if self.repos is not None and not self.sonde_envoyee and t>=self.repos+3:
            self.sonde_envoyee=True
            return tcp(6,PORT,0x11112222,0,2)
        if self.repos is not None and t>=self.repos+124 and not self.reutilise:
            self.reutilise=True
            return d.paquet(2)
        if self.file:
            f=self.file.popleft()
            self.en_transit={k:v for k,v in self.en_transit.items() if v!=f}
            if b.fin and self.libre is None and f==b.paquet(16):
                self.libre=t
            if a.fin and self.repos is None and f==a.paquet(16):
                self.repos=t
            return f
        return None

    def bilan(self):
        verifier(self.ra==5 and self.final and self.v4.fin and all(x.fin for x in self.flux)
                 and self.essais==2 and self.concurrence and self.reprise6 and self.progres6
                 and self.sonde_envoyee and self.reutilise and self.repris and self.simultane
                 and len(self.pertes)==4 and not self.file,"preuve prolongée incomplète")
        return dict(graine=self.graine.hex(),doublons_en_transit=self.doublons,pertes_tx_base_un=self.pertes,
                    livres_sha256=self.livres.hexdigest(),tx=self.tx,
                    tours=[self.v4.tours]+[x.tours for x in self.flux],
                    octets_v6=[x.octets for x in self.flux],progression_pendant_pertes=True,
                    syn_quota=self.essais,serveurs_t2=["192.0.2.5","fe80::5"],retrait_route=True)


def relire(pair,dates,attendu):
    fil=Longue(bytes.fromhex(attendu["graine"]))
    sonde=fin=0
    delais={}
    for f,t in zip(pair,dates):
        if f[6:12]==LOCAL:
            avant=fil.ra
            anciens=fil.repris,fil.reprise6
            n=len(fil.pertes)
            fil.entrer(f)
            if len(fil.pertes)>n and len(fil.pertes)>2:
                delais[4 if f[12:14]==b"\x08\x00" else 6]=-t
            for v,a,b in zip((4,6),anciens,(fil.repris,fil.reprise6)):
                if b and not a:
                    delais[v]+=t
            if avant==1:sonde=t
            if avant==2:verifier(t-sonde>=10**9,"sonde trop brève")
        else:
            reprise=fil.reutilise
            verifier(fil.sortir(t/1e9)==f,"contenu ou ordre du pair prolongé")
            if fil.repos and not fin:fin=t
            if fil.reutilise and not reprise:silence=t-fin
    verifier(fil.bilan()==attendu and silence>=120*10**9 and all(x>0 for x in delais.values()),"bilan")
    return dict(trames=len(pair),duree_ms=(dates[-1]-dates[0])//10**6,
                reprises_ms={k:v//10**6 for k,v in delais.items()},silence_ms=silence//10**6,**attendu)
