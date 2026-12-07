//! Native TCP stream sockets v1. One exclusive IPC lane per application.
pub use crate::abi::{BAD_ARGUMENT, DENIED, LIMIT, REFUSED, REVOKED, TIMED_OUT, WOULD_BLOCK};
use crate::runtime;
use crate::udp::wire as socket_ipc;
#[path = "../../../abi/tcp.rs"]
mod wire;
pub use wire::{ACCEPTABLE, Endpoint, Ip, MAX_WAIT, READABLE, RX, TERMINAL, TX, WRITABLE};
type Result<T> = core::result::Result<T, u64>;

#[derive(Clone, Copy, Eq, PartialEq, Debug)]
pub struct Socket(u64);
#[repr(C)]
pub struct Session {
    requests: u64,
    replies: u64,
    next: u64,
}
#[repr(C)]
#[derive(Clone, Copy)]
pub struct Status {
    pub state: u16,
    pub rights: u16,
    pub last_error: u8,
    pub reserved: u8,
    pub rto_seconds: u16,
    pub retransmissions: u64,
}
impl Session {
    pub fn new(requests: u64, replies: u64) -> Self {
        Self {
            requests,
            replies,
            next: 0,
        }
    }
    fn rpc(&mut self, m: wire::Message) -> Result<wire::Message> {
        self.rpc_for(m, runtime::TIMEOUT)
    }
    fn rpc_for(&mut self, m: wire::Message, ticks: u64) -> Result<wire::Message> {
        #[cfg(feature = "network-v1")]
        let _guard = crate::network::RequestGuard::acquire()?;
        #[cfg(feature = "network-v1")]
        { self.next = crate::network::next_tag()?; }
        #[cfg(not(feature = "network-v1"))]
        { self.next = self.next.checked_add(1).ok_or(LIMIT)?; }
        let mut b = [0u8; 128];
        let n = m.encode_for(&mut b, wire::MAGIC);
        runtime::send_for(self.requests, self.next, &b[..n], runtime::TIMEOUT)?;
        loop {
            let reply = runtime::receive_for(self.replies, ticks)?;
            if reply.kind != 1 {
                return Err(REVOKED);
            }
            if reply.tag < self.next {
                continue;
            }
            if reply.tag != self.next {
                return Err(BAD_ARGUMENT);
            }
            let r = wire::Message::decode_for(&reply.payload[..reply.len as usize], wire::MAGIC)
                .ok_or(BAD_ARGUMENT)?;
            if r.op != m.op
                || (r.handle != m.handle && !matches!(m.op, wire::ACCEPT | wire::SOCKET))
            {
                return Err(BAD_ARGUMENT);
            }
            if r.status != 0 {
                return Err(u64::from(r.status));
            }
            return Ok(r);
        }
    }
    pub fn socket(&mut self, rights: u16) -> Result<Socket> {
        let mut m = wire::Message::new(wire::SOCKET, 0);
        m.value = rights;
        self.rpc(m).and_then(|r| {
            if r.handle != 0 {
                Ok(Socket(r.handle))
            } else {
                Err(BAD_ARGUMENT)
            }
        })
    }
    fn address(&mut self, op: u8, s: Socket, endpoint: Endpoint) -> Result<()> {
        let mut m = wire::Message::new(op, s.0);
        m.endpoint = Some(endpoint);
        self.rpc(m).map(|_| ())
    }
    pub fn bind(&mut self, s: Socket, local: Endpoint) -> Result<()> {
        self.address(wire::BIND, s, local)
    }
    /// Starts an active open. Inspect status for handshake completion or timeout.
    pub fn connect(&mut self, s: Socket, peer: Endpoint) -> Result<()> {
        self.address(wire::CONNECT, s, peer)
    }
    pub fn listen(&mut self, s: Socket) -> Result<()> {
        self.simple(wire::LISTEN, s)
    }
    pub fn accept(&mut self, s: Socket) -> Result<(Socket, Endpoint)> {
        let r = self.rpc(wire::Message::new(wire::ACCEPT, s.0))?;
        if r.handle == 0 || r.handle == s.0 {
            return Err(BAD_ARGUMENT);
        }
        Ok((Socket(r.handle), r.endpoint.ok_or(BAD_ARGUMENT)?))
    }
    /// A short successful write transfers ownership of exactly the indicated prefix.
    pub fn send(&mut self, s: Socket, data: &[u8]) -> Result<usize> {
        if data.is_empty() {
            return Err(BAD_ARGUMENT);
        }
        let mut m = wire::Message::new(wire::SEND, s.0);
        let n = data.len().min(wire::CHUNK);
        m.len = n;
        m.data[..n].copy_from_slice(&data[..n]);
        let used = usize::from(self.rpc(m)?.value);
        if used == 0 || used > n {
            return Err(BAD_ARGUMENT);
        }
        Ok(used)
    }
    /// A zero result is EOF. An empty receive queue reports WOULD_BLOCK.
    pub fn recv(&mut self, s: Socket, data: &mut [u8]) -> Result<usize> {
        if data.is_empty() {
            return Err(BAD_ARGUMENT);
        }
        let mut m = wire::Message::new(wire::RECV, s.0);
        m.value = data.len().min(wire::CHUNK) as u16;
        let r = self.rpc(m)?;
        if r.len > data.len() {
            return Err(BAD_ARGUMENT);
        }
        data[..r.len].copy_from_slice(&r.data[..r.len]);
        Ok(r.len)
    }
    fn simple(&mut self, op: u8, s: Socket) -> Result<()> {
        self.rpc(wire::Message::new(op, s.0)).map(|_| ())
    }
    pub fn shutdown(&mut self, s: Socket) -> Result<()> {
        self.simple(wire::SHUTDOWN, s)
    }
    pub fn close(&mut self, s: Socket) -> Result<()> {
        self.simple(wire::CLOSE, s)
    }
    pub fn revoke(&mut self, s: Socket) -> Result<()> {
        self.simple(wire::REVOKE, s)
    }
    /// Level-triggered readiness. Zero ticks polls; expiry leaves stream data and pending accepts intact.
    pub fn wait(&mut self, s: Socket, events: u16, ticks: u16) -> Result<u16> {
        let mut m = wire::Message::new(wire::WAIT, s.0);
        m.value = events;
        m.offset = ticks;
        if !wire::valid(&m) {
            return Err(BAD_ARGUMENT);
        }
        let reply = self.rpc_for(
            m,
            if ticks == 0 {
                runtime::TIMEOUT
            } else {
                u64::from(ticks)
            },
        )?;
        if reply.value == 0 || reply.value & !(events | wire::TERMINAL) != 0 {
            return Err(BAD_ARGUMENT);
        }
        Ok(reply.value)
    }
    pub fn status(&mut self, s: Socket) -> Result<Status> {
        let r = self.rpc(wire::Message::new(wire::STATUS, s.0))?;
        if r.len != 11 {
            return Err(BAD_ARGUMENT);
        }
        Ok(Status {
            state: r.value,
            rights: r.offset,
            last_error: r.data[0],
            reserved: 0,
            rto_seconds: u16::from_le_bytes(r.data[1..3].try_into().unwrap()),
            retransmissions: u64::from_le_bytes(r.data[3..11].try_into().unwrap()),
        })
    }
}
#[cfg(feature = "tcp-v1-ffi")]
#[path = "tcp_ffi.rs"]
mod ffi;
