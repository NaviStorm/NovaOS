// SPDX-License-Identifier: MIT
use crate::topologie5i::Function;
use novaos_catalogue::{Blob, Bus, Catalog, Error, Limits, Policy, Target};
#[path = "../../user/ethernet-pci/selection.rs"]
mod pci;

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

pub(super) fn diagnostic(cat: &Catalog, f: &Function, revision: u8) -> Result<&'static str, Error> {
    use pci::{Famille, Profil, Selection};
    let vendor = f.ident as u16;
    let device = (f.ident >> 16) as u16;
    let profil = match pci::choisir(f.class, vendor, device, revision) {
        Selection::Modele(p) => p,
        Selection::Reference(Famille::Alx) => return Ok("alx reference, variante non qualifiee"),
        Selection::Reference(Famille::E1000e) => {
            return Ok("e1000e reference, variante non qualifiee");
        }
        Selection::Inconnue => return Ok("profil inconnu"),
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
        (Profil::AlxB0, "org.novaos.lab.alx") => Ok("alx B0 ELF verifie, simulation"),
        (Profil::I219Tgp, "org.novaos.lab.e1000e") => Ok("e1000e TGP ELF verifie, simulation"),
        (Profil::I82574L, "org.novaos.lab.e1000e") => Ok("e1000e 82574L ELF verifie, laboratoire"),
        _ => Err(Error::Conflict),
    }
}
