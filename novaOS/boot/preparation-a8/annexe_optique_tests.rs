// SPDX-License-Identifier: MIT
// La sortie de ce petit producteur est aussi lue par le décodeur Python.
extern crate alloc;
mod annexe_optique;
use annexe_optique::ajouter;
fn exemple() -> Vec<u8> {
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
        a.fonction((1, 1, 0), 1, 2, None)?;
        a.unite(0, 0xfed91000, Err("veto"))
    })
    .unwrap();
    v
}
fn main() {
    use std::io::Write;
    std::io::stdout().write_all(&exemple()).unwrap()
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
    let v = exemple();
    assert_eq!(v[8..12], (v.len() as u32).to_le_bytes());
    assert_eq!(&v[16..20], &[12, 0, 1, 0]);
}
