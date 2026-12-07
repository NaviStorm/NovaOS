//! Client de flux du banc. Seules les deux capacités IPC applicatives lui sont confiées.
#![no_std]
#![no_main]
#[allow(dead_code)]
#[path = "../storage/runtime.rs"]
mod runtime;
use nova_system::tcp::{self, Endpoint, Ip, Session, Socket};
#[cfg(ethernet_config)]
mod config_app;
use runtime::{DENIED, REFUSED, Result, TIMED_OUT, WOULD_BLOCK};
fn wait<T>(mut op: impl FnMut() -> Result<T>) -> Result<T> {
    let start = runtime::value(runtime::call(runtime::CLOCK_UTC, 0, 0, 0))?;
    loop {
        match op() {
            Err(WOULD_BLOCK) => {}
            r => return r,
        }
        let now = runtime::value(runtime::call(runtime::CLOCK_UTC, 0, 0, 0))?;
        if now < start || now - start >= 40 {
            return Err(TIMED_OUT);
        }
        runtime::value(runtime::call(runtime::THREAD_YIELD, 0, 0, 0))?;
    }
}
fn write(s: &mut Session, h: Socket, mut bytes: &[u8]) -> Result<()> {
    while !bytes.is_empty() {
        let n = match s.send(h, bytes) {
            Err(WOULD_BLOCK) => {
                s.wait(h, tcp::WRITABLE, 2500)?;
                continue;
            }
            r => r?,
        };
        bytes = &bytes[n..]
    }
    Ok(())
}
fn ip(last: u8) -> Ip {
    if cfg!(tcp_active_v6) {
        Ip::V6([32, 1, 13, 184, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, last])
    } else {
        Ip::V4([192, 0, 2, last])
    }
}
fn exercise() -> Result<()> {
    #[cfg(ethernet_config)]
    let (mut admin,mut datagrams)=config_app::prepare()?;
    let mut session = Session::new(runtime::config(1), runtime::config(2));
    let probe = session.socket(tcp::TX)?;
    session.bind(
        probe,
        Endpoint {
            ip: ip(1),
            port: 42101,
        },
    )?;
    if session.listen(probe) != Err(DENIED) {
        return Err(REFUSED);
    }
    session.close(probe)?;
    if session.status(probe).err() != Some(tcp::REVOKED) {
        return Err(REFUSED);
    }
    let h = session.socket(tcp::RX | tcp::TX)?;
    if session.socket(tcp::RX) != Err(tcp::LIMIT) {
        return Err(REFUSED);
    }
    if session.bind(
        h,
        Endpoint {
            ip: ip(1),
            port: 42102,
        },
    ) != Err(DENIED)
    {
        return Err(REFUSED);
    }
    session.bind(
        h,
        Endpoint {
            ip: ip(1),
            port: 42101,
        },
    )?;
    session.connect(
        h,
        Endpoint {
            ip: ip(2),
            port: 43100,
        },
    )?;
    session.wait(h, tcp::WRITABLE, 2500)?;
    #[cfg(ethernet_config)]
    config_app::concurrent(&mut admin,&mut datagrams,cfg!(tcp_active_v6))?;
    if session.status(h)?.state != 3 {
        return Err(REFUSED);
    }
    // Aucun octet de défi n'arrive avant la fin du premier envoi.
    if session.wait(h, tcp::READABLE, 2) != Err(TIMED_OUT) {
        return Err(REFUSED);
    }
    // 2053 octets en plusieurs écritures, puis un défi du serveur indépendant.
    let mut b = [0u8; 79];
    let mut sent = 0;
    while sent < 2053 {
        let n = b.len().min(2053 - sent);
        for (i, c) in b[..n].iter_mut().enumerate() {
            *c = ((sent + i) * 73 + 11) as u8
        }
        write(&mut session, h, &b[..n])?;
        sent += n
    }
    let mut hash = 0xcbf29ce484222325u64;
    let mut count = 0;
    while count < 1847 {
        let n = match session.recv(h, &mut b) {
            Err(WOULD_BLOCK) => {
                session.wait(h, tcp::READABLE, 2500)?;
                continue;
            }
            r => r?,
        };
        if n == 0 || count + n > 1847 {
            return Err(REFUSED);
        }
        for &c in &b[..n] {
            hash = (hash ^ u64::from(c)).wrapping_mul(0x100000001b3);
        }
        count += n;
    }
    // B doit avoir perdu ses deux canaux avant la dernière écriture de A.
    wait(|| {
        if runtime::config(14) == 1 {
            Ok(())
        } else {
            Err(WOULD_BLOCK)
        }
    })?;
    write(&mut session, h, &hash.to_be_bytes())?;
    session.shutdown(h)?;
    session.wait(h, tcp::READABLE, 2500)?;
    if session.recv(h, &mut b)? != 0 {
        return Err(REFUSED);
    }
    let state = session.status(h)?;
    if state.retransmissions == 0 {
        return Err(REFUSED);
    }
    // TimeWait conserve la dernière réponse FIN jusqu'à son émission par le service.
    session.revoke(h)
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    runtime::exit(exercise().err().unwrap_or(0))
}
