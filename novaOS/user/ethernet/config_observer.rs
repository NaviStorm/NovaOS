//! Exemple de client NCFG en lecture seule. Aucune capacité de transport ou de configuration requise.
#![no_std]
#![no_main]

use nova_system::network::{Frame, OBSERVE, Op, Session};
#[allow(dead_code)]
#[path = "../storage/runtime.rs"]
mod runtime;

fn inspect() -> runtime::Result<()> {
    let (mut service, admitted) = Session::from_launch()?;
    if admitted.value & OBSERVE == 0 {
        return Err(runtime::DENIED);
    }
    for op in [Op::Interface4, Op::Interface6] {
        let info = service.request(Frame::new(op))?;
        if info.address.is_none() || info.generation != admitted.generation {
            return Err(runtime::REVOKED);
        }
    }
    Ok(())
}

#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    runtime::exit(inspect().err().unwrap_or(0))
}
