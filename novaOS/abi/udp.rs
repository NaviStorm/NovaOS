//! Format IPC datagramme v1. Entiers little-endian, adresses dans l'ordre réseau.
pub const VERSION: u8 = 1;
pub const CREATE: u8 = 1;
pub const BIND: u8 = 2;
pub const START_TX: u8 = 3;
pub const APPEND: u8 = 4;
pub const TRANSMIT: u8 = 5;
pub const READ: u8 = 6;
pub const SLICE: u8 = 7;
pub const CONSUME: u8 = 8;
pub const CLOSE: u8 = 9;
pub const REVOKE: u8 = 10;
pub const CAPS: u8 = 11;
pub const DISARM: u8 = 12;
/// Limite courante de l'attente IPC native (ticks à 250 Hz).
pub const MAX_WAIT: u16 = 15_000;
pub const HEADER: usize = 40;
pub const CHUNK: usize = 128 - HEADER;
pub const MAX: usize = 1472;
pub const RX: u16 = 1;
pub const TX: u16 = 2;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Ip {
    V4([u8; 4]),
    V6([u8; 16]),
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Endpoint {
    pub ip: Ip,
    pub port: u16,
}

#[derive(Clone)]
pub struct Message {
    pub op: u8,
    pub status: u8,
    pub handle: u64,
    pub endpoint: Option<Endpoint>,
    pub value: u16,
    pub offset: u16,
    pub len: usize,
    pub data: [u8; CHUNK],
}
impl Message {
    pub fn new(op: u8, handle: u64) -> Self {
        Self {
            op,
            status: 0,
            handle,
            endpoint: None,
            value: 0,
            offset: 0,
            len: 0,
            data: [0; CHUNK],
        }
    }
    pub fn valid_request(&self) -> bool {
        if self.status != 0 {
            return false;
        }
        let plain = self.endpoint.is_none() && self.len == 0 && self.offset == 0;
        match self.op {
            CREATE => plain && self.handle == 0,
            READ => plain && self.value <= MAX_WAIT,
            DISARM | CAPS | TRANSMIT | CLOSE | REVOKE | CONSUME => plain && self.value == 0,
            BIND | START_TX => {
                self.endpoint.is_some()
                    && self.len == 0
                    && self.offset == 0
                    && (self.op == START_TX || self.value == 0)
            }
            APPEND => self.endpoint.is_none() && self.value == 0 && self.len != 0,
            SLICE => self.endpoint.is_none() && self.len == 0 && self.value == 0,
            _ => false,
        }
    }
    pub fn encode(&self, out: &mut [u8; 128]) -> usize {
        self.encode_for(out, b"UD")
    }
    pub fn encode_for(&self, out: &mut [u8; 128], magic: &[u8; 2]) -> usize {
        out.fill(0);
        out[0..2].copy_from_slice(magic);
        out[2] = VERSION;
        out[3] = self.op;
        out[4] = self.status;
        out[8..16].copy_from_slice(&self.handle.to_le_bytes());
        if let Some(s) = self.endpoint {
            match s.ip {
                Ip::V4(a) => {
                    out[5] = 4;
                    out[16..20].copy_from_slice(&a);
                }
                Ip::V6(a) => {
                    out[5] = 6;
                    out[16..32].copy_from_slice(&a);
                }
            }
            out[6..8].copy_from_slice(&s.port.to_le_bytes());
        }
        out[32..34].copy_from_slice(&self.value.to_le_bytes());
        out[34..36].copy_from_slice(&self.offset.to_le_bytes());
        out[HEADER..HEADER + self.len].copy_from_slice(&self.data[..self.len]);
        HEADER + self.len
    }
    pub fn decode(b: &[u8]) -> Option<Self> {
        Self::decode_for(b, b"UD")
    }
    pub fn decode_for(b: &[u8], magic: &[u8; 2]) -> Option<Self> {
        if !(HEADER..=128).contains(&b.len())
            || &b[..2] != magic
            || b[2] != VERSION
            || b[36..40] != [0; 4]
        {
            return None;
        }
        let port = u16::from_le_bytes(b[6..8].try_into().ok()?);
        let endpoint = match b[5] {
            0 if port == 0 && b[16..32] == [0; 16] => None,
            4 if b[20..32] == [0; 12] => Some(Endpoint {
                ip: Ip::V4(b[16..20].try_into().ok()?),
                port,
            }),
            6 => Some(Endpoint {
                ip: Ip::V6(b[16..32].try_into().ok()?),
                port,
            }),
            _ => return None,
        };
        let mut m = Self::new(b[3], u64::from_le_bytes(b[8..16].try_into().ok()?));
        m.status = b[4];
        m.endpoint = endpoint;
        m.value = u16::from_le_bytes(b[32..34].try_into().ok()?);
        m.offset = u16::from_le_bytes(b[34..36].try_into().ok()?);
        m.len = b.len() - HEADER;
        m.data[..m.len].copy_from_slice(&b[HEADER..]);
        Some(m)
    }
}
