// SPDX-License-Identifier: MIT
//! Test client on the ordinary supervised file-v2 lane. Its saved reply is untrusted input.
use nova_cli::{fileapi::{transactions::{Channel, wire as w}, Client}, protocol, runtime as rt};

fn require(ok: bool) -> rt::Result<()> {
    if ok { Ok(()) } else { Err(rt::REFUSED) }
}
fn mark(msg: &[u8]) {
    rt::call(rt::DEBUG_WRITE, msg.as_ptr() as u64, msg.len() as u64, 0);
}

pub fn run(c: &mut Client) -> rt::Result<()> {
    let ch = Channel::negotiate(c)?;
    let ticket = ch.id_new(c)?;
    let data = c.open(b"/peerpub", protocol::READABLE | protocol::WRITABLE)?;
    match c.open(b"/saved-reply", protocol::READABLE) {
        Err(protocol::NOT_FOUND) => {
            ch.call(c, ticket.id, w::BEGIN, 0, 0, &[])?;
            ch.call(c, ticket.id, w::DECLARE, data, u64::from(w::EXCLUSIVE), &[])?;
            ch.call(c, ticket.id, w::RESERVE, 0, 0, &[])?;
            let mut body = [0;15];
            body[8..].copy_from_slice(b"afterF1");
            ch.call(c, ticket.id, w::WRITE, 1, data, &body)?;
            ch.call(c, ticket.id, w::PREPARE, 0, 0, &[])?;
            let reply = ch.call(c, ticket.id, w::COMMIT, 0, 0, &[])?;
            require(w::word(&reply,24)==u64::from(w::COMMITTED) && w::body(&reply).is_some_and(|r|r.len()==48))?;
            // Carry the actual reply across boots as ordinary application data.
            // This file has no role in the service's decision or its recovery.
            let saved=c.open(b"/saved-reply",protocol::WRITABLE | protocol::CREATE)?;
            c.write(saved,0,&reply)?;
            c.sync(saved)?;
            c.close(saved)?;
            mark(b"T4 application saved exact confirmed reply");
        }
        Ok(saved) => {
            let mut reply=[0;128];
            require(c.read(saved,0,&mut reply)?==128 && c.read(saved,128,&mut [0])?==0)?;
            c.close(saved)?;
            let id=w::word(&reply,16);
            let proof=w::body(&reply).ok_or(rt::BAD_ARGUMENT)?;
            require(proof.len()==48 && w::word(&reply,24)==u64::from(w::COMMITTED))?;
            let issued=ch.query(c,&ticket)?;
            require(id==ticket.id && w::word(&issued,8)==w::word(&reply,8) && reply[40..72]!=ch.epoch)?;
            // Channel::call transmits this epoch in a real request. The ordinary
            // higher-level ticket API would reject the mismatch in the client.
            let mut stale=ch;
            stale.epoch.copy_from_slice(&reply[40..72]);
            for op in [w::QUERY,w::COMMIT,w::ABORT,w::ACK] {
                let body=if op==w::ACK { proof } else { &[] };
                require(stale.call(c,id,op,0,0,body)==Err(u64::from(w::HISTORY)))?;
            }
            require(w::word(&ch.query(c,&ticket)?,24)==u64::from(w::ISSUED))?;
            ch.call(c,id,w::ABORT,0,0,&[])?;
            ch.call(c,id,w::ACK,0,0,&[])?;
            mark(b"T4 stale QUERY COMMIT ABORT ACK history=33 current colliding ticket intact");
        }
        Err(e) => return Err(e),
    }
    c.close(data)
}
