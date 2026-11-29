//! Pure state machine for the input.events wire contract.
use crate::runtime as rt;
#[path = "../../novaOS/abi/input.rs"]
mod hid;
#[path = "../../novaOS/user/input/layout.rs"]
mod layout;
pub use layout::Layout;

pub use crate::terminal_key::Key;
pub struct Decoder {
    route: hid::Route,
    composer: layout::Composer,
    layout: Layout,
    extra: Option<Key>,
    closed: bool,
}
impl Decoder {
    pub fn new(layout: Layout) -> Self {
        Self {
            route: Default::default(),
            composer: Default::default(),
            layout,
            extra: None,
            closed: false,
        }
    }
    pub fn closed(&self) -> bool {
        self.closed
    }
    pub(crate) fn retire(&mut self) {
        self.extra = None;
        self.closed = true;
    }
    pub fn buffered(&mut self) -> Option<Key> {
        self.extra.take()
    }

    /// A terminal cannot inherit focus across generations or a close. Malformed frames poison it.
    pub fn receive(&mut self, kind: u32, tag: u64, frame: &[u8]) -> rt::Result<Key> {
        if self.closed {
            return Err(rt::CLOSED);
        }
        let result = self.decode(kind, tag, frame);
        if result.is_err() {
            self.retire();
        }
        result
    }
    fn decode(&mut self, kind: u32, tag: u64, frame: &[u8]) -> rt::Result<Key> {
        if kind != 1 || self.extra.is_some() {
            return Err(rt::BAD_ARGUMENT);
        }
        if tag == hid::END && frame.is_empty() {
            return Err(rt::CLOSED);
        }
        if tag == hid::DETACHED {
            let generation = u32::from_le_bytes(frame.try_into().map_err(|_| rt::BAD_ARGUMENT)?);
            return Err(if generation != 0 && self.route.detach(generation) {
                rt::CLOSED
            } else {
                rt::REVOKED
            });
        }
        if tag != hid::EVENT {
            return Err(rt::BAD_ARGUMENT);
        }
        let (generation, event) = hid::Event::decode(frame).ok_or(rt::BAD_ARGUMENT)?;
        if !self.route.accept(generation) {
            return Err(rt::REVOKED);
        }
        if event.edge == hid::Edge::Up {
            return Ok(Key::Ignore);
        }
        if event.modifiers & 0x11 != 0 {
            if event.edge != hid::Edge::Down || event.modifiers & !0x11 != 0 {
                return Ok(Key::Ignore);
            }
            let key = match event.usage {
                6 => Key::Cancel,
                7 => Key::Eof,
                15 => Key::Clear,
                18 => Key::Private,
                21 => Key::Remember,
                _ => Key::Ignore,
            };
            if matches!(key, Key::Cancel | Key::Eof | Key::Private) {
                self.composer.cancel_pending();
            }
            return Ok(key);
        }
        match event.usage {
            74 => return Ok(Key::Home),
            77 => return Ok(Key::End),
            76 => return Ok(Key::Delete),
            79 => return Ok(Key::Right),
            80 => return Ok(Key::Left),
            81 => return Ok(Key::Down),
            82 => return Ok(Key::Up),
            _ => (),
        }
        let mut key = None;
        self.composer.text(self.layout, event, |c| {
            let next = match c {
                '\n' => Key::Enter,
                '\t' => Key::Tab,
                '\u{8}' => Key::Erase,
                c if crate::tty::printable(c) => Key::Char(c),
                _ => Key::Invalid,
            };
            if key.is_some() {
                self.extra = Some(next);
            } else {
                key = Some(next);
            }
        });
        Ok(key.unwrap_or(Key::Ignore))
    }
}
