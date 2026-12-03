# SPDX-License-Identifier: MIT
"""Observation Q35 du mapping BSP, sans lecture dispensée au noyau."""
import re
import subprocess

VA = 0xffffc90002000000  # SCRATCH du lecteur firmware x86_64.
MASQUE = 0x000ffffffffff000


def exiger(valide, message):
    if not valide:
        raise ValueError(message)


def table_symboles(elf):
    """Résoudre dans l’ELF courant les lecteurs et le retour de leur propre RDMSR PAT."""
    nm = subprocess.check_output(["llvm-nm", "-S", "--demangle", "--defined-only", elf], text=True)
    symboles = []
    for ligne in nm.splitlines():
        champs = ligne.split(maxsplit=3)
        if len(champs) == 4 and champs[2] in ("t", "T"):
            symboles.append((int(champs[0], 16), int(champs[1], 16), champs[3]))
    return symboles


def retour_pat(elf, candidats):
    exiger(len(candidats) == 1, "Site d’observation PAT absent ou ambigu")
    a, n = candidats[0]
    code = subprocess.check_output(["llvm-objdump", "-d", "--no-show-raw-insn",
        "--start-address=" + hex(a), "--stop-address=" + hex(a+n), elf], text=True)
    retour, = re.findall(r'(?m)^\s*[0-9a-f]+:\s+movl\s+\$0x277, %ecx[^\n]*\n'
                         r'\s*[0-9a-f]+:\s+rdmsr\s*\n\s*([0-9a-f]+):', code)
    return int(retour, 16)


def points(elf):
    symboles = table_symboles(elf)
    resultat = {}
    for nom, type_etat in (("observer", "Etat"), ("interrupteur", "Interrupteur")):
        prefixe = "novaos::admission_a8::registres_usb::" + nom + "::<"
        lecteur, = [a for a, _, s in symboles if s.startswith(prefixe) and s.endswith(">")]
        candidats = [(b, t) for b, t, s in symboles if s.startswith("<novaos::heap::global::KernelAllocator>::with::")
                     and "registres_usb::" + type_etat + "," in s and "Observation>::xhci::" in s]
        exiger(len(candidats)==1,"Lecteur MMIO absent ou ambigu")
        base, taille=candidats[0]
        code=subprocess.check_output(["llvm-objdump","-d","--no-show-raw-insn",
            "--start-address="+hex(base),"--stop-address="+hex(base+taille),elf],text=True)
        helper=[(a,n) for a,n,s in symboles if s=="novaos::arch::x86_64::paging::device_cache"]
        appels=[] if len(helper)!=1 else re.findall(
            rf"(?m)^\s*([0-9a-f]+):\s+callq?\s+{helper[0][0]:#x}\b",code)
        if appels:
            exiger(len(appels)==1,"Appel PAT ambigu dans le lecteur")
            chemin=[int(appels[0],16),retour_pat(elf,helper)]
        else:
            chemin=[retour_pat(elf,candidats)]
        resultat[nom]=(chemin,lecteur)
    return resultat


def registres(q):
    texte = q.call("human-monitor-command", **{"command-line": "info registers"})
    return {k: int(v, 16) for k, v in re.findall(r'\b(RAX|RDX|RCX|CR0|CR3|CR4|EFER)=([0-9a-fA-F]+)', texte)}


def photographie(q, ram):
    from sonde import cpu_flatview, hmp
    vue = cpu_flatview(hmp(q, "info mtree -f"))
    plages = [(int(a, 16), int(b, 16) + 1) for a, b in re.findall(
        r"(?m)^\s*([0-9a-f]+)-([0-9a-f]+) \(prio -?\d+, ram\): pc\.ram(?:\s|$)", vue)]
    r = registres(q)
    mots = []
    table = r["CR3"] & MASQUE
    exiger(not r["CR4"] & (1 << 12), "Profil quatre niveaux requis")
    for shift in (39, 30, 21, 12):
        exiger(0 < table < ram << 20 and sum(a <= table and table+4096 <= b for a,b in plages) == 1,
               "Table CPU hors de la RAM ordinaire Q35")
        pa = table + 8 * ((VA >> shift) & 511)
        brut = q.call("human-monitor-command", **{"command-line": f"xp /1gx {pa:#x}"})
        lecture = re.fullmatch(r'\s*([0-9a-fA-F]+):\s*0x([0-9a-fA-F]{16})\s*', brut)
        exiger(lecture and int(lecture[1], 16) == pa, "Lecture physique du PTE incomplète")
        mot = int(lecture[2], 16)
        mots.append([pa, mot])
        if not mot & 1:
            break
        exiger(shift == 12 or not mot & 128, "Grande page au lieu de la réservation privée")
        table = mot & MASQUE
    return {"cr3":r["CR3"], "cr0":r["CR0"], "cr4":r["CR4"], "efer":r["EFER"], "mots":mots,
            "ram_ordinaire":plages}


def observer(q, d, elf, atteindre, ram):
    regions = [r for bus in q.call("query-pci") for dev in bus["devices"] if dev["qdev_id"] == "usb"
               for r in dev["regions"] if r["bar"] == 0 and r["type"] == "memory"]
    exiger(len(regions) == 1, "BAR du contrôleur QMP")
    s = {"bar0":regions[0]["address"], "taille":regions[0]["size"], "ram_mio":ram, "va":VA}
    for nom, (chemin, lecteur) in points(elf).items():
        for adresse in chemin:
            atteindre(d, adresse)
        retour_pat=chemin[-1]
        r = registres(q)
        exiger(r["RCX"] == 0x277, "MSR différent de IA32_PAT")
        pat = ((r["RDX"] & 0xffffffff) << 32) | (r["RAX"] & 0xffffffff)
        atteindre(d, lecteur)
        s[nom] = dict(pat=pat, rip_pat=retour_pat, rip_lecteur=lecteur, page=photographie(q, ram))
    return s


def verifier(s, rts):
    """Recalcul hors VM des droits effectifs et du type PAT à partir des mots physiques."""
    exiger(s["va"] == VA and s["ram_mio"] == 384 and s["bar0"] >= (384 << 20),
           "Ressources Q35 de la preuve CPU")
    exiger(rts & 31 == 0 and rts + 64 <= s["taille"], "Fenêtre runtime hors du BAR QMP")
    verifier_feuillets(s, [("observer", s["bar0"]), ("interrupteur", (s["bar0"] + rts + 32) & ~4095), ("terminal", None)])


def verifier_feuillets(s, attendus):
    exiger(s["va"] == VA and s["ram_mio"] == 384, "Géométrie BSP")
    for nom, base in attendus:
        p = s[nom]["page"]
        cr3 = p["cr3"] & MASQUE
        exiger(p["cr0"] & (1 << 16) and p["efer"] & (1 << 11) and not p["cr4"] & (1 << 12), "WP, NXE ou LA57")
        mots = p["mots"]
        exiger(1 <= len(mots) <= 4, "Profondeur de table")
        for i, (pa, mot) in enumerate(mots):
            shift = 39 - 9*i
            exiger(0 < cr3 < s["ram_mio"] << 20 and pa == cr3 + ((VA >> shift) & 511)*8 and
                   sum(a <= cr3 and cr3+4096 <= b for a,b in p["ram_ordinaire"]) == 1,
                   "Chaîne de PTE incohérente")
            if i+1 < len(mots):
                exiger(mot & 1 and not mot & 128, "Niveau intermédiaire absent ou grande page")
            cr3 = mot & MASQUE
        fin = mots[-1][1]
        if base is None:
            exiger(not fin & 1, "Mapping résiduel au verdict")
            continue
        exiger(len(mots) == 4 and fin & 1 and cr3 == base and not fin & 6 and fin >> 63 == 1,
               "Frame, écriture, utilisateur ou exécution sur le feuillet MMIO")
        indice = ((fin >> 3) & 3) | ((fin >> 5) & 4)
        exiger((s[nom]["pat"] >> (8*indice)) & 255 == 0, "Type PAT différent de UC")
