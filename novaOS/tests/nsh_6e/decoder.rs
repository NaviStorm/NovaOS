//! Host tests exercise the exact pure user-space terminal decoder and the real wire format.
#[allow(dead_code)]
#[path = "../../abi/native.rs"]
mod native;
mod runtime {
    pub use super::native::{BAD_ARGUMENT, CLOSED, REVOKED};
    pub type Result<T> = core::result::Result<T, u64>;
}
#[path = "../../../components/libraries/terminal_decode.rs"]
mod decoder;
#[path = "../../../components/libraries/terminal_key.rs"]
mod terminal_key;
#[allow(dead_code)]
#[path = "../../abi/terminal.rs"]
mod tty;
#[path = "../../abi/input.rs"]
#[allow(dead_code)]
mod wire;
use decoder::{Decoder, Key, Layout};
use wire::{Edge, Event};
fn key(d: &mut Decoder, usage: u8, modifiers: u8, edge: Edge) -> runtime::Result<Key> {
    d.receive(
        1,
        wire::EVENT,
        &Event {
            usage,
            modifiers,
            edge,
        }
        .encode(9),
    )
}
#[test]
fn private_generation_and_end() {
    let mut a = Decoder::new(Layout::Us);
    let mut b = Decoder::new(Layout::Fr);
    assert_eq!(key(&mut a, 4, 0, Edge::Down), Ok(Key::Char('a')));
    assert_eq!(key(&mut b, 4, 0, Edge::Down), Ok(Key::Char('q')));
    assert_eq!(
        a.receive(1, wire::DETACHED, &9u32.to_le_bytes()),
        Err(runtime::CLOSED)
    );
    assert!(a.closed());
    assert_eq!(key(&mut a, 4, 0, Edge::Down), Err(runtime::CLOSED));
    assert_eq!(key(&mut b, 4, 0, Edge::Down), Ok(Key::Char('q')));
    assert_eq!(b.receive(1, wire::END, &[]), Err(runtime::CLOSED));
}
#[test]
fn incorrect_records_close_only_their_endpoint() {
    for (kind, tag, payload) in [
        (0, 1, vec![1; 8]),
        (1, 1, vec![]),
        (1, 1, vec![1; 9]),
        (1, 4, vec![1; 8]),
        (1, 2, vec![1]),
        (1, 3, vec![]),
        (1, 1, vec![1, 9, 4, 0, 1, 0, 0, 0]),
    ] {
        let mut d = Decoder::new(Layout::Fr);
        assert_eq!(d.receive(kind, tag, &payload), Err(runtime::BAD_ARGUMENT));
        assert!(d.closed());
    }
    let mut d = Decoder::new(Layout::Us);
    key(&mut d, 5, 0, Edge::Down).unwrap();
    assert_eq!(
        d.receive(1, 1, &[1, 1, 5, 0, 10, 0, 0, 0]),
        Err(runtime::REVOKED)
    );
    assert_eq!(
        d.receive(1, 1, &[1, 1, 5, 0, 9, 0, 0, 0]),
        Err(runtime::CLOSED)
    );
}
#[test]
fn controls_never_follow_key_release_or_repeat() {
    for (usage, action) in [
        (6, Key::Cancel),
        (7, Key::Eof),
        (15, Key::Clear),
        (18, Key::Private),
        (21, Key::Remember),
    ] {
        let mut d = Decoder::new(Layout::Us);
        for mask in [1, 16] {
            assert_eq!(key(&mut d, usage, mask, Edge::Down), Ok(action));
            for edge in [Edge::Up, Edge::Repeat] {
                assert_eq!(key(&mut d, usage, mask, edge), Ok(Key::Ignore));
            }
        }
        assert_eq!(key(&mut d, usage, 0x41, Edge::Down), Ok(Key::Ignore));
    }
}
#[test]
fn dead_keys_utf8_two_scalars_and_cancel() {
    let mut d = Decoder::new(Layout::Fr);
    key(&mut d, 47, 0, Edge::Down).unwrap();
    assert_eq!(key(&mut d, 8, 0, Edge::Down), Ok(Key::Char('ê')));
    key(&mut d, 47, 0, Edge::Down).unwrap();
    assert_eq!(key(&mut d, 5, 0, Edge::Down), Ok(Key::Char('^')));
    assert_eq!(d.buffered(), Some(Key::Char('b')));
    key(&mut d, 47, 0, Edge::Down).unwrap();
    key(&mut d, 6, 1, Edge::Down).unwrap();
    assert_eq!(key(&mut d, 8, 0, Edge::Down), Ok(Key::Char('e')));
}
#[test]
fn editing_keys_and_repetition() {
    let mut d = Decoder::new(Layout::Fr);
    for (code, action) in [
        (74, Key::Home),
        (77, Key::End),
        (76, Key::Delete),
        (79, Key::Right),
        (80, Key::Left),
        (81, Key::Down),
        (82, Key::Up),
        (40, Key::Enter),
        (43, Key::Tab),
        (42, Key::Erase),
    ] {
        assert_eq!(key(&mut d, code, 0, Edge::Down), Ok(action));
        assert_eq!(key(&mut d, code, 0, Edge::Up), Ok(Key::Ignore));
    }
    assert_eq!(key(&mut d, 80, 0, Edge::Repeat), Ok(Key::Left));
}
