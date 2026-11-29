//! Profil du service NovaFS lorsqu'un support est explicitement attribué.
//! Le diagnostic de persistance porte sur des secteurs réservés de l'image de test.
use crate::runtime::*;
#[allow(dead_code)]
#[path = "../../abi/block.rs"]
mod w;
use crate::runtime::bulk;
#[path = "stream_lane.rs"]
mod stream_lane;

// Le courtier NVMe qualifie les commandes avec une échéance matérielle de 5 s.
// La réception du relais doit pouvoir rapporter ce statut avant son propre délai.
#[cfg(feature = "nvme-lab")]
fn receive(port: u64) -> Result<ReceiveV1> {
    if matches!(config(1), 1000..=1002) {
        receive_for(port, 3000)
    } else {
        crate::runtime::receive(port)
    }
}
pub(crate) struct Block {
    tx: u64,
    rx: u64,
    tag: u64,
    pub(crate) features: u32,
    pub(crate) sector_size: usize,
    #[cfg(feature = "nvme-lab")]
    pub(crate) failed_cqe: Option<crate::nvme_diagnostic::Cause>,
}
impl Block {
    #[allow(dead_code)]
    pub(crate) fn exchange_count(&self) -> u64 {
        self.tag
    }
    #[inline(never)]
    fn exchange(&mut self, buf: &mut w::Wire) -> Result<()> {
        self.tag = self.tag.checked_add(1).ok_or(LIMIT)?;
        send(self.tx, self.tag, buf)?;
        self.response(buf)
    }
    fn response(&mut self, buf: &mut w::Wire) -> Result<()> {
        let r = receive(self.rx)?;
        if r.tag != self.tag || r.kind != 1 {
            return Err(BAD_ARGUMENT);
        }
        #[cfg(feature = "nvme-lab")]
        if r.len as usize == 1 + crate::nvme_diagnostic::LEN && matches!(config(1), 1000..=1002) {
            if u64::from(r.payload[0]) != crate::protocol::IO {
                return Err(BAD_ARGUMENT);
            }
            let cause = crate::nvme_diagnostic::Cause::decode(&r.payload[1..r.len as usize])
                .ok_or(BAD_ARGUMENT)?;
            self.failed_cqe = Some(cause);
            return Err(crate::protocol::IO);
        }
        if r.len == 1 {
            let status = u64::from(r.payload[0]);
            if buf[1] == w::DISCOVER && status == BAD_ARGUMENT {
                // Les anciens relais et pilotes rejettent une opération inconnue par cet octet.
                return Err(UNKNOWN_CALL);
            }
            return Err(if status == OK { BAD_ARGUMENT } else { status });
        }
        if r.len != 128 || buf[..3] != r.payload[..3] {
            return Err(BAD_ARGUMENT);
        }
        *buf = r.payload;
        Ok(())
    }
    fn negotiate(&mut self) -> Result<()> {
        let lane = config(10);
        if lane == 0 || bulk::features(lane, SEND)? & IPC_FEATURE_PAGE == 0
            || bulk::features(lane, RECEIVE)? & IPC_FEATURE_PAGE == 0
        {
            return Ok(());
        }
        let wanted = w::IMPLEMENTED
            | if matches!(config(1), 41 | 42) {
                w::FEATURE_STREAM
            } else {
                0
            };
        let mut frame = w::discovery(wanted, false);
        match self.exchange(&mut frame) {
            Ok(()) => self.features = w::offered(&frame, wanted).ok_or(REFUSED)?,
            Err(UNKNOWN_CALL) => (),
            Err(e) => return Err(e),
        }
        Ok(())
    }
    pub(crate) fn group_pages(&self) -> usize {
        if self.features & w::FEATURE_STREAM != 0 {
            w::STREAM_PAGES
        } else {
            1
        }
    }
    pub(crate) fn stream(
        &mut self,
        write: bool,
        lbas: impl Iterator<Item = u64>,
        mut move_page: impl FnMut(usize, u64) -> Result<()>,
    ) -> Result<usize> {
        if self.features & w::FEATURE_STREAM == 0 {
            return Err(DENIED);
        }
        let mut addresses = [0u8; 4096];
        let mut n = 0;
        for (dst, lba) in addresses.chunks_exact_mut(8).zip(lbas) {
            dst.copy_from_slice(&lba.to_le_bytes());
            n += 1;
        }
        let mut frame = w::stream_frame(if write { w::WRITE } else { w::READ }, n);
        if n == 0 {
            return Err(BAD_ARGUMENT);
        }
        let expected = frame;
        self.tag = self.tag.checked_add(1).ok_or(LIMIT)?;
        w::stream_tag(self.tag, n).ok_or(LIMIT)?;
        bulk::put(
            config(10),
            w::stream_tag(self.tag, 0).ok_or(LIMIT)?,
            &addresses[..n * 8],
        )?;
        send(self.tx, self.tag, &frame)?;
        for i in 0..n {
            let tag = w::stream_tag(self.tag, i + 1).ok_or(LIMIT)?;
            stream_lane::wait(if write { WOULD_BLOCK } else { REFUSED }, || {
                move_page(i, tag)
            })?;
        }
        self.response(&mut frame)?;
        if frame != expected {
            return Err(BAD_ARGUMENT);
        }
        Ok(n)
    }
    fn compat_page(&mut self, first: u64, data: &mut [u8; 4096], write: bool) -> Result<()> {
        if !matches!(self.sector_size, 512 | 4096) {
            return Err(BAD_ARGUMENT);
        }
        for (i, sector) in data.chunks_exact_mut(self.sector_size).enumerate() {
            self.transfer(sector, first.checked_add(i as u64).ok_or(BAD_ARGUMENT)?, write)?;
        }
        Ok(())
    }
    fn page_frame(op: u8, lba: u64) -> w::Wire {
        let mut frame = w::blank(op);
        frame[2] = w::PAGE_PHASE;
        w::put(&mut frame, 4, 4096);
        frame[8..16].copy_from_slice(&lba.to_le_bytes());
        frame
    }
    fn exchange_page(&mut self, op: u8, lba: u64) -> Result<()> {
        let expected = Self::page_frame(op, lba);
        let mut frame = expected;
        self.exchange(&mut frame)?;
        if frame != expected {
            return Err(BAD_ARGUMENT);
        }
        Ok(())
    }
    pub(crate) fn read_page(&mut self, lba: u64, cap: u64, out: &mut [u8; 4096]) -> Result<()> {
        if self.features & w::FEATURE_PAGE == 0 {
            return self.compat_page(lba, out, false);
        }
        self.exchange_page(w::READ, lba)?;
        bulk::take(cap, self.tag, out)
    }
    pub(crate) fn write_page(&mut self, lba: u64, cap: u64, data: &[u8; 4096]) -> Result<()> {
        if self.features & w::FEATURE_PAGE == 0 {
            return self.compat_page(lba, &mut *zeroize::Zeroizing::new(*data), true);
        }
        let tag = self.tag.checked_add(1).ok_or(LIMIT)?;
        bulk::put(cap, tag, data)?;
        self.exchange_page(w::WRITE, lba)
    }
    fn command(&mut self, op: u8) -> Result<w::Wire> {
        let mut b = w::blank(op);
        self.exchange(&mut b)?;
        Ok(b)
    }
    #[inline(never)]
    pub(crate) fn transfer(&mut self, bytes: &mut [u8], lba: u64, write: bool) -> Result<()> {
        let size = bytes.len();
        let op = if write { w::WRITE } else { w::READ };
        let base = |phase| {
            let mut f = w::blank(op);
            f[2] = phase;
            f[8..16].copy_from_slice(&lba.to_le_bytes());
            f
        };
        self.exchange(&mut base(w::BEGIN))?;
        if !write {
            self.exchange(&mut base(w::END))?
        }
        for at in (0..size).step_by(w::MAX) {
            let n = w::MAX.min(size - at);
            let mut f = base(w::PIECE);
            w::put(&mut f, 4, n as u32);
            w::put(&mut f, 16, at as u32);
            if write {
                f[32..32 + n].copy_from_slice(&bytes[at..at + n]);
            }
            self.exchange(&mut f)?;
            if !write {
                if w::lba(&f) != lba
                    || w::number(&f, 4) != n as u32
                    || w::number(&f, 16) != at as u32
                {
                    return Err(BAD_FRAME as u64);
                }
                bytes[at..at + n].copy_from_slice(&f[32..32 + n]);
            }
        }
        if write {
            self.exchange(&mut base(w::END))?
        }
        Ok(())
    }
    pub(crate) fn close(&mut self) -> Result<()> {
        self.command(w::CLOSE).map(|_| ())
    }
    pub(crate) fn flush(&mut self) -> Result<()> {
        #[cfg(feature = "t4-flight")]
        crate::publication_witness::arm_backend(self.rx);
        self.command(w::FLUSH).map(|_| ())
    }
    fn sector(&mut self, size: usize, lba: u64, write: bool) -> Result<()> {
        let mut page = [0; 4096];
        let sector = &mut page[..size];
        if write {
            for (i, b) in sector.iter_mut().enumerate() {
                *b = pattern(lba, i)
            }
        }
        self.transfer(sector, lba, write)?;
        if !write
            && sector
                .iter()
                .enumerate()
                .any(|(i, &b)| b != pattern(lba, i))
        {
            return Err(REFUSED);
        }
        Ok(())
    }
}
fn pattern(block: u64, at: usize) -> u8 {
    (block as u8)
        .wrapping_mul(29)
        .wrapping_add((at as u8).wrapping_mul(37))
        ^ ((at >> 5) as u8)
        ^ 0xb7
}
fn log(s: &[u8]) {
    let _ = call(DEBUG_WRITE, s.as_ptr() as u64, s.len() as u64, 0);
}
fn exercise(d: &mut Block, mode: u64) -> Result<()> {
    let info = d.command(w::INFO)?;
    let size = w::number(&info, 4) as usize;
    let count = w::lba(&info);
    if !matches!(size, 512 | 4096) || count == 0 {
        return Err(BAD_ARGUMENT);
    }
    #[cfg(feature = "installation")]
    if matches!(mode, 43 | 44) {
        let rights = if mode == 43 { 15 } else { 9 };
        if w::number(&info, 16) != rights {
            return Err(DENIED);
        }
        let device =
            crate::device::IpcDevice::new(d, size as u32, count).map_err(crate::device::status)?;
        if mode == 44 {
            return crate::files::classer(&device);
        }
        return crate::files::initialiser(&device);
    }
    if matches!(mode, 9 | 10) {
        use novafs::Device;
        let mut device =
            &crate::device::IpcDevice::new(d, size as u32, count).map_err(crate::device::status)?;
        let logical = 2;
        if device.blocks() <= logical {
            return Err(BAD_ARGUMENT);
        }
        let expected = core::array::from_fn(|i| pattern(logical, i));
        if mode == 9 {
            device
                .write(logical, &expected)
                .map_err(crate::device::status)?;
            device.flush().map_err(crate::device::status)?;
            log(b"NVFS adaptateur FLUSH confirme");
        } else if device.read(logical).map_err(crate::device::status)? != expected {
            return Err(REFUSED);
        } else {
            log(b"NVFS adaptateur READ 4096 confirme");
        }
        return Ok(());
    }
    if mode == 3 {
        log(b"NVFS INFO support accessible");
        return Ok(());
    }
    let base = 8192 / size as u64;
    if base >= count || (mode == 6 && base + 63 >= count) {
        return Err(BAD_ARGUMENT);
    }
    match mode {
        4 | 8 => {
            d.sector(size, base, true)?;
            log(b"NVFS WRITE accepte");
            d.command(w::FLUSH)?;
            log(b"NVFS FLUSH confirme");
        }
        5 => {
            d.sector(size, base, false)?;
            log(b"NVFS READ octets compares");
        }
        6 => {
            for random in [false, true] {
                for write in [true, false] {
                    for i in 0..32u64 {
                        let n = if random { (i * 13 + 7) % 32 } else { i };
                        d.sector(size, base + 32 + n, write)?;
                    }
                    if write {
                        d.command(w::FLUSH)?;
                    }
                    log(match (random, write) {
                        (false, true) => b"NVFS seq write",
                        (false, false) => b"NVFS seq read",
                        (true, true) => b"NVFS rand write",
                        (true, false) => b"NVFS rand read",
                    });
                }
            }
        }
        _ => return Err(BAD_ARGUMENT),
    }
    Ok(())
}
pub fn serve() -> Result<()> {
    let (tx, rx) = channels()?;
    let mut d = Block { tx, rx, tag: 0, features: 0, sector_size: 0,
        #[cfg(feature = "nvme-lab")]
        failed_cqe: None,
    };
    #[cfg(feature = "nvme-lab")]
    if (1000..=1002).contains(&config(1)) {
        d.negotiate()?;
        if d.features & w::FEATURE_PAGE == 0 {
            return Err(REFUSED);
        }
        let info = d.command(w::INFO)?;
        let writable = config(1) != 1002;
        if w::number(&info, 16) != (if writable { 15 } else { 9 }) {
            return Err(DENIED);
        }
        let sector = w::number(&info, 4);
        let count = w::lba(&info);
        if u64::from(sector).checked_mul(count) != Some((4 << 20) - 4096) {
            return Err(REFUSED);
        }
        let dev = crate::device::IpcDevice::new(&mut d, sector, count).map_err(crate::device::status)?;
        return crate::files::serve(&dev, sector, writable);
    }
    if matches!(config(1), 41 | 42 | 73 | 74) {
        d.negotiate()?;
    }
    if matches!(config(1), 11..=42 | 73 | 74) {
        let info = d.command(w::INFO)?;
        let writable = w::number(&info, 16) & 6 == 6;
        if !writable && !matches!(config(1), 12 | 13 | 23 | 26 | 30 | 37 | 38) {
            return Err(DENIED);
        }
        let dev = crate::device::IpcDevice::new(&mut d, w::number(&info, 4), w::lba(&info))
            .map_err(crate::device::status)?;
        return crate::files::serve(&dev, w::number(&info, 4), writable);
    }
    let (front, back) = (config(4), config(5));
    let mode = config(1);
    for (id, op) in [(1, INFO), (2, FIN)] {
        let r = receive_for(front, 5000)?;
        if r.kind != 1
            || r.tag != id
            || r.len != 8
            || r.payload[..8] != [WIRE_VERSION, op, 0, 0, 0, 0, 0, 0]
        {
            return Err(BAD_ARGUMENT);
        }
        let status = if op == INFO {
            exercise(&mut d, mode)
        } else {
            d.command(w::CLOSE).map(|_| ())
        };
        let mut result = [0u8; 12];
        result[0] = 1;
        result[4] = 1;
        result[8..].copy_from_slice(IDENTITY);
        if let Err(e) = status {
            result[1] = e as u8
        }
        send(back, id, &result)?;
        status?;
    }
    Ok(())
}
