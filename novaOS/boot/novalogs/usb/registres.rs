// SPDX-License-Identifier: MIT
//! Observation passive du premier feuillet xHCI. Aucun registre acquitté.
type Resultat<T> = Result<T, &'static str>;

#[derive(Debug, PartialEq, Eq)]
pub struct Etat {
    pub ports: u8,
    pub connectes: u8,
    pub changements: u8,
    pub run: bool,
    pub halt: bool,
    pub bios: Option<bool>,
    pub os: Option<bool>,
    pub controle_smi: Option<u32>,
    pub commande_active: bool,
    pub contextes_configures: bool,
    pub interruption: bool,
    pub runtime: Option<usize>,
    pub ir0: Result<Option<Interrupteur>, &'static str>,
}

#[derive(Debug, PartialEq, Eq)]
pub struct Interrupteur {
    pub active: bool,
    pub en_attente: bool,
    pub segments: u16,
    pub table_configuree: bool,
    pub dequeue_configure: bool,
    pub gestion_en_cours: bool,
}

/// Seuls les indicateurs sont conservés. Les adresses de DMA ne sont jamais suivies.
pub fn interrupteur(lire: impl Fn(usize) -> Option<u32>) -> Resultat<Interrupteur> {
    let d = |o| {
        lire(o)
            .filter(|v| *v != u32::MAX)
            .ok_or("interrupteur illisible")
    };
    let iman = d(0)?;
    let taille = d(8)?;
    if taille >> 16 != 0 {
        return Err("ERSTSZ invalide");
    }
    let table = (d(16)? & !63 != 0) | (d(20)? != 0);
    let erdp = d(24)?;
    let dequeue = (erdp & !15 != 0) | (d(28)? != 0);
    if d(0)? & 3 != iman & 3 || d(8)? != taille {
        return Err("interrupteur instable");
    }
    Ok(Interrupteur {
        active: iman & 2 != 0,
        en_attente: iman & 1 != 0,
        segments: taille as u16,
        table_configuree: table,
        dequeue_configure: dequeue,
        gestion_en_cours: erdp & 8 != 0,
    })
}

/// Le rapprochement exige un BAR mémoire non préchargeable et son étendue
/// normalisée sur le bus racine. Aucune écriture de dimensionnement PCI.
pub fn bar_vif(d: &dyn Fn(usize) -> Option<u32>, attendu: (u64, u64, u64)) -> Resultat<u64> {
    let (pci, cpu, taille) = attendu;
    let mot = |o| {
        d(o).filter(|v| *v != u32::MAX)
            .ok_or("configuration BAR inaccessible")
    };
    let commande = mot(4)? & 7;
    let bas = mot(16)?;
    if commande & 2 == 0 || !matches!(bas & 15, 0 | 4) {
        return Err("BAR0 xHCI inactif ou type incompatible");
    }
    let haut = if bas & 4 != 0 { mot(20)? } else { 0 };
    let base = (u64::from(haut) << 32) | u64::from(bas & !15);
    if base != pci
        || cpu != pci
        || base == 0
        || taille < 4096
        || !taille.is_power_of_two()
        || base % taille != 0
        || base.checked_add(taille).is_none()
    {
        return Err("BAR0 xHCI contradictoire ou traduit");
    }
    if mot(4)? & 7 != commande || mot(16)? != bas || bas & 4 != 0 && mot(20)? != haut {
        return Err("BAR0 xHCI instable");
    }
    Ok(base)
}

/// Les décalages proviennent des capacités xHCI. La fenêtre accordée reste
/// bornée au premier feuillet et toutes les lectures sont alignées sur un DWORD.
pub fn observer(lire: impl Fn(usize) -> Option<u32>, efi: [u32; 7]) -> Resultat<Etat> {
    let reg = |o: usize| {
        if o > 4092 || o % 4 != 0 {
            return Err("registre xHCI hors page attribuee");
        }
        lire(o)
            .filter(|v| *v != u32::MAX)
            .ok_or("registre xHCI inaccessible")
    };
    let version = reg(0)?;
    let capacites = reg(4)?;
    let cap = (version & 255) as usize;
    let ports = (capacites >> 24) as u8;
    if [version, capacites] != efi[..2]
        || version >> 24 != 1
        || cap < 32
        || cap % 4 != 0
        || ports == 0
    {
        return Err("capacites xHCI contradictoires");
    }
    let hcc = reg(16)?;
    let mut ex = (hcc >> 16) as usize * 4;
    let mut legacy = None;
    while ex != 0 {
        // Les capacités étendues peuvent précéder CAPLENGTH (p. ex. QEMU).
        // Les huit DWORD architecturaux initiaux et le bloc opérationnel
        // ne peuvent pas servir de descripteurs de capacité.
        let valide = |o: usize| {
            o >= 0x20
                && !(cap..cap + 0x40).contains(&o)
                && !(cap + 0x400..cap + 0x400 + usize::from(ports) * 16).contains(&o)
        };
        if !valide(ex) {
            return Err("capacite xHCI imbriquee");
        }
        let h = reg(ex)?;
        let pas = ((h >> 8) & 255) as usize * 4;
        if h & 255 == 0 || (h & 255 == 2 && pas != 0 && pas < 16) {
            return Err("capacite xHCI invalide");
        }
        if h & 255 == 1 {
            if legacy.is_some() || pas == 4 || !valide(ex + 4) {
                return Err("capacite legacy ambigue");
            }
            legacy = Some((h, reg(ex + 4)?));
        }
        if pas == 0 {
            break;
        }
        ex += pas;
    }
    let rt = reg(0x18)? as usize;
    let db = reg(0x14)? as usize;
    let runtime = rt.checked_add(0x40).and_then(|fin| {
        let ports_fin = cap + 0x400 + usize::from(ports) * 16;
        let db_fin = db.checked_add(4 * (1 + (capacites & 255) as usize))?;
        (rt >= ports_fin
            && rt % 32 == 0
            && db != 0
            && db % 4 == 0
            && (fin <= db || rt >= db_fin)
            && (capacites >> 8) & 0x7ff != 0)
            .then_some(rt)
    });
    let cmd = reg(cap)?;
    let sts = reg(cap + 4)?;
    let mut connectes = 0;
    let mut changements = 0;
    for port in 0..usize::from(ports) {
        let etat = reg(cap + 0x400 + 16 * port)?;
        connectes += (etat & 1 != 0) as u8;
        changements += (etat & ((0x7f << 17) | (1 << 4) | (1 << 31)) != 0) as u8;
    }
    let crcr = reg(cap + 0x18)?;
    let dcbaap = reg(cap + 0x30)? & !63 != 0 || reg(cap + 0x34)? != 0;
    if reg(0)? != version
        || reg(4)? != capacites
        || reg(16)? != hcc
        || reg(cap)? != cmd
        || reg(cap + 4)? & 1 != sts & 1
    {
        return Err("etat xHCI instable");
    }
    Ok(Etat {
        ports,
        connectes,
        changements,
        run: cmd & 1 != 0,
        halt: sts & 1 != 0,
        bios: legacy.map(|(h, _)| h & (1 << 16) != 0),
        os: legacy.map(|(h, _)| h & (1 << 24) != 0),
        controle_smi: legacy.map(|(_, v)| v),
        commande_active: crcr & 8 != 0,
        contextes_configures: dcbaap,
        interruption: sts & 8 != 0,
        runtime,
        ir0: Ok(None),
    })
}

impl Etat {
    /// Un instantané peut interdire la reprise. Même stable, il ne ferme pas
    /// l'intervalle de provenance entre le dernier événement EFI et le noyau.
    pub fn obstacle(&self) -> &'static str {
        if self.bios == Some(true) {
            return "semaphore BIOS occupe";
        }
        if self.os == Some(false) {
            return "semaphore OS non acquis";
        }
        if self.controle_smi.is_some_and(|v| v & 0x0000_e011 != 0) {
            return "SMI legacy arme";
        }
        if self.changements != 0 || self.connectes == 0 {
            return "presence ou continuite USB perdue";
        }
        if self.run || !self.halt || self.commande_active {
            return "controleur ou anneau actif";
        }
        if self.contextes_configures || self.interruption {
            return "contextes ou interruption herites";
        }
        "drainage et incarnation sans preuve continue"
    }
}

/// Vérifie les deux fenêtres mémoire d'un pont transparent à décodage positif.
/// Une limite inférieure à la base désactive la fenêtre. Un pont ne peut
/// décoder le BAR racine observé, même si son enfant a disparu depuis EFI.
fn fenetres_pont(p: &[u32; 14], bar: (u64, u64), lire: &impl Fn(usize) -> u32) -> Resultat<()> {
    let fin = bar
        .0
        .checked_add(bar.1)
        .filter(|_| bar.1 != 0)
        .ok_or("geometrie BAR cible")?;
    let bus = lire(0x18) & 0x00ff_ffff;
    let secondaire = (bus >> 8) & 255;
    let ctl = lire(0x3c) >> 16;
    if p[2] >> 8 != 0x060400
        || bus != p[7]
        || bus & 255 != 0
        || secondaire == 0
        || secondaire > bus >> 16
        || ctl != p[10]
        || ctl & 0x5c != 0
    {
        return Err("pont PCI ambigu, heritage VGA/ISA ou reset");
    }
    for (offset, efi, prefetch) in [(0x20, p[8], false), (0x24, p[9], true)] {
        let registre = lire(offset);
        let largeur = registre & 15;
        if registre != efi || largeur != (registre >> 16) & 15 || largeur > u32::from(prefetch) {
            return Err("fenetre PCI modifiee ou non standard");
        }
        let mut debut = u64::from(registre & 0xfff0) << 16;
        let mut dernier = u64::from(registre & 0xfff00000) | 0xfffff;
        if largeur == 1 {
            let haut = (lire(0x28), lire(0x2c));
            if haut != (p[12], p[13]) || haut != (lire(0x28), lire(0x2c)) {
                return Err("fenetre PCI 64 bits instable");
            }
            if (haut.0 == u32::MAX || haut.1 == u32::MAX)
                && (registre, haut.0, haut.1) != (0x0001fff1, u32::MAX, 0)
            {
                return Err("demi-fenetre PCI illisible");
            }
            debut |= u64::from(haut.0) << 32;
            dernier |= u64::from(haut.1) << 32;
        }
        if debut <= dernier && debut < fin && bar.0 <= dernier {
            return Err("pont aval decode le BAR xHCI");
        }
    }
    Ok(())
}

/// Rapproche un des 256 BDF conventionnels du bus zéro. Les décodeurs
/// étendus de ressources non décrits par les six BAR nécessitent une autre preuve.
pub fn verifier_pair(
    devfn: u8,
    attendu: Option<&[u32; 14]>,
    bar: (u64, u64),
    lire: impl Fn(usize) -> u32,
) -> Resultat<()> {
    let id = lire(0);
    let Some(p) = attendu else {
        return if id == u32::MAX && lire(0) == id {
            Ok(())
        } else {
            Err("fonction PCI inattendue")
        };
    };
    let pont = p[3] & 127 == 1;
    if p[0] != u32::from(devfn)
        || id != p[1]
        || lire(8) != p[2]
        || (lire(12) >> 16) & 255 != p[3]
        || p[3] & 127 > 1
        || lire(4) & 2 != p[4]
        || lire(if pont { 0x38 } else { 0x30 }) != p[11]
        || p[11] & 1 != 0
    {
        return Err("decodeur PCI voisin modifie");
    }
    for j in 0..if pont { 2 } else { 6 } {
        if lire(16 + 4 * j) != p[5 + j] {
            return Err("BAR PCI voisin modifie");
        }
    }
    if pont {
        fenetres_pont(p, bar, &lire)?;
    }
    let mut etendue = false;
    if lire(4) & (1 << 20) != 0 {
        let mut off = (lire(0x34) & 255) as usize;
        let mut vus = 0u64;
        while off != 0 {
            if !(0x40..=0xfc).contains(&off) || off % 4 != 0 || vus & (1u64 << (off / 4)) != 0 {
                return Err("liste PCI ambigue");
            }
            vus |= 1u64 << (off / 4);
            let cap = lire(off);
            if cap == u32::MAX || cap & 255 == 0x14 {
                return Err("allocation PCI etendue");
            }
            etendue |= matches!(cap & 255, 0x07 | 0x10); // PCI-X ou PCI Express.
            off = ((cap >> 8) & 255) as usize;
        }
    }
    let mut off = if etendue { 0x100 } else { 0 };
    while off != 0 {
        let cap = lire(off);
        // Une page conventionnelle sans configuration étendue peut lire tout à un.
        // Cette réponse ne permet pas de borner les décodeurs du voisin.
        if cap == u32::MAX {
            return Err("configuration etendue voisine opaque");
        }
        if matches!(cap & 65535, 0x10 | 0x15 | 0x24) {
            return Err("decodeurs PCI etendus non attribues");
        }
        let suivant = (cap >> 20) as usize;
        if suivant == 0 {
            break;
        }
        if suivant <= off || suivant > 4092 || suivant % 4 != 0 {
            return Err("chaine PCI etendue ambigue");
        }
        off = suivant;
    }
    if lire(0) != id {
        return Err("identite PCI voisine instable");
    }
    Ok(())
}
