//! Modèle hôte du contrat de dépôt. Aucune commande ne quitte la mémoire du test.
mod bulk;
#[path = "courtier.rs"]
mod courtier;
use courtier::{Courtier, Origine, Plage, Refus, Role, Transport};
use std::cell::{Cell, RefCell};
use std::rc::Rc;

const BLOC: usize = 512;
const N: usize = 80;
const ORIGINE: Origine = Origine {
    epoque: [0x31; 16],
    incarnation: 2,
    generation: 3,
    segment: 0,
    rid: 56,
    route: 0,
    port: 1,
    slot: 3,
    lun: 0,
    domaine: 4,
    taille_bloc: BLOC as u32,
    blocs: N as u64,
};
const LOGS: Plage = Plage { lba: 32, blocs: 32 };
const EXTENTS: [Plage; 3] = [
    Plage { lba: 40, blocs: 4 },
    Plage { lba: 48, blocs: 2 },
    Plage { lba: 51, blocs: 1 },
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Incident {
    Aucun,
    Ecriture,
    Flush,
    Relecture,
    RetraitApres,
    DomaineApres,
}

struct Etat {
    origine: Cell<Origine>,
    protege: Cell<bool>,
    reserve: Cell<bool>,
    incident: Cell<Incident>,
    support: RefCell<Vec<u8>>,
    operations: RefCell<Vec<(Plage, &'static str)>>,
}

struct Modele {
    etat: Rc<Etat>,
    part: Plage,
    fichiers: [Plage; 3],
}

impl Modele {
    fn neuf() -> (Self, Rc<Etat>) {
        let etat = Rc::new(Etat {
            origine: Cell::new(ORIGINE),
            protege: Cell::new(true),
            reserve: Cell::new(false),
            incident: Cell::new(Incident::Aucun),
            support: RefCell::new(vec![0x75; N * BLOC]),
            operations: RefCell::new(Vec::new()),
        });
        (
            Self {
                etat: etat.clone(),
                part: LOGS,
                fichiers: EXTENTS,
            },
            etat,
        )
    }
}

impl Transport for Modele {
    fn identite_verrouillee(&self) -> Result<Origine, Refus> {
        Ok(self.etat.origine.get())
    }
    fn verifier_domaine_et_prets(&self, origine: &Origine) -> Result<(), Refus> {
        if self.etat.protege.get() && self.etat.origine.get() == *origine {
            Ok(())
        } else {
            Err(Refus::Isolation)
        }
    }
    fn reservation_novalogs_exclusive(&mut self) -> Result<(Plage, [Plage; 3]), Refus> {
        if self.etat.reserve.replace(true) {
            return Err(Refus::Occupe);
        }
        Ok((self.part, self.fichiers))
    }
    fn ecrire_flush_relire(
        &mut self,
        origine: &Origine,
        plage: Plage,
        donnees: &[u8],
    ) -> Result<(), Refus> {
        self.verifier_domaine_et_prets(origine)?;
        // Le backend simule les effets incertains d'une coupure à chacun des trois points.
        let mut disque = self.etat.support.borrow_mut();
        let debut = plage.lba as usize * BLOC;
        let fin = debut + plage.blocs as usize * BLOC;
        let zone = disque.get_mut(debut..fin).ok_or(Refus::Geometrie)?;
        self.etat.operations.borrow_mut().push((plage, "WRITE"));
        zone.copy_from_slice(donnees);
        let incident = self.etat.incident.get();
        if incident == Incident::Ecriture {
            return Err(Refus::Quarantaine);
        }
        self.etat.operations.borrow_mut().push((plage, "FLUSH"));
        if incident == Incident::Flush {
            return Err(Refus::Quarantaine);
        }
        self.etat.operations.borrow_mut().push((plage, "READ"));
        if incident == Incident::Relecture || zone != donnees {
            return Err(Refus::Quarantaine);
        }
        if incident == Incident::RetraitApres {
            self.etat.origine.set(Origine {
                incarnation: origine.incarnation + 1,
                ..*origine
            });
        }
        if incident == Incident::DomaineApres {
            self.etat.protege.set(false);
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Eq, PartialEq)]
enum FauteBot {
    Aucune,
    Signature,
    Tag,
    Residu,
    Statut,
    Taille,
    Donnees,
}

struct Fil {
    modele: Modele,
    commandes: Vec<(u8, u32, Plage)>,
    faute: FauteBot,
    tag: u32,
    donnees: Vec<u8>,
}
impl bulk::Pipes for Fil {
    fn origine(&self) -> Result<Origine, Refus> {
        self.modele.identite_verrouillee()
    }
    fn domaine(&self, o: &Origine) -> Result<(), Refus> {
        self.modele.verifier_domaine_et_prets(o)
    }
    fn reserver(&mut self) -> Result<(Plage, [Plage; 3]), Refus> {
        self.modele.reservation_novalogs_exclusive()
    }
    fn sortie(&mut self, _: &Origine, b: &[u8]) -> Result<(), Refus> {
        if b.len() == 31 {
            assert_eq!(&b[..4], b"USBC");
            assert_eq!((b[13], b[14], b[16]), (ORIGINE.lun, 10, 0));
            let op = b[15];
            assert_eq!(b[12], if op == 0x28 { 0x80 } else { 0 });
            self.tag = u32::from_le_bytes(b[4..8].try_into().unwrap());
            let p = Plage {
                lba: u32::from_be_bytes(b[17..21].try_into().unwrap()).into(),
                blocs: u16::from_be_bytes(b[22..24].try_into().unwrap()).into(),
            };
            let len = u32::from_le_bytes(b[8..12].try_into().unwrap());
            assert_eq!(len, if op == 0x35 { 0 } else { p.blocs as u32 * 512 });
            assert_eq!(&b[24..], &[0; 7]);
            self.commandes.push((op, self.tag, p));
        } else {
            self.donnees = b.to_vec();
        }
        Ok(())
    }
    fn entree(&mut self, _: &Origine, b: &mut [u8]) -> Result<(), Refus> {
        if b.len() == 13 {
            b[..4].copy_from_slice(b"USBS");
            b[4..8].copy_from_slice(&self.tag.to_le_bytes());
            match self.faute {
                FauteBot::Signature => b[0] ^= 1,
                FauteBot::Tag => b[4] ^= 1,
                FauteBot::Residu => b[8] = 1,
                FauteBot::Statut => b[12] = 2,
                FauteBot::Taille => return Err(Refus::Quarantaine),
                _ => (),
            }
        } else {
            b.copy_from_slice(&self.donnees);
            if self.faute == FauteBot::Donnees {
                b[0] ^= 1;
            }
        }
        Ok(())
    }
}

fn fil(faute: FauteBot) -> Fil {
    Fil {
        modele: Modele::neuf().0,
        commandes: Vec::new(),
        faute,
        tag: 0,
        donnees: Vec::new(),
    }
}

#[test]
fn bulk_ordonne_les_trois_commandes_et_lie_leurs_reponses() {
    let mut b = bulk::BulkOnly::nouveau(fil(FauteBot::Aucune), 51).unwrap();
    let p = Plage { lba: 48, blocs: 1 };
    b.ecrire_flush_relire(&ORIGINE, p, &[7; 512]).unwrap();
    let f = b.terminer_test();
    assert_eq!(f.commandes, [(0x2a, 52, p), (0x35, 53, p), (0x28, 54, p)]);
    assert_eq!(f.donnees, vec![7; 512]);
}

#[test]
fn bulk_rejette_csw_incertains_et_relecture_divergente() {
    for f in [
        FauteBot::Signature,
        FauteBot::Tag,
        FauteBot::Residu,
        FauteBot::Statut,
        FauteBot::Taille,
        FauteBot::Donnees,
    ] {
        let b = bulk::BulkOnly::nouveau(fil(f), 2).unwrap();
        let mut c = Courtier::ouvrir(b, ORIGINE).unwrap();
        assert_eq!(c.deposer(Role::Prefixe, &[5; 512]), Err(Refus::Quarantaine));
        assert_eq!(
            c.deposer(Role::Terminal, &[0; 512]),
            Err(Refus::Quarantaine)
        );
    }
}

#[test]
fn bulk_refuse_troncature_d_adresse_et_recyclage_de_tag() {
    assert!(matches!(
        bulk::BulkOnly::nouveau(fil(FauteBot::Aucune), u32::MAX),
        Err(Refus::Sequence)
    ));
    let o = Origine {
        blocs: u64::MAX,
        ..ORIGINE
    };
    let f = fil(FauteBot::Aucune);
    f.modele.etat.origine.set(o);
    let mut b = bulk::BulkOnly::nouveau(f, 1).unwrap();
    assert_eq!(
        b.ecrire_flush_relire(
            &o,
            Plage {
                lba: u32::MAX as u64,
                blocs: 2
            },
            &[1; 1024]
        ),
        Err(Refus::Geometrie)
    );
    assert!(b.terminer_test().commandes.is_empty());
}

#[test]
fn depot_entier_sept_secteurs_et_canaris() {
    let (m, e) = Modele::neuf();
    let mut c = Courtier::ouvrir(m, ORIGINE).unwrap();
    let mut attendu = vec![0x75; N * BLOC];
    for (role, pos, n, valeur) in [
        (Role::Prefixe, 48, 1, 1),
        (Role::Terminal, 49, 1, 2),
        (Role::Rapport, 40, 4, 3),
        (Role::Sceau, 51, 1, 4),
    ] {
        let charge = vec![valeur; n * BLOC];
        c.deposer(role, &charge).unwrap();
        attendu[pos * BLOC..(pos + n) * BLOC].copy_from_slice(&charge);
        let ops = e.operations.borrow();
        let cible = Plage {
            lba: pos as u64,
            blocs: n as u64,
        };
        assert_eq!(
            &ops[ops.len() - 3..],
            &[(cible, "WRITE"), (cible, "FLUSH"), (cible, "READ")]
        );
    }
    assert_eq!(*e.support.borrow(), attendu);
    assert_eq!(c.deposer(Role::Sceau, &[0; BLOC]), Err(Refus::Sequence));
    assert_eq!(e.operations.borrow().len(), 12);
}

#[test]
fn sequence_longueur_et_reservation() {
    let (m, e) = Modele::neuf();
    let mut c = Courtier::ouvrir(m, ORIGINE).unwrap();
    assert_eq!(c.deposer(Role::Terminal, &[0; BLOC]), Err(Refus::Sequence));
    for n in [0, 1, 511, 513, 1024] {
        assert_eq!(c.deposer(Role::Prefixe, &vec![0; n]), Err(Refus::Geometrie));
    }
    assert!(e.operations.borrow().is_empty());
    let clone = Modele {
        etat: e.clone(),
        part: LOGS,
        fichiers: EXTENTS,
    };
    assert!(matches!(
        Courtier::ouvrir(clone, ORIGINE),
        Err(Refus::Occupe)
    ));
    c.deposer(Role::Prefixe, &[0; BLOC]).unwrap();
    assert_eq!(c.deposer(Role::Prefixe, &[0; BLOC]), Err(Refus::Sequence));
}

#[test]
fn debordements_et_recouvrements() {
    for (part, files) in [
        (
            Plage {
                lba: u64::MAX - 1,
                blocs: 3,
            },
            EXTENTS,
        ),
        (Plage { lba: 32, blocs: 55 }, EXTENTS),
        (LOGS, [Plage { lba: 31, blocs: 4 }, EXTENTS[1], EXTENTS[2]]),
        (
            LOGS,
            [
                Plage {
                    lba: u64::MAX,
                    blocs: 4,
                },
                EXTENTS[1],
                EXTENTS[2],
            ],
        ),
        (LOGS, [EXTENTS[0], Plage { lba: 43, blocs: 2 }, EXTENTS[2]]),
        (LOGS, [EXTENTS[0], EXTENTS[1], Plage { lba: 49, blocs: 1 }]),
        (LOGS, [Plage { lba: 40, blocs: 0 }, EXTENTS[1], EXTENTS[2]]),
        (LOGS, [EXTENTS[0], Plage { lba: 48, blocs: 3 }, EXTENTS[2]]),
    ] {
        let (mut m, e) = Modele::neuf();
        m.part = part;
        m.fichiers = files;
        assert!(matches!(
            Courtier::ouvrir(m, ORIGINE),
            Err(Refus::Geometrie)
        ));
        assert!(e.operations.borrow().is_empty());
    }
}

#[test]
fn refus_avant_admission() {
    for mauvais in [
        Origine {
            epoque: [0; 16],
            ..ORIGINE
        },
        Origine {
            generation: 0,
            ..ORIGINE
        },
        Origine {
            incarnation: 0,
            ..ORIGINE
        },
        Origine { slot: 0, ..ORIGINE },
        Origine { port: 0, ..ORIGINE },
    ] {
        let (m, e) = Modele::neuf();
        e.origine.set(mauvais);
        assert!(matches!(Courtier::ouvrir(m, mauvais), Err(Refus::SansBail)));
        assert!(!e.reserve.get());
    }
    let (m, e) = Modele::neuf();
    e.protege.set(false);
    assert!(matches!(
        Courtier::ouvrir(m, ORIGINE),
        Err(Refus::Isolation)
    ));
    assert!(!e.reserve.get());
}

#[test]
fn origine_changee_ou_isolement_perdu_avant_transfert() {
    for origine in [
        Origine {
            epoque: [1; 16],
            ..ORIGINE
        },
        Origine {
            incarnation: 9,
            ..ORIGINE
        },
        Origine {
            generation: 9,
            ..ORIGINE
        },
        Origine {
            segment: 1,
            ..ORIGINE
        },
        Origine { rid: 64, ..ORIGINE },
        Origine {
            route: 2,
            ..ORIGINE
        },
        Origine { port: 2, ..ORIGINE },
        Origine { slot: 1, ..ORIGINE },
        Origine { lun: 1, ..ORIGINE },
        Origine {
            domaine: 2,
            ..ORIGINE
        },
        Origine {
            blocs: 70,
            ..ORIGINE
        },
        Origine {
            taille_bloc: 4096,
            ..ORIGINE
        },
        ORIGINE,
    ] {
        let (m, e) = Modele::neuf();
        let mut c = Courtier::ouvrir(m, ORIGINE).unwrap();
        e.origine.set(origine);
        if origine == ORIGINE {
            e.protege.set(false);
        }
        assert!(c.deposer(Role::Prefixe, &[0; BLOC]).is_err());
        assert_eq!(
            c.deposer(Role::Prefixe, &[0; BLOC]),
            Err(Refus::Quarantaine)
        );
        assert!(e.operations.borrow().is_empty());
    }
}

#[test]
fn effets_incertains_condamnent_la_reservation() {
    for incident in [
        Incident::Ecriture,
        Incident::Flush,
        Incident::Relecture,
        Incident::RetraitApres,
        Incident::DomaineApres,
    ] {
        let (m, e) = Modele::neuf();
        let mut c = Courtier::ouvrir(m, ORIGINE).unwrap();
        e.incident.set(incident);
        assert!(c.deposer(Role::Prefixe, &[3; BLOC]).is_err());
        let nombre = e.operations.borrow().len();
        assert_eq!(
            c.deposer(Role::Prefixe, &[0; BLOC]),
            Err(Refus::Quarantaine)
        );
        assert_eq!(
            c.deposer(Role::Terminal, &[0; BLOC]),
            Err(Refus::Quarantaine)
        );
        assert_eq!(e.operations.borrow().len(), nombre);
    }
}
