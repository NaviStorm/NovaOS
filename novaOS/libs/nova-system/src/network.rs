//! Service réseau v1. Les deux capacités proviennent de la délégation de l'application.
use crate::{abi, runtime};
#[path = "../../../abi/net_config.rs"]
pub mod wire;
pub use wire::{CONFIGURE, Frame, LISTEN, OBSERVE, Op, TRANSMIT};

// Le lanceur délègue un seul canal duplex par processus dans ce profil.
use core::sync::atomic::{AtomicBool, Ordering};
static IN_FLIGHT: AtomicBool = AtomicBool::new(false);
pub(crate) struct RequestGuard;
impl RequestGuard {
    pub(crate) fn acquire() -> Result<Self, u64> {
        IN_FLIGHT
            .compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed)
            .map(|_| Self)
            .map_err(|_| abi::WOULD_BLOCK)
    }
}
impl Drop for RequestGuard {
    fn drop(&mut self) {
        IN_FLIGHT.store(false, Ordering::Release);
    }
}

// Un canal exclusif peut être redécouvert et utilisé successivement pour les trois protocoles.
pub(crate) fn next_tag() -> Result<u64, u64> {
    use core::sync::atomic::{AtomicU64, Ordering};
    static NEXT: AtomicU64 = AtomicU64::new(1);
    NEXT.fetch_update(Ordering::Relaxed, Ordering::Relaxed, |n| {
        (n < (1u64 << 56)).then_some(n + 1)
    })
    .map(|n| (0x4eu64 << 56) | n)
    .map_err(|_| abi::LIMIT)
}

#[repr(C)]
pub struct Session {
    requests: u64,
    replies: u64,
    tag: u64,
}
impl Session {
    /// Descripteur v1 dans la page de démarrage utilisateur NovaOS. Le service authentifie les canaux.
    pub fn from_launch() -> Result<(Self, Frame), u64> {
        if !cfg!(target_os = "none") {
            return Err(abi::DENIED);
        }
        use core::sync::atomic::{AtomicU64, Ordering};
        let word = |index: usize| unsafe {
            (&*(0x401000 as *const AtomicU64).add(index)).load(Ordering::Acquire)
        };
        if word(88) != 0x4e434601 {
            return Err(abi::DENIED);
        }
        Self::discover(word(89), word(90))
    }
    pub fn discover(requests: u64, replies: u64) -> Result<(Self, Frame), u64> {
        if requests == 0 || replies == 0 || requests == replies {
            return Err(abi::DENIED);
        }
        let mut session = Self {
            requests,
            replies,
            tag: 0,
        };
        let info = session.request(Frame::new(Op::Discover))?;
        Ok((session, info))
    }
    /// Capacités directionnelles de cette application pour ouvrir les clients UDP et TCP v1.
    pub fn channels(&self) -> (u64, u64) {
        (self.requests, self.replies)
    }

    /// Une seule opération en vol sur le couple de capacités.
    pub fn request(&mut self, m: Frame) -> Result<Frame, u64> {
        if !m.valid_request() {
            return Err(abi::BAD_ARGUMENT);
        }
        let _guard = RequestGuard::acquire()?;
        let tag = next_tag()?;
        self.tag = tag;
        runtime::send_for(self.requests, tag, &m.encode(), runtime::TIMEOUT)?;
        loop {
            let r = runtime::receive_for(self.replies, runtime::TIMEOUT)?;
            if r.kind != 1 {
                return Err(abi::REVOKED);
            }
            // Les appels de ce canal exclusif sont sérialisés. Ignorer une ancienne réponse.
            if r.tag < tag {
                continue;
            }
            if r.tag != tag {
                return Err(abi::BAD_ARGUMENT);
            }
            let reply = Frame::decode(&r.payload[..r.len as usize]).ok_or(abi::BAD_ARGUMENT)?;
            if reply.op != m.op || reply.interface != m.interface {
                return Err(abi::BAD_ARGUMENT);
            }
            if reply.status != 0 {
                return Err(reply.status.into());
            }
            return Ok(reply);
        }
    }
}

#[repr(C)]
pub struct WireFrame {
    pub bytes: [u8; wire::SIZE],
}
/// Les pointeurs doivent référencer des objets distincts, alignés et accessibles à l'appelant.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_net_v1_discover(
    session: *mut Session,
    information: *mut WireFrame,
) -> u64 {
    if session.is_null() || !session.is_aligned() || information.is_null() {
        return abi::BAD_ARGUMENT;
    }
    match Session::from_launch() {
        Ok((s, info)) => {
            unsafe {
                session.write(s);
                information.write(WireFrame {
                    bytes: info.encode(),
                });
            }
            0
        }
        Err(e) => e,
    }
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_net_v1_request(
    session: *mut Session,
    message: *mut WireFrame,
) -> u64 {
    if session.is_null() || !session.is_aligned() || message.is_null() {
        return abi::BAD_ARGUMENT;
    }
    let frame = unsafe { &mut *message };
    let Some(q) = Frame::decode(&frame.bytes) else {
        return abi::BAD_ARGUMENT;
    };
    match unsafe { &mut *session }.request(q) {
        Ok(r) => {
            frame.bytes = r.encode();
            0
        }
        Err(e) => e,
    }
}

/// Retourne les deux capacités déjà attribuées à l'appelant pour les SDK de transport.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_net_v1_channels(
    session: *const Session,
    requests: *mut u64,
    replies: *mut u64,
) -> u64 {
    if session.is_null()
        || !session.is_aligned()
        || requests.is_null()
        || !requests.is_aligned()
        || replies.is_null()
        || !replies.is_aligned()
        || requests == replies
    {
        return abi::BAD_ARGUMENT;
    }
    let (tx, rx) = unsafe { &*session }.channels();
    if tx == 0 || rx == 0 || tx == rx {
        return abi::DENIED;
    }
    unsafe {
        requests.write(tx);
        replies.write(rx);
    }
    0
}
