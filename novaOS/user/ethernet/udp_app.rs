//! Deux exécutables témoins distincts utilisent exclusivement la façade publique du SDK.
#![no_std]
#![no_main]
#[allow(dead_code)]
#[path = "../storage/runtime.rs"]
mod runtime;
use nova_system::udp;
use runtime::{BAD_ARGUMENT, DENIED, REVOKED, Result, TIMED_OUT, WOULD_BLOCK};
use udp::{Endpoint, Ip, Session};

fn check(ok: bool) -> Result<()> {
    if ok { Ok(()) } else { Err(BAD_ARGUMENT) }
}
fn rendezvous(word: usize) -> Result<()> {
    for _ in 0..250_000 {
        if runtime::config(word) == 1 {
            return Ok(());
        }
        runtime::value(runtime::call(runtime::THREAD_YIELD, 0, 0, 0))?;
    }
    Err(TIMED_OUT)
}
fn exercise() -> Result<()> {
    let mut session = Session::new(runtime::config(1), runtime::config(2));
    let mut buf = [0; 1472];
    for version in [4, 6] {
        let addr = |host: u8| {
            if version == 4 {
                Ip::V4([192, 0, 2, host])
            } else {
                Ip::V6([0x20, 1, 0x0d, 0xb8, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, host])
            }
        };
        let local = Endpoint {
            ip: addr(1),
            port: 42001,
        };
        let remote = Endpoint {
            ip: addr(2),
            port: 43000,
        };
        let socket = session.create(udp::RX | udp::TX)?;
        check(
            session.bind(
                socket,
                Endpoint {
                    port: 42002,
                    ..local
                },
            ) == Err(DENIED),
        )?;
        session.bind(socket, local)?;
        let caps = session.capabilities(socket)?;
        check(
            caps.queue_capacity == 2
                && caps.queued == 0
                && caps.dropped_full == 0
                && u64::from(caps.last_service_error) == DENIED
                && caps.rights == (udp::RX | udp::TX)
                && caps.max_payload == if version == 4 { 1472 } else { 1452 },
        )?;
        check(
            session.send_to(
                socket,
                Endpoint {
                    port: 43001,
                    ..remote
                },
                b"denied",
            ) == Err(DENIED),
        )?;
        let hello = [b'N', b'U', b'D', b'P', b'A', version];
        let (src, n) = session.recv_from(socket, &mut buf, 2500)?;
        check(src == remote && n > 90 && buf[..6] == hello)?;
        // A a reçu avant toute émission UDP. B peut maintenant utiliser la même famille.
        use core::sync::atomic::{AtomicU64, Ordering};
        unsafe {
            (&*(0x401000 as *const AtomicU64).add(15)).store(u64::from(version), Ordering::Release)
        };
        session.send_to(socket, src, &buf[..n])?;
        let (src, n) = session.recv_from(socket, &mut buf, 2500)?;
        check(src == remote && n == 0)?;
        check(session.recv_from(socket, &mut buf, 0) == Err(WOULD_BLOCK))?;
        check(session.recv_from(socket, &mut buf, 2) == Err(TIMED_OUT))?;
        if version == 4 {
            session.close(socket)?;
            check(matches!(session.capabilities(socket), Err(REVOKED)))?;
            let fresh = session.create(udp::RX)?;
            check(session.bind(fresh, local) == Err(DENIED))?;
            session.close(fresh)?;
        } else {
            rendezvous(14)?;
            session.send_to(socket, remote, b"after-revocation")?;
            let (source, n) = session.recv_from(socket, &mut buf, 2500)?;
            check(source == remote && n == 0)?;
            session.revoke(socket)?;
            check(session.send_to(socket, remote, &hello) == Err(REVOKED))?;
            check(session.recv_from(socket, &mut buf, 0) == Err(REVOKED))?;
        }
    }
    Ok(())
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    runtime::exit(exercise().err().unwrap_or(0))
}
