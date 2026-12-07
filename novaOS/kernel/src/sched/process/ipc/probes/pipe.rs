//! Les acteurs utilisent leurs vrais appels IPC. Le contrôleur observe leur
//! endormissement avant de libérer le pair, sans temporisation heuristique.
use super::*;

pub(super) fn lifecycle() {
    let baseline = heap::audit(false);
    let (children, [owner, writer, reader]) = group([ALL, SEND, RECEIVE]);
    for action in ["donnees", "eof", "retrait", "fermeture", "annulation", "delai"] {
        let (control, tx, rx) = with(|s| {
            let d = &mut s.ipc;
            let control = d.pipe_open(owner.0, false).unwrap();
            let root = d.pipe_check(owner.0, control, None).unwrap();
            let tx = d.pipe_attach(root, writer.0, super::super::pipe::Role::Cat).unwrap();
            assert!(matches!(d.pipe_check(reader.0, control, Some(writer.0)), Err(DENIED)));
            let root = d.pipe_check(owner.0, control, Some(writer.0)).unwrap();
            let rx = d.pipe_attach(root, reader.0, super::super::pipe::Role::Head).unwrap();
            (control, tx, rx)
        });
        assert_eq!(reader.call(IPC_DUP, rx, RECEIVE.into(), 0), Err(DENIED));
        assert_eq!(reader.call(IPC_SEND, rx, DESC, 160), Err(DENIED));
        assert_eq!(writer.call(IPC_RECEIVE, tx, OUTPUT, 184), Err(DENIED));
        reader.give(rx, rx, RECEIVE, 1);
        assert_eq!(reader.result(), Err(DENIED));
        if action == "fermeture" {
            reader.call(IPC_CLOSE, rx, 0, 0).unwrap();
            writer.send(tx, 0, 128, 0);
            assert_eq!(writer.result(), Err(CLOSED));
        } else {
            reader.recv(rx, if action == "delai" { 1 } else { 15000 }, false);
            if action != "delai" { reader.blocked(); }
            match action {
                "donnees" => {
                    writer.send(tx, 0, 128, 0);
                    assert_eq!(writer.result(), Ok(128));
                    assert_eq!(reader.result(), Ok(1));
                    assert_eq!(&reader.bytes::<184>(OUTPUT)[56..], &send_wire(0, 128, 0)[32..]);
                }
                "eof" => {
                    writer.call(IPC_CLOSE, tx, 0, 0).unwrap();
                    assert_eq!(reader.result(), Ok(2));
                    assert_eq!(u64_at(&reader.bytes::<184>(OUTPUT), 48), 1);
                }
                "retrait" => {
                    assert_eq!(owner.call(IPC_REVOKE, control, 0, 0), Ok(2));
                    assert_eq!(reader.result(), Err(REVOKED));
                    reader.recv(rx, 0, false);
                    assert_eq!(reader.result(), Err(DENIED));
                }
                "annulation" => {
                    assert_eq!(owner.call(IPC_CANCEL, control, 0, 0), Ok(1));
                    assert_eq!(reader.result(), Err(CANCELLED));
                }
                "delai" => assert_eq!(reader.result(), Err(TIMED_OUT)),
                _ => unreachable!(),
            }
        }
        owner.call(IPC_CLOSE, control, 0, 0).unwrap();
        hal::log(format_args!("IPC flux {action} OK"));
    }
    partial(owner, writer, reader);
    let mut controls = [0; 3]; // Le quatrième endpoint du propriétaire sert au bootstrap.
    for control in &mut controls {
        *control = with(|s| s.ipc.pipe_open(owner.0, false)).unwrap();
    }
    assert_eq!(with(|s| s.ipc.pipe_open(owner.0, false)), Err(LIMIT));
    for control in controls {
        owner.call(IPC_CLOSE, control, 0, 0).unwrap();
    }
    stop(children, [owner, writer, reader]);
    assert_eq!(heap::audit(false), baseline);
    hal::log(format_args!("IPC flux quota restitution OK"));
}

fn dword(buf: &[u8], offset: usize) -> u32 {
    u32::from_le_bytes(buf[offset..offset + 4].try_into().unwrap())
}
fn partial_wire(capacity: u32, timeout: u64) -> [u8; 184] {
    let mut wire = receive_wire(timeout, false);
    wire[16..20].copy_from_slice(&capacity.to_le_bytes());
    wire
}
fn read_prefix(reader: Actor, rx: u64, capacity: u32, expected: &[u8]) {
    reader.put(OUTPUT, &partial_wire(capacity, 0));
    assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 184), Ok(1));
    let out = reader.bytes::<184>(OUTPUT);
    assert_eq!(dword(&out, 16), capacity);
    assert_eq!(dword(&out, 28) as usize, expected.len());
    assert_eq!(&out[56..56 + expected.len()], expected);
    assert!(out[56 + expected.len()..].iter().all(|b| *b == 0));
    assert_eq!(u64_at(&out, 32), 0);
    assert_eq!(u64_at(&out, 40), 0);
    assert_eq!(u64_at(&out, 48), 0);
}
fn partial(owner: Actor, writer: Actor, reader: Actor) {
    for offered in [false, true] {
        let (control, tx, rx) = with(|s| {
            let d = &mut s.ipc;
            let control = d.pipe_open(owner.0, false).unwrap();
            let root = d.pipe_check(owner.0, control, None).unwrap();
            let tx = d.attach_stream(root, writer.0, false, "sonde").unwrap();
            let root = d.pipe_check(owner.0, control, Some(writer.0)).unwrap();
            let rx = d.attach_stream(root, reader.0, true, "sonde").unwrap();
            (control, tx, rx)
        });
        let bytes = send_wire(0, 128, 0);
        writer.send(tx, 0, 128, if offered { 15000 } else { 0 });
        if offered { writer.blocked(); } else { assert_eq!(writer.result(), Ok(128)); }
        // Aucun descripteur invalide ne doit consommer le premier octet.
        for capacity in [0, 129, 65537, u32::MAX] {
            reader.put(OUTPUT, &partial_wire(capacity, 0));
            assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 184), Err(BAD_ARGUMENT));
        }
        reader.put(OUTPUT, &partial_wire(1, 15001));
        assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 184), Err(BAD_ARGUMENT));
        reader.put(OUTPUT, &partial_wire(1, 0));
        assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 183), Err(BAD_ARGUMENT));
        assert_eq!(reader.call(IPC_PIPE_READ, rx, user::TOP, 184), Err(BAD_ADDRESS));
        // IPC_RECEIVE garde ses options v1 : la nouvelle capacité n'y est pas admise.
        reader.put(OUTPUT, &partial_wire(2, 0));
        assert_eq!(reader.call(IPC_RECEIVE, rx, OUTPUT, 184), Err(BAD_ARGUMENT));
        read_prefix(reader, rx, 1, &bytes[32..33]);
        if offered { assert_eq!(writer.result(), Ok(128)); }
        // Une annulation après admission ne retire pas le suffixe déjà détenu.
        assert_eq!(owner.call(IPC_CANCEL, control, 0, 0), Ok(0));
        writer.send(tx, 0, 7, 0);
        assert_eq!(writer.result(), Ok(7));
        read_prefix(reader, rx, 3, &bytes[33..36]);
        // Client historique : la lecture intégrale voit le suffixe avant le dépôt suivant.
        reader.recv(rx, 0, false);
        assert_eq!(reader.result(), Ok(1));
        let out = reader.bytes::<184>(OUTPUT);
        assert_eq!(dword(&out, 28), 124);
        assert_eq!(&out[56..180], &bytes[36..160]);
        assert_eq!(&out[180..], &[0; 4]);
        writer.call(IPC_CLOSE, tx, 0, 0).unwrap();
        read_prefix(reader, rx, 128, &bytes[32..39]);
        reader.put(OUTPUT, &partial_wire(128, 0));
        assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 184), Ok(2));
        let eof = reader.bytes::<184>(OUTPUT);
        assert_eq!(dword(&eof, 28), 0);
        assert_eq!(u64_at(&eof, 48), 1);
        assert!(eof[56..].iter().all(|b| *b == 0));
        owner.call(IPC_CLOSE, control, 0, 0).unwrap();
        hal::log(format_args!("IPC flux partiel offre={} ordre=1 ancien=1 erreurs=1 eof=1 OK", u8::from(offered)));
    }
    // Une réception bloquée revalide aussi la page de sortie avant admission.
    let (control, tx, rx) = with(|s| {
        let d = &mut s.ipc;
        let c = d.pipe_open(owner.0, false).unwrap();
        let root = d.pipe_check(owner.0, c, None).unwrap();
        let tx = d.attach_stream(root, writer.0, false, "sonde").unwrap();
        let root = d.pipe_check(owner.0, c, Some(writer.0)).unwrap();
        let rx = d.attach_stream(root, reader.0, true, "sonde").unwrap();
        (c, tx, rx)
    });
    let addr = user::DATA + crate::memory::PAGE - 96;
    reader.memory(|s, m| s.add_second_data(m).unwrap());
    let sentinel = partial_wire(3, 15000);
    reader.put(addr, &sentinel);
    reader.start(IPC_PIPE_READ, rx, addr, 184);
    reader.blocked();
    reader.memory(|s, m| s.remove_second_data(m));
    writer.send(tx, 0, 128, 0);
    assert_eq!(writer.result(), Ok(128));
    assert_eq!(reader.result(), Err(BAD_ADDRESS));
    assert_eq!(reader.bytes::<96>(addr), sentinel[..96]);
    read_prefix(reader, rx, 3, &send_wire(0, 128, 0)[32..35]);
    assert_eq!(owner.call(IPC_REVOKE, control, 0, 0), Ok(2));
    reader.put(OUTPUT, &partial_wire(128, 0));
    assert_eq!(reader.call(IPC_PIPE_READ, rx, OUTPUT, 184), Err(DENIED));
    owner.call(IPC_CLOSE, control, 0, 0).unwrap();
    let ordinary = reader.boot();
    assert_eq!(reader.call(IPC_PIPE_READ, ordinary, OUTPUT, 184), Err(DENIED));
    hal::log(format_args!("IPC flux partiel atomicite=1 retrait=1 canal=1 OK"));
}
