// SPDX-License-Identifier: MIT
// La sortie de ce petit producteur est aussi lue par le décodeur Python.
extern crate alloc;
mod annexe_optique;
use annexe_optique::ajouter;
fn exemple(cartes: bool) -> Vec<u8> {
    let mut v = b"NVPCID01\x10\0\0\0\0\0\0\0".to_vec();
    ajouter(&mut v, 99, false, "refus simule", "", |a| {
        a.fonction(
            (0, 1, 0),
            0x139b10de,
            0x030200a2,
            Some((Some("VSEC"), &[(0x600, 0x9001000b), (0x604, 0x02410001)])),
        )?;
        a.fonction(
            (0, 3, 0),
            0xe0a11969,
            0x02000010,
            Some((None, &[(0, 0xe0a11969)])),
        )?;
        a.fonction((0, 2, 0), 1, 2, None)?;
        a.unite(0, 0xfed91000, Err("veto"))?;
        if cartes {
            let mut c = annexe_optique::Cartes::default();
            c.ligne(1, 1, [0xfedc0000, 0x20000, 0, 0])?;
            c.ligne(4, 259, [0xfedc0000, 0x20000, 1, 0xc300000000026001])?;
            c.ligne(2, 1, [0xfed91000, 4096, 0, 0])?;
            for rid in [0x100, 0x300, 0x200] {
                c.ligne(8, rid, [0; 4])?;
            }
            a.cartes(&c)?;
            a.origine(None, "chemin non prouve")?;
        }
        Ok(())
    })
    .unwrap();
    v
}
fn main() {
    use std::io::Write;
    std::io::stdout().write_all(&exemple(true)).unwrap()
}
#[test]
fn annulation_sans_modifier_efi() {
    let mut v = b"NVPCID01\x10\0\0\0\0\0\0\0".to_vec();
    let original = v.clone();
    assert!(
        ajouter(&mut v, 0, false, "", "", |a| a.fonction(
            (0, 0, 0),
            0,
            0,
            Some((None, &[(4095, 0)]))
        ))
        .is_err()
    );
    assert_eq!(v, original);
    v.resize((1 << 20) + 16, 0);
    v[8..12].copy_from_slice(&1048592u32.to_le_bytes());
    let original = v.clone();
    assert!(ajouter(&mut v, 0, false, "", "", |_| Ok(())).is_err());
    assert_eq!(v, original);
}
#[test]
fn longueur_et_prefixe() {
    // Le RID et l'interdiction restent dans l'en-tête binaire.
    // Vérifier aussi le retour au préfixe intact si le texte est invalide.
    let mut trame=b"NVPCID01\x10\0\0\0\0\0\0\0".to_vec();
    let avant=trame.clone();
    assert!(ajouter(&mut trame,0,false,"","",|a|a.ethernet(254,"x\0")).is_err());
    assert_eq!(trame,avant);
    let texte="MAC Tgp RID 000000fe | DMA IRQ refuses | PHY non remis";
    ajouter(&mut trame,0,false,"","",|a|a.ethernet(254,texte)).unwrap();
    let fin=trame.len()-texte.len();
    assert_eq!(&trame[fin..],texte.as_bytes());
    assert_eq!(&trame[fin-16..fin-12],&[17,1,1,0]);
    assert_eq!(&trame[fin-12..fin-8],&(texte.len() as u32).to_le_bytes());
    assert_eq!(&trame[fin-8..fin],&254u64.to_le_bytes());
    let v = exemple(false);
    assert_eq!(v[8..12], (v.len() as u32).to_le_bytes());
    assert_eq!(&v[16..20], &[12, 0, 1, 0]);
}
