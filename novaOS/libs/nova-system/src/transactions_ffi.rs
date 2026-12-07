// SPDX-License-Identifier: MIT
//! Experimental C11 ABI. Every entry uses the same file-v2 client as the Rust SDK.
//! Callers supply live, naturally aligned, disjoint buffers. One thread exclusively
//! owns the cursor and the endpoint pair from mount through close. No pointer is retained.
use crate::{
    abi,
    file_client::{
        Client,
        transactions::{Channel, Ticket, wire as w},
    },
};

#[repr(C)]
pub struct Session {
    requests: u64,
    replies: u64,
    session: u64,
    tag: u64,
    epoch: [u8; 32],
}
#[repr(C)]
pub struct Id {
    epoch: [u8; 32],
    id: u64,
}
impl Session {
    fn invoke<T>(
        &mut self,
        f: impl FnOnce(&mut Client, Channel) -> Result<T, u64>,
    ) -> Result<T, u64> {
        if self.session == 0 {
            return Err(abi::CLOSED);
        }
        let mut c = Client::resume_cursor((self.requests, self.replies), self.session, self.tag);
        let result = f(&mut c, Channel::resume(self.session, self.epoch));
        self.tag = c.cursor();
        result
    }
}
fn code<T>(r: Result<T, u64>, success: impl FnOnce(T)) -> u64 {
    match r {
        Ok(v) => {
            success(v);
            0
        }
        Err(e) => e,
    }
}
/// Initialise fresh caller-owned storage. A successful mount borrows the two endpoints.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_mount(out: *mut Session, tx: u64, rx: u64) -> u64 {
    if out.is_null() || tx == 0 || rx == 0 || tx == rx {
        return abi::BAD_ARGUMENT;
    }
    let mut c = Client::scoped_ports((tx, rx));
    if let Err(e) = c.mount() {
        return e;
    }
    let channel = match Channel::negotiate(&mut c) {
        Ok(ch) => ch,
        Err(e) => {
            let _ = c.close(0);
            return e;
        }
    };
    unsafe {
        out.write(Session {
            requests: tx,
            replies: rx,
            session: c.session,
            tag: c.cursor(),
            epoch: channel.epoch,
        })
    };
    0
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_open(
    s: *mut Session,
    base: u64,
    path: *const u8,
    n: usize,
    rights: u8,
    directory: u8,
    out: *mut u64,
) -> u64 {
    if s.is_null()
        || out.is_null()
        || path.is_null()
        || n == 0
        || n > crate::protocol::FRAGMENT
        || directory > 1
    {
        return abi::BAD_ARGUMENT;
    }
    let (s, path) = unsafe { (&mut *s, core::slice::from_raw_parts(path, n)) };
    code(
        s.invoke(|c, _| {
            if directory == 1 {
                c.directory(base, path, rights)
            } else if base == 0 {
                c.open(path, rights)
            } else {
                c.open_at(base, path, rights)
            }
        }),
        |key| unsafe { out.write(key) },
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_id_new(s: *mut Session, out: *mut Id) -> u64 {
    if s.is_null() || out.is_null() {
        return abi::BAD_ARGUMENT;
    }
    code(
        unsafe { &mut *s }.invoke(|c, ch| ch.id_new(c)),
        |t| unsafe {
            out.write(Id {
                epoch: t.epoch,
                id: t.id,
            })
        },
    )
}
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_call(
    s: *mut Session,
    id: *const Id,
    op: u8,
    a: u64,
    b: u64,
    body: *const u8,
    n: usize,
    out: *mut w::Frame,
) -> u64 {
    if s.is_null()
        || id.is_null()
        || out.is_null()
        || n > w::CAPACITY
        || (n != 0 && body.is_null())
        || matches!(op, w::HELLO | w::ID_NEW)
    {
        return abi::BAD_ARGUMENT;
    }
    let (s, id) = unsafe { (&mut *s, &*id) };
    if id.epoch != s.epoch || id.id == 0 {
        return u64::from(w::HISTORY);
    }
    let bytes = if n == 0 {
        &[][..]
    } else {
        unsafe { core::slice::from_raw_parts(body, n) }
    };
    let t = Ticket {
        epoch: id.epoch,
        id: id.id,
    };
    code(
        s.invoke(|c, ch| {
            if op == w::QUERY && (a, b) == (0, 0) && bytes.is_empty() {
                ch.reconcile(c, &t).map(|(_, r)| r)
            } else {
                ch.call(c, t.id, op, a, b, bytes)
            }
        }),
        |r| unsafe { out.write(r) },
    )
}
/// Enqueue COMMIT. Reconcile using the same ticket regardless of send outcome.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_submit_commit(s: *mut Session, id: *const Id) -> u64 {
    unsafe { submit_phase(s, id, w::COMMIT) }
}
/// Enqueue preparation; the caller can observe READY by reconciling the same ticket.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_submit_prepare(s: *mut Session, id: *const Id) -> u64 {
    unsafe { submit_phase(s, id, w::PREPARE) }
}
unsafe fn submit_phase(s: *mut Session, id: *const Id, phase: u8) -> u64 {
    if s.is_null() || id.is_null() {
        return abi::BAD_ARGUMENT;
    }
    let (s, id) = unsafe { (&mut *s, &*id) };
    if id.id == 0 || id.epoch != s.epoch {
        return u64::from(w::HISTORY);
    }
    code(
        s.invoke(|c, ch| {
            ch.submit_phase(
                c,
                &Ticket {
                    epoch: id.epoch,
                    id: id.id,
                },
                phase,
            )
        }),
        |()| (),
    )
}
/// With key 0, finish the file-v2 session. Underlying endpoint ownership stays with the caller.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn nf_t3_close(s: *mut Session, key: u64, directory: u8) -> u64 {
    if s.is_null() || directory > 1 || (key == 0 && directory != 0) {
        return abi::BAD_ARGUMENT;
    }
    let s = unsafe { &mut *s };
    let r = s.invoke(|c, _| {
        if directory == 1 {
            c.simple(crate::protocol::DIR_CLOSE, key).map(|_| ())
        } else {
            c.close(key)
        }
    });
    code(r, |()| {
        if key == 0 {
            s.session = 0
        }
    })
}
