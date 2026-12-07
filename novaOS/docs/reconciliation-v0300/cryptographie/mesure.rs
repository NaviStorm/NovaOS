// SPDX-License-Identifier: MIT
// RFC 8032 §7.1 TEST 1, données publiques uniquement. Vérification existante.
// Public test vector only. No key generation and no new primitive.
use ed25519_dalek::{Signature, VerifyingKey};
use std::{hint::black_box, time::Instant};

fn octets<const N: usize>(s: &str) -> [u8; N] {
    assert_eq!(s.len(), 2 * N);
    std::array::from_fn(|i| u8::from_str_radix(&s[2*i..2*i+2], 16).unwrap())
}

fn main() {
    let key = VerifyingKey::from_bytes(&octets(
        "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    )).unwrap();
    let sig = Signature::from_bytes(&octets(concat!(
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155",
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )));
    assert!(key.verify_strict(b"x", &sig).is_err());
    let mut ns = [0u128; 25];
    let lot = || {
        let debut = Instant::now();
        for _ in 0..128 {
            black_box(&key).verify_strict(black_box(b""), black_box(&sig)).unwrap();
        }
        debut.elapsed().as_nanos() / 128
    };
    lot();
    for n in &mut ns { *n = lot(); }
    println!("{} ns {:?}", std::env::consts::ARCH, ns);
    ns.sort_unstable();
    println!("p50={} p95={}", ns[12], ns[23]);
}
