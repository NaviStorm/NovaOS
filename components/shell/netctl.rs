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
    if let Err(code) =
        super::netctl_command::run(slot.as_mut().ok_or(rt::DENIED)?, args, &mut text, french)
    {
        use nova_system::network::automatic as a;
        let reason = match code {
            e if e == u64::from(a::NO_DATA) => Some((
                "DNS: name or record not found",
                "DNS : nom ou enregistrement introuvable",
            )),
            e if e == u64::from(a::DNS_SERVER_ERROR) => {
                Some(("DNS: server failure", "DNS : échec du serveur"))
            }
            e if e == u64::from(a::DNS_TRUNCATED) => {
                Some(("DNS: truncated UDP reply", "DNS : réponse UDP tronquée"))
            }
            e if e == u64::from(a::NO_SERVER) => {
                Some(("DNS: no configured server", "DNS : aucun serveur configuré"))
            }
            _ => None,
        };
        if let Some((en, fr)) = reason {
            console::write(tty::ERROR, if french { fr } else { en })?;
            console::write(tty::ERROR, "\n")?;
        }
        return Err(code);
    }
    console::write(tty::OUTPUT, &text)?;
    Ok(0)
}
