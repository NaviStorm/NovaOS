//! Partie indépendante du contrôleur. Une destination est choisie par rôle, jamais par LBA client.
//! L'autorité de plate-forme conserve le bail, les réservations et les acquittements.
//! Aucun backend n'est enregistré par les profils physiques.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Origine {
    pub epoque: [u8; 16],
    pub incarnation: u64,
    pub generation: u64,
    pub segment: u16,
    pub rid: u16,
    pub route: u32,
    pub port: u8,
    pub slot: u8,
    pub lun: u8,
    pub domaine: u32,
    pub taille_bloc: u32,
    pub blocs: u64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Plage {
    pub lba: u64,
    pub blocs: u64,
}

impl Plage {
    fn fin(self) -> Option<u64> {
        self.lba.checked_add(self.blocs)
    }
    fn contient(self, p: Self) -> bool {
        p.blocs != 0 && p.lba >= self.lba && self.fin().zip(p.fin()).is_some_and(|(a, b)| b <= a)
    }
}

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Refus {
    SansBail,
    Isolation,
    Geometrie,
    Occupe,
    Sequence,
    Quarantaine,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Role {
    Prefixe,
    Terminal,
    Rapport,
    Sceau,
}

// Une opération de dépôt et sa vérification se déroulent sous la même exclusion
// que les notifications de retrait. Aucun pointeur utilisateur ou CDB libre.
pub trait Transport {
    fn identite_verrouillee(&self) -> Result<Origine, Refus>;
    fn verifier_domaine_et_prets(&self, origine: &Origine) -> Result<(), Refus>;
    fn reservation_novalogs_exclusive(&mut self) -> Result<(Plage, [Plage; 3]), Refus>;
    fn ecrire_flush_relire(
        &mut self,
        origine: &Origine,
        cible: Plage,
        donnees: &[u8],
    ) -> Result<(), Refus>;
}

pub struct Courtier<T> {
    transport: T,
    origine: Origine,
    zones: [Plage; 4],
    prochain: usize,
    quarantaine: bool,
}

impl<T: Transport> Courtier<T> {
    // fichiers provient du lecteur GPT/FAT de confiance : rapport, texte, sceau.
    // Le transport exclusif ne peut être partagé avec un second courtier.
    pub fn ouvrir(mut t: T, amorce: Origine) -> Result<Self, Refus> {
        if amorce.epoque == [0; 16]
            || amorce.incarnation == 0
            || amorce.generation == 0
            || amorce.port == 0
            || amorce.slot == 0
            || t.identite_verrouillee()? != amorce
        {
            return Err(Refus::SansBail);
        }
        t.verifier_domaine_et_prets(&amorce)?;
        let (logs, fichiers) = t.reservation_novalogs_exclusive()?;
        let disque = Plage {
            lba: 0,
            blocs: amorce.blocs,
        };
        if amorce.taille_bloc != 512
            || !disque.contient(logs)
            || fichiers.iter().any(|f| !logs.contient(*f))
            || fichiers.iter().enumerate().any(|(i, a)| {
                fichiers[..i]
                    .iter()
                    .any(|b| a.lba < b.fin().unwrap_or(0) && b.lba < a.fin().unwrap_or(0))
            })
        {
            return Err(Refus::Geometrie);
        }
        let [rapport, texte, sceau] = fichiers;
        if (rapport.blocs, texte.blocs, sceau.blocs) != (4, 2, 1) {
            return Err(Refus::Geometrie);
        }
        Ok(Self {
            transport: t,
            origine: amorce,
            zones: [
                Plage {
                    lba: texte.lba,
                    blocs: 1,
                },
                Plage {
                    lba: texte.lba + 1,
                    blocs: 1,
                },
                rapport,
                sceau,
            ],
            prochain: 0,
            quarantaine: false,
        })
    }

    pub fn deposer(&mut self, role: Role, donnees: &[u8]) -> Result<(), Refus> {
        if self.quarantaine {
            return Err(Refus::Quarantaine);
        }
        if [Role::Prefixe, Role::Terminal, Role::Rapport, Role::Sceau].get(self.prochain)
            != Some(&role)
        {
            return Err(Refus::Sequence);
        }
        let cible = self.zones[self.prochain];
        if donnees.len() as u64 != cible.blocs * u64::from(self.origine.taille_bloc) {
            return Err(Refus::Geometrie);
        }
        // L'échec peut survenir après publication du premier TRB. L'objet devient
        // définitivement inutilisable. Le backend garde ses prêts jusqu'au drainage.
        self.quarantaine = true;
        if self.transport.identite_verrouillee()? != self.origine {
            return Err(Refus::SansBail);
        }
        self.transport.verifier_domaine_et_prets(&self.origine)?;
        self.transport
            .ecrire_flush_relire(&self.origine, cible, donnees)?;
        if self.transport.identite_verrouillee()? != self.origine {
            return Err(Refus::SansBail);
        }
        self.transport.verifier_domaine_et_prets(&self.origine)?;
        self.prochain += 1;
        self.quarantaine = false;
        Ok(())
    }
}
