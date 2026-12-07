//! Private focus endpoint. Text is echoed only to the output explicitly granted at launch.
#![no_std]
#![no_main]
#[allow(dead_code)]
mod hid;
mod layout;
#[allow(dead_code)]
#[path = "../storage/runtime.rs"]
mod runtime;
#[allow(dead_code)]
#[path = "../../abi/terminal.rs"]
mod tty;
use runtime as rt;

fn write(text: &str) -> rt::Result<()> {
    rt::value(rt::call(
        tty::CONSOLE,
        tty::OUTPUT.into(),
        text.as_ptr() as u64,
        text.len() as u64,
    ))
    .map(|_| ())
}
fn session() -> rt::Result<()> {
    if rt::config(1) == 2 {
        // A foreign process is given the exact numeric handle deliberately.
        if rt::receive_for(rt::config(0), 0).err() != Some(rt::DENIED)
            || rt::call(tty::CONSOLE, tty::INPUT.into(), 0, 0).status != rt::DENIED
        {
            return Err(rt::REFUSED);
        }
        return Ok(());
    }
    let rx = rt::value(rt::call(rt::IPC_BOOTSTRAP, 0, 0, 0))?;
    if rt::call(tty::CONSOLE, tty::INPUT.into(), 0, 0).status != rt::DENIED
        || rt::send(rx, 0, &[]).err() != Some(rt::DENIED)
    {
        return Err(rt::REFUSED);
    }
    let layout = if rt::config(1) == 0 {
        layout::Layout::Us
    } else {
        layout::Layout::Fr
    };
    let mut compose = layout::Composer::default();
    let mut route = hid::wire::Route::default();
    write("INPUT6D READY\n")?;
    loop {
        let msg = match rt::receive_for(rx, 15000) {
            Err(rt::TIMED_OUT) => continue,
            other => other?,
        };
        if msg.kind != 1 {
            return Err(rt::BAD_ARGUMENT);
        }
        if msg.tag == hid::wire::END && msg.len == 0 {
            return Ok(());
        }
        if msg.tag == hid::wire::DETACHED && msg.len == 4 {
            let g = u32::from_le_bytes(msg.payload[..4].try_into().unwrap());
            if !route.detach(g) {
                return Err(rt::REVOKED);
            }
            compose = layout::Composer::default();
            continue;
        }
        if msg.tag != hid::wire::EVENT || msg.len != 8 {
            return Err(rt::BAD_ARGUMENT);
        }
        let (g, event) = hid::Event::decode(&msg.payload[..8]).ok_or(rt::BAD_ARGUMENT)?;
        if !route.accept(g) {
            return Err(rt::REVOKED);
        }
        if event.usage == 41 && event.edge == hid::Edge::Down {
            return Ok(());
        }
        let mut result = Ok(());
        compose.text(layout, event, |c| {
            if result.is_ok() {
                result = match c {
                    '\u{8}' => write("⌫"),
                    '\t' => write("    "),
                    _ => write(c.encode_utf8(&mut [0; 4])),
                }
            }
        });
        result?;
    }
}
#[unsafe(no_mangle)]
extern "C" fn run() -> ! {
    rt::exit(session().err().unwrap_or(0))
}
