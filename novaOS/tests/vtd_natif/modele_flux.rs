// SPDX-License-Identifier: MIT
//! Rejeu déterministe sur tubes. Aucune carte, VM, socket système ou horloge réelle.
//! Le pair Python interprète les octets indépendamment de ces codecs.
#![allow(dead_code)]
#[path = "../../user/ethernet/ipv4.rs"]
mod ipv4;
#[path = "../../user/ethernet/net_wire.rs"]
mod net_wire;
#[path = "../../abi/native.rs"]
mod runtime;
#[path = "../../abi/udp.rs"]
mod socket_ipc;
#[path = "../../user/ethernet/suite_82574.rs"]
mod suite_82574;
#[path = "../../abi/tcp.rs"]
mod tcp_ipc;
#[path = "../../user/ethernet/tcp_session.rs"]
mod tcp_session;
#[path = "../../user/ethernet/tcp_stream.rs"]
mod tcp_stream;
#[path = "../../user/ethernet/udp_wire.rs"]
mod udp_wire;
use net_wire::LAB;
use std::io::{self, BufRead, Write};
use suite_82574::{routeur as ra, tcp_wire};
use tcp_ipc::{self as w, Message as M};
use tcp_stream::{State, Stream};

use suite_82574::auto_link;
#[path = "../../user/ethernet/baux_pci.rs"]
mod baux;
#[path = "../../user/ethernet/dhcp.rs"]
mod dhcp;

fn attributions(lignes: &mut impl Iterator<Item = String>) {
    use dhcp::Phase::*;
    let mut registre = baux::Baux::default();
    let mut choix = [None; 2];
    for (v6, phase, t, xid, perdu) in [
        (false, Discover, 0, 1, false),
        (false, Request, 0, 1, false),
        (true, Discover, 0, 2, false),
        (true, Request, 0, 2, false),
        (false, Renew, 2, 3, false),
        (true, Renew, 2, 4, false),
        (false, Renew, 4, 5, true),
        (true, Renew, 6, 6, true),
        (false, Rebind, 10, 7, false),
        (true, Rebind, 10, 8, false),
    ] {
        let mut tx = [0; 1514];
        let c = &mut choix[v6 as usize];
        let n = baux::requete(v6, phase, xid, *c, &mut tx).unwrap();
        sortir(&tx[..n]);
        io::stdout().flush().unwrap();
        let rep = bloc(&lignes.next().unwrap());
        assert!(registre.actualiser(t));
        if perdu {
            assert!(rep.is_empty() && registre.actif(v6).is_some());
            continue;
        }
        assert!(baux::reponse(v6, phase, xid + 1, *c, &rep).is_none());
        let g = baux::reponse(v6, phase, xid, *c, &rep).unwrap();
        match phase {
            Discover => (),
            Rebind => {
                let ancien = c.unwrap();
                assert_ne!(ancien.server, g.selected.server);
                assert!(baux::reponse(v6, Renew, xid, *c, &rep).is_none());
                assert_eq!(registre.t2(v6), Some(t));
                assert!(registre.relier(v6, g, t));
            }
            _ => assert!(registre.installer(v6, g, t, phase == Renew)),
        }
        *c = Some(g.selected);
    }
    assert!(registre.actualiser(200));
    assert!(
        [true, false]
            .into_iter()
            .all(|v| registre.actif(v).is_some())
    );
    assert!(registre.actualiser(230));
    assert!(
        [true, false]
            .into_iter()
            .all(|v| registre.actif(v).is_none())
    );
}
fn sortir(f: &[u8]) {
    assert!(suite_82574::admis(f, true));
    for b in f {
        print!("{b:02x}")
    }
    println!();
}
fn bloc(s: &str) -> Vec<u8> {
    assert!(s.len() % 2 == 0);
    let b: Vec<u8> = (0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap())
        .collect();
    assert!(b.is_empty() || suite_82574::admis(&b, false));
    b
}
fn main() {
    let mut lignes = io::stdin().lock().lines().map(Result::unwrap);
    let mut tx = [0; 1514];
    if std::env::args().nth(1).as_deref() == Some("--historique") {
        let mut n = 0;
        for ligne in lignes {
            let (sens, s) = ligne.split_once(' ').unwrap();
            let f: Vec<u8> = (0..s.len())
                .step_by(2)
                .map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap())
                .collect();
            let tx = match sens {
                "tx" => true,
                "rx" => false,
                _ => panic!("sens"),
            };
            assert!(suite_82574::admis(&f, tx), "trame {}", n + 1);
            assert!(!suite_82574::admis(&f, !tx), "mauvais sens {}", n + 1);
            n += 1;
        }
        assert_eq!(n, 930);
        println!("930");
        return;
    }
    attributions(&mut lignes);
    let mut annonce = None;
    for i in 0..5 {
        let n = match i {
            0 | 2 | 4 => ra::solliciter(&mut tx),
            1 => ra::sonder(&mut tx),
            _ => ra::emettre(annonce.unwrap(), 4, 42, &mut tx),
        }
        .unwrap();
        sortir(&tx[..n]);
        io::stdout().flush().unwrap();
        let rep = bloc(&lignes.next().unwrap());
        match i {
            1 => assert!(rep.is_empty()),
            3 => {
                assert!(ra::retour(annonce.unwrap(), 4, 42, &rep));
                assert!(!ra::retour(annonce.unwrap(), 4, 43, &rep))
            }
            _ => {
                let a = ra::annonce(&rep, i).unwrap();
                assert_eq!(a.chemin(i).is_some(), i != 4);
                annonce = Some(a);
            }
        }
    }
    let routes = suite_82574::entrants();
    let mut s = tcp_session::ecoute::Ecoute::<768, 3>::new(&routes, 2).unwrap();
    let mut ticket = 1;
    let mut m = M::new(w::SOCKET, 0);
    m.value = w::RX | w::TX;
    let root = s.dispatch(ticket, &m, 0).unwrap().unwrap().handle;
    let mut m = M::new(w::BIND, root);
    m.endpoint = Some(w::Endpoint {
        ip: w::Ip::V6(LAB.v6),
        port: 42102,
    });
    for m in [m, M::new(w::LISTEN, root)] {
        ticket += 1;
        assert_eq!(s.dispatch(ticket, &m, 0).unwrap().unwrap().status, 0);
    }
    let r4 = tcp_wire::lab_routes(42102)[0];
    let mut v4 = Stream::<768>::empty();
    v4.open(30000, false, None);
    let (mut tour, mut envoye) = (0u8, false);
    let mut enfants = Vec::new();
    let mut finis = 0;
    let mut precedent = 0;
    for ligne in lignes {
        let (t, f) = ligne.split_once(' ').unwrap();
        let t = t.parse::<u64>().unwrap();
        assert!(t >= precedent);
        precedent = t;
        let f = bloc(f);
        if !f.is_empty() {
            let (r, mac, b) = tcp_wire::decode(&LAB, &f, ipv4::Direction::Rx).unwrap();
            assert_eq!(mac, ipv4::PEER_MAC);
            if r == r4 {
                v4.receive(b, t)
            } else {
                s.input(r, b, t, &mut || Some(40000 + ticket as u32))
            }
        }
        v4.expire(t);
        if v4.state == State::Established && !envoye && tour < 96 {
            assert_eq!(v4.send(&[tour; 48]), Some(48));
            envoye = true;
        }
        let mut b = [0; 48];
        if let Some(48) = v4.recv(&mut b) {
            assert_eq!(b, [tour; 48]);
            tour += 1;
            envoye = false;
        }
        if v4.state == State::CloseWait && !v4.write_closed() {
            assert_eq!(tour, 96);
            assert!(v4.shutdown());
        }
        for v in &mut s.voies {
            v.reap(t)
        }
        let mut appel = |m: M| {
            ticket += 1;
            let r = s.dispatch(ticket, &m, t).unwrap().unwrap();
            if r.status == runtime::WOULD_BLOCK as u8 {
                return None;
            }
            assert_eq!(r.status, 0, "op {}", m.op);
            Some(r)
        };
        if let Some(r) = appel(M::new(w::ACCEPT, root)) {
            enfants.push((r.handle, false))
        }
        assert!(enfants.len() <= 2);
        enfants.retain_mut(|(h, fin)| {
            if *fin {
                let mut m = M::new(w::WAIT, *h);
                m.value = w::TERMINAL;
                if appel(m).is_some() {
                    appel(M::new(w::CLOSE, *h)).unwrap();
                    finis += 1;
                    return false;
                }
            } else {
                let mut m = M::new(w::RECV, *h);
                m.value = 64;
                if let Some(r) = appel(m) {
                    if r.len == 0 {
                        appel(M::new(w::SHUTDOWN, *h)).unwrap();
                        *fin = true;
                    } else {
                        let mut m = M::new(w::SEND, *h);
                        m.len = r.len;
                        m.data[..r.len].copy_from_slice(&r.data[..r.len]);
                        assert_eq!(usize::from(appel(m).unwrap().value), r.len);
                    }
                }
            }
            true
        });
        if finis == 4 && v4.state == State::Closed {
            appel(M::new(w::CLOSE, root)).unwrap();
            assert_eq!(tour, 96);
            assert_eq!(s.satures, 1);
            assert!(s.voies.iter().all(|v| !v.has_socket()));
            println!("fin");
            return;
        }
        if let Some(b) = v4.poll(t) {
            let n = tcp_wire::encode(&LAB, r4, ipv4::PEER_MAC, b, &mut tx).unwrap();
            sortir(&tx[..n]);
        }
        for v in &mut s.voies {
            if let Some(r) = v.route {
                if let Some(b) = v.stream.poll(t) {
                    let n = tcp_wire::encode(&LAB, r, ipv4::PEER_MAC, b, &mut tx).unwrap();
                    sortir(&tx[..n]);
                }
            }
        }
        println!(".");
        io::stdout().flush().unwrap();
    }
    panic!("fin prématurée");
}
