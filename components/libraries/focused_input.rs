//! Focused IPC input for an application. No privileged I/O, global keyboard or UART.
use crate::runtime as rt;
pub use crate::terminal_decode::{Decoder, Key, Layout};

pub struct Focus {
    rx: u64,
    decoder: Decoder,
}
impl Focus {
    pub fn bootstrap(layout: Layout) -> rt::Result<Self> {
        let rx = rt::value(rt::call(rt::IPC_BOOTSTRAP, 0, 0, 0))?;
        Self::from_endpoint(rx, layout)
    }
    /// Use a RECEIVE capability explicitly supplied to this process by the launcher.
    pub fn from_endpoint(rx: u64, layout: Layout) -> rt::Result<Self> {
        if rx == 0 { return Err(rt::DENIED); }
        Ok(Self { rx, decoder: Decoder::new(layout) })
    }
    pub fn wait(&mut self, ticks: u64) -> rt::Result<Key> {
        if self.decoder.closed() {
            return Err(rt::CLOSED);
        }
        if let Some(key) = self.decoder.buffered() {
            return Ok(key);
        }
        let msg = match rt::receive_for(self.rx, ticks) {
            Ok(message) => message,
            Err(error @ (rt::DENIED | rt::CLOSED | rt::REVOKED)) => {
                self.decoder.retire();
                return Err(error);
            }
            Err(error) => return Err(error),
        };
        let Some(bytes) = msg.payload.get(..msg.len as usize) else {
            return self.decoder.receive(0, 0, &[]);
        };
        self.decoder.receive(msg.kind, msg.tag, bytes)
    }
}
