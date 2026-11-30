//! Interpréteur de la commande utilisateur netctl. Appelé avec une session IPC déléguée.
use core::fmt::{self, Write};
use core::net::IpAddr;
use nova_system::network::{Frame, Op, Session};
type Result<T> = core::result::Result<T, u64>;
use nova_system::raw::{BAD_ARGUMENT, REFUSED};
fn cidr(s: &str) -> Result<(IpAddr, u8)> {
    let (a, b) = s.split_once('/').ok_or(BAD_ARGUMENT)?;
    let a: IpAddr = a.parse().map_err(|_| BAD_ARGUMENT)?;
    let b: u8 = b.parse().map_err(|_| BAD_ARGUMENT)?;
    if b > if a.is_ipv4() { 32 } else { 128 } {
        return Err(BAD_ARGUMENT);
    }
    Ok((a, b))
}
fn connected(address: IpAddr, prefix: u8) -> Option<IpAddr> {
    Some(match address {
        IpAddr::V4(v) => IpAddr::V4(
            (u32::from(v)
                & u32::MAX
                    .checked_shl(u32::from(32u8.checked_sub(prefix)?))
                    .unwrap_or(0))
            .into(),
        ),
        IpAddr::V6(v) => IpAddr::V6(
            (u128::from(v)
                & u128::MAX
                    .checked_shl(u32::from(128u8.checked_sub(prefix)?))
                    .unwrap_or(0))
            .into(),
        ),
    })
}
fn output(w: &mut impl Write, args: fmt::Arguments) -> Result<()> {
    w.write_fmt(args).map_err(|_| REFUSED)
}
pub fn run(s: &mut Session, args: &[&str], w: &mut impl Write, fr: bool) -> Result<()> {
    let info = s.request(Frame::new(Op::Discover))?;
    match args {
        [] | ["show"] => {
            let rows = [
                s.request(Frame::new(Op::Interface4))?,
                s.request(Frame::new(Op::Interface6))?,
            ];
            if rows.iter().any(|r| r.generation != info.generation) {
                return Err(nova_system::raw::REVOKED);
            }
            for r in rows {
                output(
                    w,
                    format_args!(
                        "net{} {}/{}  {} {}\n",
                        r.interface,
                        r.address.ok_or(REFUSED)?,
                        r.prefix,
                        if fr { "génération" } else { "generation" },
                        r.generation
                    ),
                )?;
            }
            Ok(())
        }
        ["route"] | ["route", "show"] => {
            for op in [Op::Interface4, Op::Interface6] {
                let r = s.request(Frame::new(op))?;
                if r.generation != info.generation {
                    return Err(nova_system::raw::REVOKED);
                }
                let prefix = connected(r.address.ok_or(REFUSED)?, r.prefix).ok_or(REFUSED)?;
                output(
                    w,
                    format_args!(
                        "{}/{} {} net{}\n",
                        prefix,
                        r.prefix,
                        if fr { "directe" } else { "on-link" },
                        r.interface
                    ),
                )?;
            }
            for i in 0..=u16::MAX {
                let mut q = Frame::new(Op::Route);
                q.value = i;
                q.generation = info.generation;
                let r = s.request(q)?;
                let Some(a) = r.address else { return Ok(()) };
                output(
                    w,
                    format_args!(
                        "{}/{} via {} net{}\n",
                        a,
                        r.prefix,
                        r.gateway.ok_or(REFUSED)?,
                        r.interface
                    ),
                )?;
            }
            Err(REFUSED)
        }
        _ => {
            let (op, dest, gw) = match args {
                ["address", "set", a] => (Op::Address, *a, None),
                ["route", "add", a, "via", g] => (
                    Op::Install,
                    *a,
                    Some(g.parse::<IpAddr>().map_err(|_| BAD_ARGUMENT)?),
                ),
                ["route", "del", a] => (Op::Remove, *a, None),
                _ => return Err(BAD_ARGUMENT),
            };
            let (address, prefix) = cidr(dest)?;
            let make = |op| {
                let mut q = Frame::new(op);
                q.generation = info.generation;
                q
            };
            s.request(make(Op::Begin))?;
            let mut change = make(op);
            change.address = Some(address);
            change.prefix = prefix;
            change.gateway = gw;
            match s.request(change).and_then(|_| s.request(make(Op::Commit))) {
                Ok(r) => output(
                    w,
                    format_args!(
                        "net{} {} {}\n",
                        r.interface,
                        if fr { "génération" } else { "generation" },
                        r.generation
                    ),
                ),
                Err(e) => {
                    let _ = s.request(make(Op::Abort));
                    Err(e)
                }
            }
        }
    }
}
