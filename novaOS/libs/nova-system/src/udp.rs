//! Datagram sockets v1 over the caller's two directional IPC capabilities.
pub use crate::abi::{BAD_ARGUMENT, DENIED, LIMIT, REVOKED, TIMED_OUT, WOULD_BLOCK};
use crate::runtime;
#[path = "../../../abi/udp.rs"]
pub(crate) mod wire;
pub use wire::{Endpoint, Ip, RX, TX};
type Result<T> = core::result::Result<T, u64>;
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Socket(u64);
#[repr(C)]
pub struct Session {
    requests: u64,
    replies: u64,
    seq: u64,
}
pub struct Capabilities {
    pub rights: u16,
    pub max_payload: u16,
    pub queue_capacity: u16,
    pub queued: u16,
    pub dropped_full: u64,
    pub last_service_error: u8,
}
impl Session {
    /// Borrow an exclusive request/reply pair provisioned for this application.
    pub fn new(requests: u64, replies: u64) -> Self {
        Self {
            requests,
            replies,
            seq: 0,
        }
    }
    fn rpc(&mut self, m: wire::Message, wait: u64) -> Result<wire::Message> {
        #[cfg(feature = "network-v1")]
        let _guard = crate::network::RequestGuard::acquire()?;
        #[cfg(feature = "network-v1")]
        { self.seq = crate::network::next_tag()?; }
        #[cfg(not(feature = "network-v1"))]
        { self.seq = self.seq.checked_add(1).ok_or(LIMIT)?; }
        let mut bytes = [0; 128];
        let n = m.encode(&mut bytes);
        runtime::send_for(self.requests, self.seq, &bytes[..n], runtime::TIMEOUT)?;
        loop {
            let r = runtime::receive_for(self.replies, wait)?;
            if r.kind != 1 {
                return Err(REVOKED);
            }
            if r.tag < self.seq {
                continue;
            }
            if r.tag != self.seq {
                return Err(BAD_ARGUMENT);
            }
            let reply = wire::Message::decode(&r.payload[..r.len as usize]).ok_or(BAD_ARGUMENT)?;
            if reply.op != m.op || (m.op != wire::CREATE && reply.handle != m.handle) {
                return Err(BAD_ARGUMENT);
            }
            return if reply.status == 0 {
                Ok(reply)
            } else {
                Err(u64::from(reply.status))
            };
        }
    }
    fn request(&mut self, m: wire::Message) -> Result<wire::Message> {
        self.rpc(m, runtime::TIMEOUT)
    }
    pub fn create(&mut self, rights: u16) -> Result<Socket> {
        let mut m = wire::Message::new(wire::CREATE, 0);
        m.value = rights;
        self.request(m).map(|r| Socket(r.handle))
    }
    pub fn bind(&mut self, s: Socket, local: Endpoint) -> Result<()> {
        let mut m = wire::Message::new(wire::BIND, s.0);
        m.endpoint = Some(local);
        self.request(m).map(|_| ())
    }
    pub fn capabilities(&mut self, s: Socket) -> Result<Capabilities> {
        let r = self.request(wire::Message::new(wire::CAPS, s.0))?;
        if r.len != 13 {
            return Err(BAD_ARGUMENT);
        }
        Ok(Capabilities {
            rights: r.value,
            max_payload: r.offset,
            queue_capacity: u16::from_le_bytes(r.data[..2].try_into().unwrap()),
            queued: u16::from_le_bytes(r.data[2..4].try_into().unwrap()),
            dropped_full: u64::from_le_bytes(r.data[4..12].try_into().unwrap()),
            last_service_error: r.data[12],
        })
    }
    /// WOULD_BLOCK means neighbour resolution is pending; no UDP payload was sent.
    pub fn send_to(&mut self, s: Socket, dest: Endpoint, data: &[u8]) -> Result<()> {
        if data.len() > wire::MAX {
            return Err(LIMIT);
        }
        let mut h = wire::Message::new(wire::START_TX, s.0);
        h.endpoint = Some(dest);
        h.value = data.len() as u16;
        self.request(h)?;
        for (i, part) in data.chunks(wire::CHUNK).enumerate() {
            let mut m = wire::Message::new(wire::APPEND, s.0);
            m.offset = (i * wire::CHUNK) as u16;
            m.len = part.len();
            m.data[..part.len()].copy_from_slice(part);
            self.request(m)?;
        }
        self.request(wire::Message::new(wire::TRANSMIT, s.0))
            .map(|_| ())
    }
    /// Zero ticks selects nonblocking queue inspection. A short buffer leaves the packet queued.
    pub fn recv_from(
        &mut self,
        s: Socket,
        out: &mut [u8],
        ticks: u64,
    ) -> Result<(Endpoint, usize)> {
        let mut m = wire::Message::new(wire::READ, s.0);
        if ticks > u64::from(wire::MAX_WAIT) {
            return Err(BAD_ARGUMENT);
        }
        m.value = ticks as u16;
        let h = if ticks == 0 {
            self.request(m)?
        } else {
            match self.rpc(m, ticks) {
                Ok(reply) => reply,
                Err(TIMED_OUT | WOULD_BLOCK) => {
                    // Synchronise les deux files après une expiration. Aucun retrait de la FIFO.
                    self.request(wire::Message::new(wire::DISARM, s.0))?;
                    return Err(TIMED_OUT);
                }
                Err(error) => return Err(error),
            }
        };
        let source = h.endpoint.ok_or(BAD_ARGUMENT)?;
        let n = usize::from(h.value);
        if n > out.len() || n > wire::MAX {
            return Err(LIMIT);
        }
        for (i, dst) in out[..n].chunks_mut(wire::CHUNK).enumerate() {
            let mut m = wire::Message::new(wire::SLICE, s.0);
            m.offset = (i * wire::CHUNK) as u16;
            let r = self.request(m)?;
            if r.len != dst.len() {
                return Err(BAD_ARGUMENT);
            }
            dst.copy_from_slice(&r.data[..r.len]);
        }
        self.request(wire::Message::new(wire::CONSUME, s.0))?;
        Ok((source, n))
    }
    pub fn close(&mut self, s: Socket) -> Result<()> {
        self.request(wire::Message::new(wire::CLOSE, s.0))
            .map(|_| ())
    }
    /// Surrender every socket capability of this session.
    pub fn revoke(&mut self, s: Socket) -> Result<()> {
        self.request(wire::Message::new(wire::REVOKE, s.0))
            .map(|_| ())
    }
}

#[cfg(feature = "udp-v1-ffi")]
#[path = "udp_ffi.rs"]
mod ffi;
