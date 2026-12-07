use crate::abi::{BAD_ARGUMENT, OK};
use crate::udp::{Endpoint, Ip};
#[repr(C)]
#[derive(Clone, Copy)]
pub struct Address {
    family: u8,
    reserved: u8,
    port: u16,
    address: [u8; 16],
}
impl Address {
    pub(crate) fn endpoint(self) -> Result<Endpoint, u64> {
        if self.reserved != 0 {
            return Err(BAD_ARGUMENT);
        }
        let ip = match self.family {
            4 if self.address[4..] == [0; 12] => Ip::V4(self.address[..4].try_into().unwrap()),
            6 => Ip::V6(self.address),
            _ => return Err(BAD_ARGUMENT),
        };
        Ok(Endpoint {
            ip,
            port: self.port,
        })
    }
    pub(crate) fn from_endpoint(e: Endpoint) -> Self {
        let mut a = Self {
            family: 4,
            reserved: 0,
            port: e.port,
            address: [0; 16],
        };
        match e.ip {
            Ip::V4(v) => a.address[..4].copy_from_slice(&v),
            Ip::V6(v) => {
                a.family = 6;
                a.address = v;
            }
        }
        a
    }
}
pub(crate) fn valid<T>(p: *const T) -> bool {
    !p.is_null() && p.is_aligned()
}
pub(crate) fn status(r: Result<(), u64>) -> u64 {
    r.err().unwrap_or(OK)
}
