//! The caller serializes its session and supplies valid, disjoint, aligned buffers.
use super::{BAD_ARGUMENT, Session, Socket, Status, wire};
use crate::socket_ffi::{Address, status, valid};
use core::{ptr, slice};
const _: () =
    assert!(size_of::<Session>() == 24 && size_of::<Address>() == 20 && size_of::<Status>() == 16);

#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_init(s: *mut Session, tx: u64, rx: u64) -> u64 {
    if !valid(s) || tx == 0 || rx == 0 || tx == rx {
        return BAD_ARGUMENT;
    }
    unsafe { ptr::write(s, Session::new(tx, rx)) };
    0
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_socket(s: *mut Session, rights: u16, h: *mut u64) -> u64 {
    if !valid(s) || !valid(h) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .socket(rights)
            .map(|v| unsafe { h.write(v.0) }),
    )
}
macro_rules! address_call {
    ($name:ident,$op:ident) => {
        #[unsafe(no_mangle)]
        pub unsafe extern "C" fn $name(s: *mut Session, h: u64, e: *const Address) -> u64 {
            if !valid(s) || !valid(e) {
                return BAD_ARGUMENT;
            }
            status(
                unsafe { *e }
                    .endpoint()
                    .and_then(|a| unsafe { &mut *s }.$op(Socket(h), a)),
            )
        }
    };
}
address_call!(nova_tcp_v1_bind, bind);
address_call!(nova_tcp_v1_connect, connect);
macro_rules! simple {
    ($name:ident,$op:ident) => {
        #[unsafe(no_mangle)]
        pub unsafe extern "C" fn $name(s: *mut Session, h: u64) -> u64 {
            if !valid(s) {
                return BAD_ARGUMENT;
            }
            status(unsafe { &mut *s }.$op(Socket(h)))
        }
    };
}
simple!(nova_tcp_v1_listen, listen);
simple!(nova_tcp_v1_shutdown, shutdown);
simple!(nova_tcp_v1_close, close);
simple!(nova_tcp_v1_revoke, revoke);

#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_accept(
    s: *mut Session,
    h: u64,
    child: *mut u64,
    e: *mut Address,
) -> u64 {
    if !valid(s) || !valid(child) || !valid(e) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .accept(Socket(h))
            .map(|(v, addr)| unsafe {
                child.write(v.0);
                e.write(Address::from_endpoint(addr))
            }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_send(
    s: *mut Session,
    h: u64,
    data: *const u8,
    len: usize,
    used: *mut usize,
) -> u64 {
    if !valid(s) || data.is_null() || len == 0 || !valid(used) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .send(Socket(h), unsafe {
                slice::from_raw_parts(data, len.min(wire::CHUNK))
            })
            .map(|n| unsafe { used.write(n) }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_recv(
    s: *mut Session,
    h: u64,
    data: *mut u8,
    len: usize,
    used: *mut usize,
) -> u64 {
    if !valid(s) || data.is_null() || len == 0 || !valid(used) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .recv(Socket(h), unsafe {
                slice::from_raw_parts_mut(data, len.min(wire::CHUNK))
            })
            .map(|n| unsafe { used.write(n) }),
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_status(s: *mut Session, h: u64, out: *mut Status) -> u64 {
    if !valid(s) || !valid(out) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .status(Socket(h))
            .map(|v| unsafe { out.write(v) }),
    )
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn nova_tcp_v1_wait(
    s: *mut Session,
    h: u64,
    events: u16,
    ticks: u16,
    ready: *mut u16,
) -> u64 {
    if !valid(s) || !valid(ready) {
        return BAD_ARGUMENT;
    }
    status(
        unsafe { &mut *s }
            .wait(Socket(h), events, ticks)
            .map(|v| unsafe { ready.write(v) }),
    )
}
