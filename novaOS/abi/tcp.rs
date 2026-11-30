//! IPC sockets de flux v1. Même enveloppe bornée que UDP, discriminant et opérations propres.
pub use super::socket_ipc::{CHUNK, Endpoint, Ip, Message, RX, TX};
pub const MAGIC: &[u8; 2] = b"TC";
pub const SOCKET: u8 = 1;
pub const BIND: u8 = 2;
pub const LISTEN: u8 = 3;
pub const ACCEPT: u8 = 4;
pub const CONNECT: u8 = 5;
pub const SEND: u8 = 6;
pub const RECV: u8 = 7;
pub const SHUTDOWN: u8 = 8;
pub const CLOSE: u8 = 9;
pub const STATUS: u8 = 10;
pub const REVOKE: u8 = 11;
pub const WAIT: u8 = 12;
pub const READABLE: u16 = 1;
pub const WRITABLE: u16 = 2;
pub const ACCEPTABLE: u16 = 4;
pub const TERMINAL: u16 = 8;
pub const EVENTS: u16 = READABLE | WRITABLE | ACCEPTABLE | TERMINAL;
pub use super::socket_ipc::MAX_WAIT;

pub fn valid(m: &Message) -> bool {
    if m.status != 0 || (m.offset != 0 && m.op != WAIT) || m.len > CHUNK {
        return false;
    }
    if m.op == SOCKET {
        return m.handle == 0
            && m.len == 0
            && m.endpoint.is_none()
            && m.value > 0
            && m.value & !(RX | TX) == 0;
    }
    if m.handle == 0 {
        return false;
    }
    match m.op {
        BIND | CONNECT => m.value == 0 && m.endpoint.is_some() && m.len == 0,
        WAIT => {
            m.len == 0
                && m.endpoint.is_none()
                && m.value != 0
                && m.value & !EVENTS == 0
                && m.offset <= MAX_WAIT
        }
        SEND => m.len > 0 && m.value == 0 && m.endpoint.is_none(),
        RECV => m.len == 0 && m.value > 0 && usize::from(m.value) <= CHUNK && m.endpoint.is_none(),
        LISTEN | ACCEPT | SHUTDOWN | CLOSE | STATUS | REVOKE => {
            m.len == 0 && m.value == 0 && m.endpoint.is_none()
        }
        _ => false,
    }
}
