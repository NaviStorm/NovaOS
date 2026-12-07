// SPDX-License-Identifier: MIT
//! VT-d §11.4.8. Mesures instantanées uniquement, sans sondage de granularité.
use super::Releve;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Pmr {
    pub etat: u32,
    pub basse: Option<(u32, u32)>,
    pub haute: Option<(u64, u64)>,
}
pub(crate) fn observer(
    cap: u64,
    gsts: u32,
    d: impl Fn(usize) -> u32,
    q: impl Fn(usize) -> u64,
) -> Releve<Option<Pmr>> {
    if cap & 0x60 == 0 {
        return Ok(None);
    }
    let stable = || q(8) == cap && d(0x1c) == gsts;
    let tour = || {
        if !stable() {
            return Err("CAP/GSTS change");
        }
        let etat = d(0x64);
        if !matches!(etat, 0 | 0x80000001) {
            return Err("PMEN invalide ou transition");
        }
        let basse = (cap & 32 != 0).then(|| (d(0x68), d(0x6c)));
        let haute = (cap & 64 != 0).then(|| (q(0x70), q(0x78)));
        if etat != d(0x64) || !stable() {
            return Err("PMR instable");
        }
        Ok(Pmr { etat, basse, haute })
    };
    let a = tour()?;
    if tour()? != a {
        return Err("bornes PMR instables");
    }
    Ok(Some(a))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn registres_conditionnels_et_transition() {
        assert_eq!(observer(0, 0, |_| panic!(), |_| panic!()), Ok(None));
        for cap in [32, 64, 96] {
            let v = observer(
                cap,
                0,
                |o| match o {
                    0x1c => 0,
                    0x64 => 0x80000001,
                    0x68 | 0x6c if cap & 32 != 0 => 4096,
                    _ => panic!(),
                },
                |o| match o {
                    8 => cap,
                    0x70 | 0x78 if cap & 64 != 0 => 1 << 32,
                    _ => panic!(),
                },
            )
            .unwrap()
            .unwrap();
            assert_eq!(v.basse.is_some(), cap & 32 != 0);
            assert_eq!(v.haute.is_some(), cap & 64 != 0);
        }
        for etat in [1, 0x80000000, u32::MAX] {
            assert!(
                observer(
                    32,
                    0,
                    |o| match o {
                        0x1c => 0,
                        0x64 => etat,
                        _ => panic!(),
                    },
                    |_| 32
                )
                .is_err()
            );
        }
        let n = core::cell::Cell::new(0);
        assert!(
            observer(
                64,
                0,
                |_| 0,
                |o| if o == 8 {
                    64
                } else {
                    n.set(n.get() + 4096);
                    n.get()
                }
            )
            .is_err()
        );
    }
}
