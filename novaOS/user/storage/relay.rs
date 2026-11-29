#![no_std]
#![no_main]
mod runtime;
mod block_service;
#[allow(dead_code)]
#[path = "../../abi/block.rs"]
mod wire;
use runtime::*;
#[cfg(any(t4_relay_f1, t4_relay_f2))]
#[path = "../../tests/novafs_t4/relay.rs"]
mod injection;
fn serve() -> Result<()> {
    let (input, output) = channels()?;
    let lower = (config(2), config(3));
    let mut last = 0;
    #[cfg(any(t4_relay_f1, t4_relay_f2))]
    let mut barriers = 0;
    loop {
        let mut m = block_service::request(input, output, last, matches!(config(1), 41 | 42))?;
        if m.payload[1] == wire::DISCOVER {
            let bits = wire::number(&m.payload, 40)
                & (wire::IMPLEMENTED
                    | if matches!(config(1), 41 | 42) {
                        wire::FEATURE_STREAM
                    } else {
                        0
                    });
            wire::put(&mut m.payload, 40, bits);
        }
        last = m.tag;
        send(lower.0, m.tag, &m.payload)?;
        let answer = if m.payload[2] == wire::STREAM_PHASE {
            receive_for(lower.1, 5000)?
        } else {
            receive(lower.1)?
        };
        if answer.kind != 1 || answer.tag != m.tag || !matches!(answer.len, 1 | 128) {
            return Err(BAD_ARGUMENT);
        }
        if m.payload[1] == wire::DISCOVER && answer.len == 128
            && wire::offered(&answer.payload, wire::number(&m.payload, 40)).is_none()
        {
            return Err(REFUSED);
        }
        #[cfg(any(t4_relay_f1, t4_relay_f2))]
        if m.payload[1] == wire::FLUSH && answer.len == 128 {
            injection::after_flush(&mut barriers);
        }
        send(output, m.tag, &answer.payload[..answer.len as usize])?;
        if m.payload[1] == wire::CLOSE && answer.len == 128 {
            return Ok(());
        }
    }
}
// Sûreté : point d'entrée privé de l'image plate du service bloc.
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    exit(serve().err().unwrap_or(0))
}
