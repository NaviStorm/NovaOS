use alloc::string::String;
use nova_cli::{console, runtime as rt, tty};
use nova_system::network::Session;
use spin::Mutex;
static NETWORK: Mutex<Option<Session>> = Mutex::new(None);
pub fn close() -> rt::Result<()> {
    let mut session = match NETWORK.lock().take() {
        Some(s) => s,
        None => Session::from_launch()?.0,
    };
    session.request(nova_system::network::Frame::new(
        nova_system::network::Op::Close,
    ))?;
    Ok(())
}
pub fn command(args: &[&str], french: bool) -> rt::Result<u64> {
    let mut slot = NETWORK.lock();
    if slot.is_none() {
        *slot = Some(Session::from_launch()?.0);
    }
    let mut text = String::new();
    super::netctl_command::run(slot.as_mut().ok_or(rt::DENIED)?, args, &mut text, french)?;
    console::write(tty::OUTPUT, &text)?;
    Ok(0)
}
