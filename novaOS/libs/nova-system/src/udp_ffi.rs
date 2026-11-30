//! C ABI in the client process. The caller supplies live, aligned, non-overlapping
//! storage valid for the full call and serializes access to each session.
use super::{Capabilities, Endpoint, Ip, Session, Socket, wire};
use crate::abi::{BAD_ARGUMENT, LIMIT, OK};
use core::{ptr, slice};

#[repr(C)]
#[derive(Clone, Copy)]
pub struct Address {
    family: u8,
    reserved: u8,
    port: u16,
    address: [u8; 16],
}
impl Address {
    fn endpoint(self) -> Result<Endpoint, u64> {
        if self.reserved != 0 {
            return Err(BAD_ARGUMENT);
        }
        let ip = match self.family {
            4 if self.address[4..] == [0; 12] => Ip::V4(self.address[..4].try_into().unwrap()),
            6 => Ip::V6(self.address),
            _ => return Err(BAD_ARGUMENT),
        };
        Ok(Endpoint {
            ip,
            port: self.port,
        })
    }
    fn from_endpoint(e: Endpoint) -> Self {
        let mut a = Self {
            family: 4,
            reserved: 0,
            port: e.port,
            address: [0; 16],
        };
        match e.ip {
            Ip::V4(v) => a.address[..4].copy_from_slice(&v),
            Ip::V6(v) => {
                a.family = 6;
                a.address = v;
            }
        }
        a
    }
}
#[repr(C)]
pub struct Info {
    dropped: u64,
    rights: u16,
    mtu: u16,
    capacity: u16,
    queued: u16,
    error: u8,
    reserved: [u8; 7],
}
impl From<Capabilities> for Info {
    fn from(c: Capabilities) -> Self {
        Self {
            dropped: c.dropped_full,
            rights: c.rights,
            mtu: c.max_payload,
            capacity: c.queue_capacity,
            queued: c.queued,
            error: c.last_service_error,
            reserved: [0; 7],
        }
    }
}
const _: () =
    assert!(size_of::<Session>() == 24 && size_of::<Address>() == 20 && size_of::<Info>() == 24);

fn valid<T>(p: *const T) -> bool {
    !p.is_null() && p.is_aligned()
}
fn status(r: Result<(), u64>) -> u64 {
    r.err().unwrap_or(OK)
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_init(s: *mut Session, requests: u64, replies: u64) -> u64 {
    if !valid(s) || requests == 0 || replies == 0 || requests == replies {
        return BAD_ARGUMENT;
    }
    unsafe {
        ptr::write(s, Session::new(requests, replies));
    }
    OK
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_create(s: *mut Session, rights: u16, out: *mut u64) -> u64 {
    if !valid(s) || !valid(out) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .create(rights)
            .map(|h| unsafe { out.write(h.0) }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_bind(s: *mut Session, h: u64, a: *const Address) -> u64 {
    if !valid(s) || !valid(a) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { a.read() }
            .endpoint()
            .and_then(|addr| unsafe { &mut *s }.bind(Socket(h), addr)),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_send(
    s: *mut Session,
    h: u64,
    a: *const Address,
    p: *const u8,
    n: u64,
) -> u64 {
    if !valid(s) || !valid(a) || (n != 0 && p.is_null()) {
        return BAD_ARGUMENT;
    }
    if n > wire::MAX as u64 {
        return LIMIT;
    }
    let data = if n == 0 {
        &[]
    } else {
        unsafe { slice::from_raw_parts(p, n as usize) }
    };
    status(
        unsafe { a.read() }
            .endpoint()
            .and_then(|addr| unsafe { &mut *s }.send_to(Socket(h), addr, data)),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_receive(
    s: *mut Session,
    h: u64,
    a: *mut Address,
    p: *mut u8,
    n: u64,
    ticks: u64,
    out: *mut u64,
) -> u64 {
    if !valid(s) || !valid(a) || !valid(out) || (n != 0 && p.is_null()) {
        return BAD_ARGUMENT;
    }
    let size = n.min(wire::MAX as u64) as usize;
    let buffer = if size == 0 {
        &mut []
    } else {
        unsafe { slice::from_raw_parts_mut(p, size) }
    };
    status(
        unsafe { &mut *s }
            .recv_from(Socket(h), buffer, ticks)
            .map(|(source, count)| unsafe {
                a.write(Address::from_endpoint(source));
                out.write(count as u64);
            }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_capabilities(s: *mut Session, h: u64, out: *mut Info) -> u64 {
    if !valid(s) || !valid(out) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .capabilities(Socket(h))
            .map(|c| unsafe { out.write(c.into()) }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_close(s: *mut Session, h: u64) -> u64 {
    if !valid(s) {
        return BAD_ARGUMENT;
    }
    status(unsafe { &mut *s }.close(Socket(h)))
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_udp_v1_revoke(s: *mut Session, h: u64) -> u64 {
    if !valid(s) {
        return BAD_ARGUMENT;
    }
    status(unsafe { &mut *s }.revoke(Socket(h)))
}
