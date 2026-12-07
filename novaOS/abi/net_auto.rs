//! NAUT v1, une interface authentifiée par canal. Les résultats utilisent les codes NovaOS.
use core::net::IpAddr;
pub const MAGIC: &[u8; 4] = b"NAUT";
pub const RESOLVE_RIGHT: u16 = 16;
pub const LEASE: u8 = 1;
pub const RENEW: u8 = 2;
pub const RELEASE: u8 = 3;
pub const SERVERS: u8 = 4;
pub const SET: u8 = 5;
pub const LOOKUP: u8 = 6;
pub const NAME_START: u8 = 7;
pub const NAME_MORE: u8 = 8;
pub const NAME_END: u8 = 9;
pub const PREFIX: u8 = 10;
pub const NO_DATA: u8 = 41;
pub const DNS_SERVER_ERROR: u8 = 42;
pub const DNS_TRUNCATED: u8 = 43;
pub const NO_SERVER: u8 = 44;
pub const SIZE: usize = 128;
pub const BODY: usize = 8;
pub fn request(op: u8, arg: u8, data: &[u8], out: &mut [u8; SIZE]) -> Option<usize> {
    let n = BODY.checked_add(data.len())?;
    out.get_mut(..n)?.fill(0);
    out[..4].copy_from_slice(MAGIC);
    out[4] = 1;
    out[5] = op;
    out[6] = arg;
    out[BODY..n].copy_from_slice(data);
    Some(n)
}
pub fn parse(b: &[u8]) -> Option<(u8, u8, &[u8])> {
    if b.len() > SIZE || b.get(..4)? != MAGIC || b.get(4) != Some(&1) || b.get(7) != Some(&0) {
        return None;
    }
    let body = &b[BODY..];
    match (b[5], b[6]) {
        (PREFIX, 6) if body.is_empty() => {}
        (LEASE | RENEW | RELEASE, 4 | 6) if body.is_empty() => {}
        (SERVERS, 0..=3) if body.is_empty() => {}
        (SET, 0) if body.len() <= 68 && body.len() % 17 == 0 => {}
        (LOOKUP | NAME_START | NAME_MORE | NAME_END, 1 | 28) if !body.is_empty() => {}
        _ => return None,
    }
    Some((b[5], b[6], body))
}
pub fn pack(ip: IpAddr) -> [u8; 17] {
    let mut b = [0; 17];
    match ip {
        IpAddr::V4(a) => {
            b[0] = 4;
            b[1..5].copy_from_slice(&a.octets());
        }
        IpAddr::V6(a) => {
            b[0] = 6;
            b[1..].copy_from_slice(&a.octets());
        }
    }
    b
}
pub fn unpack(b: &[u8]) -> Option<IpAddr> {
    if b.len() != 17 {
        return None;
    }
    match b[0] {
        4 if b[5..].iter().all(|v| *v == 0) => Some(<[u8; 4]>::try_from(&b[1..5]).ok()?.into()),
        6 => Some(<[u8; 16]>::try_from(&b[1..]).ok()?.into()),
        _ => None,
    }
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ResultRow {
    pub state: u8,
    pub value: u32,
    pub address: Option<IpAddr>,
    pub renew_in: u32,
    pub rebind_in: u32,
    pub generation: u64,
}
impl ResultRow {
    pub const EMPTY: Self = Self {
        state: 0,
        value: 0,
        address: None,
        renew_in: 0,
        rebind_in: 0,
        generation: 0,
    };
    pub fn encode(self, op: u8, status: u8) -> [u8; 45] {
        let mut b = [0; 45];
        b[..4].copy_from_slice(MAGIC);
        b[4] = 1;
        b[5] = op;
        b[6] = status;
        b[7] = self.state;
        b[8..12].copy_from_slice(&self.value.to_le_bytes());
        if let Some(ip) = self.address {
            b[12..29].copy_from_slice(&pack(ip));
        }
        b[29..33].copy_from_slice(&self.renew_in.to_le_bytes());
        b[33..37].copy_from_slice(&self.rebind_in.to_le_bytes());
        b[37..45].copy_from_slice(&self.generation.to_le_bytes());
        b
    }
    pub fn decode(b: &[u8], op: u8) -> Option<(u8, Self)> {
        if b.len() != 45 || b[..4] != *MAGIC || b[4] != 1 || b[5] != op {
            return None;
        }
        let address = if b[12..29] == [0; 17] {
            None
        } else {
            Some(unpack(&b[12..29])?)
        };
        Some((
            b[6],
            Self {
                state: b[7],
                value: u32::from_le_bytes(b[8..12].try_into().ok()?),
                address,
                renew_in: u32::from_le_bytes(b[29..33].try_into().ok()?),
                rebind_in: u32::from_le_bytes(b[33..37].try_into().ok()?),
                generation: u64::from_le_bytes(b[37..45].try_into().ok()?),
            },
        ))
    }
}
