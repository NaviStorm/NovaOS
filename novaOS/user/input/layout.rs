//! Text composition is owned by a focused session, never by the physical device.
use super::hid::{Edge, Event};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Layout {
    Fr,
    Us,
}
#[derive(Default)]
pub struct Composer {
    caps: bool,
    accent: Option<char>,
}
impl Composer {
    #[allow(dead_code)]
    pub fn cancel_pending(&mut self) { self.accent = None; }
    /// At most two scalars: a pending dead key followed by a non-composable key.
    pub fn text(&mut self, layout: Layout, event: Event, mut emit: impl FnMut(char)) {
        if event.edge == Edge::Up {
            return;
        }
        if event.usage == 57 {
            if event.edge == Edge::Down {
                self.caps = !self.caps
            }
            return;
        }
        let m = event.modifiers;
        if m & 0x9d != 0 {
            return;
        } // Ctrl, GUI and Left Alt are not printable text.
        let shift = m & 0x22 != 0;
        let altgr = m & 0x40 != 0;
        let k = event.usage;
        if k == 42 && self.accent.take().is_some() {
            return;
        }
        let val = if altgr {
            if layout == Layout::Us {
                return;
            }
            match k {
                8 => '€',
                31 => '~',
                32 => '#',
                33 => '{',
                34 => '[',
                35 => '|',
                36 => '\x60',
                37 => '\\',
                38 => '^',
                39 => '@',
                45 => ']',
                46 => '}',
                _ => return,
            }
        } else if layout == Layout::Fr && k == 47 {
            let accent = if shift { '¨' } else { '^' };
            if let Some(old) = self.accent.replace(accent) {
                emit(old)
            }
            return;
        } else {
            let pair = match (layout, k) {
                (_, 40) => ('\n', '\n'),
                (_, 42) => ('\u{8}', '\u{8}'),
                (_, 43) => ('\t', '\t'),
                (_, 44) => (' ', ' '),
                (Layout::Us, 4..=29) => (char::from(b'a' + k - 4), char::from(b'A' + k - 4)),
                (Layout::Fr, 4..=29) => {
                    let c = "qbcdefghijkl,noparstuvzxyw".as_bytes()[usize::from(k - 4)] as char;
                    (
                        c,
                        if c == ',' {
                            '?'
                        } else {
                            c.to_ascii_uppercase()
                        },
                    )
                }
                (Layout::Us, 30..=39) => pair("1234567890", "!@#$%^&*()", k - 30),
                (Layout::Fr, 30..=39) => pair("&é\"'(-è_çà", "1234567890", k - 30),
                (Layout::Us, 53) => ('\x60', '~'),
                (Layout::Us, 45..=56) => pair("-=[]\\\\;'§,./", "_+{}||:\"±<>?", k - 45),
                (Layout::Fr, 45..=56) => pair(")=^$*\\mù²;:!", "°+¨£µ|M%²./§", k - 45),
                (Layout::Fr, 100) => ('<', '>'),
                (Layout::Us, 100) => ('\\', '|'),
                _ => return,
            };
            if shift ^ (self.caps && pair.0.is_ascii_alphabetic()) {
                pair.1
            } else {
                pair.0
            }
        };
        if let Some(accent) = self.accent.take() {
            if val == ' ' {
                emit(accent);
                return;
            }
            let candidates = if accent == '^' {
                "âêîôûÂÊÎÔÛ"
            } else {
                "äëïöüÄËÏÖÜÿŸ"
            };
            if let Some((_, c)) = "aeiouAEIOUyY"
                .chars()
                .zip(candidates.chars())
                .find(|&(v, _)| v == val)
            {
                emit(c);
                return;
            }
            emit(accent);
        }
        emit(val);
    }
}
fn pair(normal: &str, shift: &str, index: u8) -> (char, char) {
    (
        normal.chars().nth(index.into()).unwrap(),
        shift.chars().nth(index.into()).unwrap(),
    )
}
