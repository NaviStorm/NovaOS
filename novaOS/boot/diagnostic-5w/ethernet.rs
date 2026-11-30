// SPDX-License-Identifier: MIT
#[cfg(not(feature = "inventaire-passif"))]
use crate::topologie5i::Function;
use novaos_catalogue::{Blob, Bus, Catalog, Error, Limits, Policy, Target};
#[path = "../../user/ethernet-pci/selection.rs"]
pub(super) mod pci;

pub(super) fn catalogue(p: &Policy) -> Result<Catalog<'_>, Error> {
    let mut c = Catalog::new(p);
    macro_rules! admettre {
        ($famille:literal) => {{
            macro_rules! piece {
                ($ext:literal) => {
                    include_bytes!(concat!(env!("NOVA_PAQUETS_ETHERNET"), "/", $famille, $ext))
                };
            }
            c.admit(
                piece!(".toml"),
                piece!(".sig"),
                &[Blob {
                    isa: "x86_64",
                    bytes: piece!(".pkg01"),
                }],
            )?;
        }};
    }
    admettre!("alx");
    admettre!("e1000e");
    Ok(c)
}

#[cfg(not(feature = "inventaire-passif"))]
pub(super) fn diagnostic(cat: &Catalog, f: &Function, revision: u8) -> Result<&'static str, Error> {
    diagnostic_identite(cat, f.class, f.ident, revision).map(|p| p.1)
}

pub(super) fn diagnostic_identite(
    cat: &Catalog,
    classe: u32,
    ident: u32,
    revision: u8,
) -> Result<(Option<(pci::Profil, [u8; 32])>, &'static str), Error> {
    use pci::{Famille, Profil, Selection};
    let vendor = ident as u16;
    let device = (ident >> 16) as u16;
    let profil = match pci::choisir(classe, vendor, device, revision) {
        Selection::Modele(p) => p,
        Selection::Reference(Famille::Alx) => {
            return Ok((None, "alx reference, variante non qualifiee"));
        }
        Selection::Reference(Famille::E1000e) => {
            return Ok((None, "e1000e reference, variante non qualifiee"));
        }
        Selection::Inconnue => return Ok((None, "profil inconnu")),
    };
    let t = Target {
        revision: 1,
        profile: None,
        attachment: "diagnostic.ethernet",
        bus: Bus::Pci {
            vendor: Some(vendor),
            device: Some(device),
            revision: Some(revision),
            subsystem_vendor: None,
            subsystem_device: None,
            class_base: Some(2),
            subclass: Some(0),
        },
        class: "ethernet",
        isa: "x86_64",
        os: [0, 20, 0],
        abi: 1,
        features: &[],
        caps: &[],
        dma: &[],
        mmio: &[],
        irq: &[],
        allow_class_match: false,
        limits: Limits {
            private_pages: 64,
            roots: 0,
            handles: 4,
            boxes: 0,
            pending: 8,
            dma_pages: 0,
            queues: 0,
            entries: 0,
            irq_routes: 0,
        },
    };
    let plan = cat.select(&t, None)?;
    match (profil, plan.driver()) {
        (Profil::AlxB0, "org.novaos.lab.alx") => Ok((
            Some((profil, plan.image_digest())),
            "alx B0 ELF verifie, simulation",
        )),
        (Profil::I219Tgp, "org.novaos.lab.e1000e") => Ok((
            Some((profil, plan.image_digest())),
            "e1000e TGP ELF verifie, simulation",
        )),
        (Profil::I82574L, "org.novaos.lab.e1000e") => Ok((
            Some((profil, plan.image_digest())),
            "e1000e 82574L ELF verifie, laboratoire",
        )),
        _ => Err(Error::Conflict),
    }
}
