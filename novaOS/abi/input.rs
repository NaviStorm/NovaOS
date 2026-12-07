//! Experimental focused-input wire contract, carried by ordinary IPC DATA.
pub const EVENT: u64 = 1;
pub const END: u64 = 2;
pub const DETACHED: u64 = 3;
pub const VERSION: u8 = 1;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Edge {
    Up = 0,
    Down = 1,
    Repeat = 2,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Event {
    pub usage: u8,
    pub edge: Edge,
    pub modifiers: u8,
}

impl Event {
    pub fn encode(self, generation: u32) -> [u8; 8] {
        let mut data = [
            VERSION,
            self.edge as u8,
            self.usage,
            self.modifiers,
            0,
            0,
            0,
            0,
        ];
        data[4..].copy_from_slice(&generation.to_le_bytes());
        data
    }

    pub fn decode(bytes: &[u8]) -> Option<(u32, Self)> {
        let &[VERSION, edge, usage, modifiers, a, b, c, d] = bytes else {
            return None;
        };
        let generation = u32::from_le_bytes([a, b, c, d]);
        if generation == 0 || usage < 4 {
            return None;
        }
        let edge = match edge {
            0 => Edge::Up,
            1 => Edge::Down,
            2 => Edge::Repeat,
            _ => return None,
        };
        Some((
            generation,
            Self {
                usage,
                modifiers,
                edge,
            },
        ))
    }
}

/// Per-capability ordering. Two endpoints can independently use the same generation.
#[derive(Default)]
pub struct Route {
    active: Option<u32>,
    retired: u32,
}
impl Route {
    pub fn accept(&mut self, generation: u32) -> bool {
        if generation <= self.retired || self.active.is_some_and(|v| v != generation) {
            return false;
        }
        self.active = Some(generation);
        true
    }
    pub fn detach(&mut self, generation: u32) -> bool {
        if !self.accept(generation) {
            return false;
        }
        self.active = None;
        self.retired = generation;
        true
    }
}
