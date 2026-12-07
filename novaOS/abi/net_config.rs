//! Configuration réseau native v1. Encodage commun aux SDK et au service utilisateur.
use core::net::{IpAddr, Ipv4Addr, Ipv6Addr};
pub const MAGIC: &[u8; 4] = b"NCFG";
pub const SIZE: usize = 64;
pub const OBSERVE: u16 = 1;
pub const CONFIGURE: u16 = 2;
pub const LISTEN: u16 = 4;
pub const TRANSMIT: u16 = 8;

pub const DISCOVER: u8 = 1;
pub const INTERFACE4: u8 = 2;
pub const INTERFACE6: u8 = 3;
pub const ROUTE: u8 = 4;
pub const BEGIN: u8 = 5;
pub const ADDRESS: u8 = 6;
pub const INSTALL: u8 = 7;
pub const REMOVE: u8 = 8;
pub const COMMIT: u8 = 9;
pub const ABORT: u8 = 10;
pub const BOUND_PORT: u8 = 11;
pub const CLOSE: u8 = 12;
pub const PORT_STATUS: u8 = 13;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct PortStatus {
    pub mbps:u16,
    pub full_duplex:bool,
    pub received:u64,
    pub completed_tx:u64,
}
impl PortStatus {
    pub const SIZE:usize=24;
    pub fn encode(self)->[u8;Self::SIZE] {
        let mut b=[0;Self::SIZE];
        b[..2].copy_from_slice(&self.mbps.to_le_bytes());
        b[2]=u8::from(self.full_duplex);
        b[8..16].copy_from_slice(&self.received.to_le_bytes());
        b[16..24].copy_from_slice(&self.completed_tx.to_le_bytes());
        b
    }
    pub fn decode(b:&[u8])->Option<Self>{
        if b.len()!=Self::SIZE || b[2]>1 || b[3..8]!=[0;5] {return None;}
        let mbps=u16::from_le_bytes(b[..2].try_into().ok()?);
        Some(Self{mbps:core::num::NonZeroU16::new(mbps)?.get(), full_duplex:b[2]!=0,
            received:u64::from_le_bytes(b[8..16].try_into().ok()?),
            completed_tx:u64::from_le_bytes(b[16..24].try_into().ok()?)})
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Op {
    Discover = DISCOVER,
    Interface4 = INTERFACE4,
    Interface6 = INTERFACE6,
    Route = ROUTE,
    Begin = BEGIN,
    Address = ADDRESS,
    Install = INSTALL,
    Remove = REMOVE,
    Commit = COMMIT,
    Abort = ABORT,
    BoundPort = BOUND_PORT,
    Close = CLOSE,
    PortStatus = PORT_STATUS,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Frame {
    pub op: Op,
    pub status: u8,
    pub interface: u16,
    pub value: u16,
    pub generation: u64,
    pub prefix: u8,
    pub address: Option<IpAddr>,
    pub gateway: Option<IpAddr>,
}
impl Frame {
    pub fn new(op: Op) -> Self {
        Self {
            op,
            status: 0,
            interface: 1,
            value: 0,
            generation: 0,
            prefix: 0,
            address: None,
            gateway: None,
        }
    }
    pub fn encode(self) -> [u8; SIZE] {
        fn addr(a: Option<IpAddr>, out: &mut [u8]) {
            match a {
                Some(IpAddr::V4(v)) => {
                    out[0] = 4;
                    out[1..5].copy_from_slice(&v.octets());
                }
                Some(IpAddr::V6(v)) => {
                    out[0] = 6;
                    out[1..17].copy_from_slice(&v.octets());
                }
                None => {}
            }
        }
        let mut out = [0; SIZE];
        out[..4].copy_from_slice(MAGIC);
        out[4] = 1;
        out[5] = self.op as u8;
        out[6] = self.status;
        out[7] = self.prefix;
        out[8..10].copy_from_slice(&self.interface.to_le_bytes());
        out[10..12].copy_from_slice(&self.value.to_le_bytes());
        out[16..24].copy_from_slice(&self.generation.to_le_bytes());
        addr(self.address, &mut out[24..41]);
        addr(self.gateway, &mut out[41..58]);
        out
    }
    pub fn decode(b: &[u8]) -> Option<Self> {
        fn addr(b: &[u8]) -> Option<Option<IpAddr>> {
            Some(match b[0] {
                0 if b[1..].iter().all(|x| *x == 0) => None,
                4 if b[5..].iter().all(|x| *x == 0) => Some(IpAddr::V4(Ipv4Addr::from(
                    <[u8; 4]>::try_from(&b[1..5]).ok()?,
                ))),
                6 => Some(IpAddr::V6(Ipv6Addr::from(
                    <[u8; 16]>::try_from(&b[1..]).ok()?,
                ))),
                _ => return None,
            })
        }
        if b.len() != SIZE
            || &b[..4] != MAGIC
            || b[4] != 1
            || b[12..16] != [0; 4]
            || b[58..] != [0; 6]
        {
            return None;
        }
        let op = match b[5] {
            DISCOVER => Op::Discover,
            INTERFACE4 => Op::Interface4,
            INTERFACE6 => Op::Interface6,
            ROUTE => Op::Route,
            BEGIN => Op::Begin,
            ADDRESS => Op::Address,
            INSTALL => Op::Install,
            REMOVE => Op::Remove,
            COMMIT => Op::Commit,
            ABORT => Op::Abort,
            BOUND_PORT => Op::BoundPort,
            CLOSE => Op::Close,
            PORT_STATUS => Op::PortStatus,
            _ => return None,
        };
        Some(Self {
            op,
            status: b[6],
            prefix: b[7],
            interface: u16::from_le_bytes(b[8..10].try_into().ok()?),
            value: u16::from_le_bytes(b[10..12].try_into().ok()?),
            generation: u64::from_le_bytes(b[16..24].try_into().ok()?),
            address: addr(&b[24..41])?,
            gateway: addr(&b[41..58])?,
        })
    }
    pub fn valid_request(&self) -> bool {
        if self.status != 0
            || self.interface != 1
            || (self.value != 0 && !matches!(self.op, Op::Route | Op::BoundPort))
        {
            return false;
        }
        match self.op {
            Op::PortStatus => self.generation!=0 && self.prefix==0 && self.address.is_none() && self.gateway.is_none(),
            Op::BoundPort => {
                matches!(self.value, 6 | 17)
                    && self.address.is_none()
                    && self.gateway.is_none()
                    && self.prefix == 0
                    && self.generation == 0
            }
            Op::Close
            | Op::Discover
            | Op::Interface4
            | Op::Interface6
            | Op::Route
            | Op::Begin
            | Op::Commit
            | Op::Abort => {
                self.prefix == 0
                    && self.address.is_none()
                    && self.gateway.is_none()
                    && (matches!(self.op, Op::Begin | Op::Commit | Op::Abort | Op::Route)
                        || self.generation == 0)
            }
            Op::Address | Op::Install | Op::Remove => {
                self.generation != 0
                    && self
                        .address
                        .is_some_and(|a| self.prefix <= if a.is_ipv4() { 32 } else { 128 })
                    && if self.op == Op::Install {
                        self.gateway
                            .is_some_and(|g| Some(g.is_ipv4()) == self.address.map(|a| a.is_ipv4()))
                    } else {
                        self.gateway.is_none()
                    }
            }
        }
    }
}
