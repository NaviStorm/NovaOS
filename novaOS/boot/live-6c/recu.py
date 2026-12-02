"""Reçu 6C version 1. Une autorité de laboratoire possède exactement une VM vivante."""
from dataclasses import dataclass
import struct
import time

DOMAINE = b"NovaOS/QEMU/xHCI/post-EBS/v1".ljust(32, b"\0")
CHAMPS = """generation incarnation segment rid domaine port route slot lun blocs
log_lba log_blocs rapport texte sceau bar taille_bar op doorbell runtime
dci_out dci_in ptr_out gpa_out cycle_out places_out ptr_in gpa_in cycle_in places_in
events gpa_events n_events index_evt cycle_evt tx gpa_tx rx gpa_rx expiration_tsc
dernier_tag acheve reservation taille_bloc defi_tsc unite racine pages_tables usb_pci reseau_pci graphique_pci stockage_pci autres_pci""".split()
DIGESTS = "defi vm boot media image pe elf contrat5q tables prets".split()
TAILLE = 32 + 32*len(DIGESTS) + 8*len(CHAMPS) + 64

def exiger(ok, raison):
    if not ok: raise ValueError(raison)

def decoder(blob, publique, *, domaine=DOMAINE):
    exiger(len(blob)==TAILLE and blob[:32]==domaine,"Type ou taille de reçu")
    publique.verify(blob[-64:],blob[:-64])
    pos=32
    ident={}
    for k in DIGESTS:
        ident[k]=blob[pos:pos+32]
        pos+=32
    vals=dict(zip(CHAMPS,struct.unpack_from("<"+"Q"*len(CHAMPS),blob,pos)))
    return ident,vals

@dataclass
class Session:
    domaine = DOMAINE
    vm: bytes
    boot: bytes
    media: bytes
    defi: bytes
    fin: float
    generation: int = 1
    delivre: bool = False
    consomme: bool = False
    valide: bool = True

    def verifier(self, ident, vals, tick, maintenant):
        exiger(self.valide and not self.consomme and maintenant<self.fin and
               vals["generation"]==self.generation and vals["defi_tsc"]<=tick<vals["expiration_tsc"],
               "Reçu expiré, révoqué ou rejoué")
        exiger(all(ident[k]==getattr(self,k) for k in ("vm","boot","media","defi")),"Substitution de session")

    def signer(self, cle, faits, droits, maintenant=None):
        maintenant=time.monotonic() if maintenant is None else maintenant
        exiger(not self.delivre and set(faits)==set(DIGESTS) and set(droits)==set(CHAMPS) and
               all(len(x)==32 and any(x) for x in faits.values()),"Identité, portée ou seconde émission")
        self.verifier(faits,droits,droits["defi_tsc"],maintenant)
        corps=self.domaine+b"".join(faits[k] for k in DIGESTS)+struct.pack("<"+"Q"*len(CHAMPS),*(droits[k] for k in CHAMPS))
        self.delivre=True
        return corps+cle.sign(corps)

    def prendre(self, blob, publique, faits, droits, tick, maintenant=None):
        ident,vals=decoder(blob,publique,domaine=self.domaine)
        self.verifier(ident,vals,tick,time.monotonic() if maintenant is None else maintenant)
        exiger(self.delivre and ident==faits and vals==droits,"Périmètre du reçu divergent")
        self.consomme=True

    def retrait(self):
        self.valide=False

def preuve_remise(j, etape, libere, activite, media_present):
    """Entrées de deux observateurs : clôture du firmware et état QEMU/véritables feuilles VT-d."""
    exiger(j["signature_5q"] and j["entree_efi"] and j.get("statut_ebs")==0 and j["nova_start"]
           and j.get("keep_iommu_acquitte") is True,"Chaîne EFI incomplète")
    exiger(etape["tes"] and not etape["faute"] and etape["soumises"]==etape["achevees"]>0,"Traduction ou clôture")
    c=etape["controleur"]
    exiger(c.get("arrete") and not c["actif"] and c["decode"] and c["bme"] and
           media_present and len(c["ports"])==1 and len(c["slots"])==1,"Contrôleur ou support sans bail")
    slot,=c["slots"]
    exiger(slot["port"]==c["ports"][0] and slot["route"]==0 and slot["etat"]==3 and
           activite["luns"]==[0] and activite["adresses"]==[[slot["slot"],str(slot["port"])]]
           and not activite["anomalies"] and not activite["vols"],"Incarnation ou transaction pendante")
    evt,=c["evenements"]
    exiger(len(libere)==6 and libere[:4]==[0x31434553424f4e,etape["soumises"],etape["achevees"],evt["erdp"]]
           and libere[4] in (0,1) and libere[4]!=evt["cycle"] and libere[5]==evt["places"],
           "Transmission incomplète de la file d'événements")
    eps=slot["endpoints"]
    exiger(sorted(e["type"] for e in eps)==[2,4,6] and all(e["etat"]==1 and e["dcs"]!=e["prochain_cycle"] for e in eps),
           "Transferts hérités encore publiés")
    return c,slot,evt
