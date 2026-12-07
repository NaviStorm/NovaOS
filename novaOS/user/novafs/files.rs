//! Un endpoint privé donne accès à un seul volume et à sa table locale de handles.
use crate::{device::IpcDevice, protocol as w, runtime as rt};
use alloc::sync::Arc;
use alloc::{string::String, vec::Vec};
use core::sync::atomic::{AtomicI64, Ordering};
use novafs::time::{Clock, Timestamp};
use novafs::{Device, Engine, Error, Kind, Mode, View, codec::Anchor};
use w::Frame;

struct Civil(AtomicI64);

impl Civil {
    fn sample(&self) -> rt::Result<Timestamp> {
        let seconds = rt::value(rt::call(rt::CLOCK_UTC, 0, 0, 0))?;
        let seconds = i64::try_from(seconds).map_err(|_| rt::REFUSED)?;
        self.0.store(seconds, Ordering::Relaxed);
        Timestamp::utc(seconds, 0).map_err(error)
    }
}

impl Clock for Civil {
    fn now(&self) -> Timestamp {
        Timestamp::utc(self.0.load(Ordering::Relaxed), 0).unwrap()
    }
}

fn error(e: Error) -> u64 {
    #[cfg(feature = "nvme-lab")]
    if matches!(rt::config(1), 1000..=1002) {
        // Le statut applicatif UNCERTAIN reste nécessaire après une publication.
        // La cause basse exacte figure également dans la trace de qualification.
        let cause = match &e {
            Error::Publication { cause, .. } => cause.as_ref(),
            error => error,
        };
        if let Error::Io(novafs::io::Error(novafs::io::ErrorKind::Status(status))) = cause {
            let mut line = *b"NVME P9 statut bloc=00";
            let hex = b"0123456789abcdef";
            line[20] = hex[((status >> 4) & 15) as usize];
            line[21] = hex[(status & 15) as usize];
            rt::call(rt::DEBUG_WRITE, line.as_ptr() as u64, line.len() as u64, 0);
        }
    }
    match e {
        Error::UnknownOutcome | Error::Publication { .. } => w::UNCERTAIN,
        #[cfg(feature = "nvme-lab")]
        Error::Io(novafs::io::Error(novafs::io::ErrorKind::Status(code)))
            if matches!(rt::config(1), 1000..=1002) => code,
        Error::Unavailable | Error::Io(_) => w::IO,
        Error::Corrupt(_) => w::CORRUPT,
        Error::Invalid(_) | Error::NotDirectory | Error::IsDirectory => rt::BAD_ARGUMENT,
        Error::Limit(_) => rt::LIMIT,
        Error::NoSpace | Error::PoolFull | Error::QuotaExceeded | Error::MaintenanceExhausted => {
            w::FULL
        }
        Error::NoMemory => rt::NO_MEMORY,
        Error::NotFound => w::NOT_FOUND,
        Error::ReadOnly => rt::DENIED,
        _ => w::BUSY,
    }
}
struct File {
    key: u64,
    id: u64,
    kind: Kind,
    rights: u8,
}
/// Le propriétaire est la session Client. Chaque fragment doit retrouver le handle vivant.
struct ReadWindow {
    handle: u64,
    start: u64,
    total: usize,
    generation: u64,
    revision: u64,
    sent: usize,
    bytes: Vec<u8>,
}
struct Pending {
    #[cfg(feature = "transactions-t3")]
    holder: (u64, bool, Option<u64>),
    #[cfg(feature = "transactions-t3")]
    grace: u64,
    file: u64,
    offset: u64,
    size: usize,
    reserved: u64,
    bytes: Vec<u8>,
}
#[derive(Default)]
struct PathInput {
    total: usize,
    bytes: Vec<u8>,
}
struct Client {
    id: u64,
    mounted: bool,
    #[cfg(feature = "transactions-t3")]
    tx_negotiated: bool,
    closed: bool,
    scoped: bool,
    private_root: Option<u64>,
    copy_source: Option<u64>,
    rights: u8,
    cwd: (u64, u8),
    handles: Vec<File>,
    read_window: Option<ReadWindow>,
    paths: [PathInput; 2],
    targets: Vec<selected::Target>,
    copy: Option<(u64, String, u64)>,
}
impl Client {
    fn new(id: u64, rights: u8) -> Self {
        Self {
            id,
            mounted: false,
            #[cfg(feature = "transactions-t3")]
            tx_negotiated: false,
            closed: false,
            scoped: false,
            private_root: None,
            copy_source: None,
            rights,
            cwd: (0, 0),
            handles: Vec::new(),
            read_window: None,
            paths: Default::default(),
            targets: Vec::new(),
            copy: None,
        }
    }
    fn handle(&self, key: u64) -> rt::Result<&File> {
        self.handles
            .iter()
            .find(|f| f.key == key)
            .ok_or(rt::REVOKED)
    }
}
struct Session<'a, 'b> {
    dev: &'a IpcDevice<'b>,
    sector: u32,
    writable: bool,
    fs: Option<Engine<&'a IpcDevice<'b>>>,
    clock: Arc<Civil>,
    next: u64,
    pending: Option<Pending>,
    failed: Option<u64>,
    temporary: temporary::Views,
    #[cfg(feature = "transactions-t3")]
    tx: transactions::Transactions,
    cache: Option<cache_store::Store>,
    configuration: configuration::State,
    journal: journal::State,
}
fn shape(ok: bool) -> rt::Result<()> {
    if ok { Ok(()) } else { Err(rt::BAD_ARGUMENT) }
}
impl Session<'_, '_> {
    fn require_cli_format(&self, p9: bool) -> rt::Result<()> {
        // Les deux ancres et leurs manifestes sont lus et vérifiés via le
        // codec P9 avant un montage inscriptible, donc avant même son FLUSH.
        let mut profile = None;
        for slot in 0..=1 {
            let anchor = Anchor::decode(&self.dev.read(slot).map_err(error)?, slot).map_err(error)?;
            let bytes = self.dev.read(anchor.manifest.block).map_err(error)?;
            let manifest = novafs::codec::Manifest::decode(&bytes, anchor.ids, anchor.manifest)
                .map_err(error)?;
            let seen = (anchor.ids, manifest.atime.is_some());
            if profile.replace(seen).is_some_and(|previous| previous != seen) {
                return Err(w::CORRUPT);
            }
        }
        if profile.is_none_or(|(_, has_dates)| has_dates != p9) {
            let message: &[u8] = if p9 {
                b"TMP format P8 non pris en charge"
            } else {
                b"CLI historique P8 refuse le format P9"
            };
            rt::call(rt::DEBUG_WRITE, message.as_ptr() as u64, message.len() as u64, 0);
            return Err(w::UNSUPPORTED);
        }
        Ok(())
    }

    fn mount_volume(&mut self) -> rt::Result<()> {
        if self.fs.is_some() {
            return Ok(());
        }
        #[cfg(feature = "nvme-lab")]
        if rt::config(1) == 1000 {
            // Le formatage de laboratoire exige le bail vierge entier.
            // Le moteur vérifie tous ses blocs avant sa première écriture.
            let ids = novafs::Ids { fs: *b"NOVA0190-Q35-P9F", lv: *b"NOVA0190-Q35-P9V" };
            self.clock.sample()?;
            let fs = Engine::format_p9(self.dev, ids, novafs::time::Atime::No, Some(self.clock.clone())).map_err(error)?;
            fs.unmount().map_err(error)?;
        }
        let first = self.dev.read(0).map_err(error)?;
        if &first[..8] != b"NOVAP0FS" {
            return Err(w::UNSUPPORTED);
        }
        if rt::config(1) == 23 {
            crate::qualification::stop(b"COUPURE remontage");
        }
        let ids = Anchor::decode(&first, 0).map_err(error)?.ids;
        let mut lv = [0u8; 16];
        if rt::config(1) == 41 {
            lv[..8].copy_from_slice(&rt::config(2).to_le_bytes());
            lv[8..].copy_from_slice(&rt::config(3).to_le_bytes());
        }
        if lv != [0; 16] {
            let mut fs_id = lv;
            fs_id[15] ^= 1;
            if ids != (novafs::Ids { fs: fs_id, lv }) {
                return Err(w::CORRUPT);
            }
            let check =
                Engine::mount_current(self.dev, ids, Mode::ReadOnly).map_err(error)?;
            if check.atime_policy() != Some(novafs::time::Atime::Relative) {
                return Err(w::UNSUPPORTED);
            }
            check.unmount().map_err(error)?;
        }
        let mode = if self.writable {
            Mode::ReadWrite
        } else {
            Mode::ReadOnly
        };
        let mut fs = if matches!(rt::config(1), 73 | 74) {
            Engine::mount(self.dev, ids, mode)
        } else {
            Engine::mount_current(self.dev, ids, mode)
        }.map_err(error)?;
        if self.writable && fs.atime_policy().is_some() {
            self.clock.sample()?;
            fs.set_clock(self.clock.clone());
            if self.temporary.enabled {
                fs.reserve_directory_admission();
            }
            if matches!(rt::config(1), 41 | 42) {
                fs.set_staging_budget(w::EDIT_CREDIT);
            }
        }
        self.fs = Some(fs);
        Ok(())
    }

    fn close_volume(&mut self) -> rt::Result<()> {
        let fs = self.fs.as_mut().ok_or(rt::CLOSED)?;
        if self.writable {
            while fs.collection_pending().map_err(error)? {
                fs.collect().map_err(error)?;
            }
        }
        self.fs.take().unwrap().unmount().map_err(error)?.close().map_err(error)
    }

    fn dispatch(
        &mut self,
        client: &mut Client,
        other: Option<&Client>,
        q: &Frame,
        a: &mut Frame,
    ) -> rt::Result<()> {
        let op = q[1];
        let flags = q[2];
        let n = w::length(q);
        let session = w::word(q, 8);
        let handle = w::word(q, 16);
        let offset = w::word(q, 24);
        let total = w::word(q, 32);
        shape(q[0] == w::VERSION && q[3] == 0 && q[6..8] == [0; 2] && n <= w::FRAGMENT)?;
        let content = if matches!(
            op,
            w::WRITE
                | w::OPEN
                | w::PATH_FRAGMENT
                | w::DIR_OPEN
                | w::OPEN_AT
                | w::LOOKUP_AT
                | w::MKDIR_AT
                | w::RMDIR
                | w::UNLINK_AT
                | w::READDIR
        ) {
            n
        } else if op == w::READ && flags == w::IF_REVISION {
            8
        } else {
            0
        };
        shape(q[w::PAYLOAD + content..].iter().all(|b| *b == 0))?;
        let plain = flags == 0 && n == 0 && offset == 0 && total == 0;
        if let Some(e) = self.failed {
            return Err(e);
        }
        if !(op == w::READ && flags == w::CONTINUE) {
            client.read_window = None;
        }
        if op == w::MOUNT {
            shape(
                matches!(flags, 0 | w::MOUNT_PROGRESS)
                    && n == 0
                    && offset == 0
                    && total == 0
                    && session == 0
                    && handle == 0,
            )?;
            if client.mounted {
                return Err(w::BUSY);
            }
            self.mount_volume()?;
            #[cfg(feature = "transactions-t3-death")]
            if self.writable && client.id >> 63 == 1 && !client.scoped
                && client.private_root.is_none() && rt::config(19) == 0x54335055
            {
                // The isolated publication witness receives one pre-opened object.
                // Ordinary handles use keys below 2^63. The mount remains read-only.
                let witness = self.fs.as_ref().ok_or(rt::CLOSED)?.stat("/peerpub").map_err(error)?;
                shape(witness.kind == Kind::File)?;
                client.handles.try_reserve(1).map_err(|_| rt::NO_MEMORY)?;
                client.handles.push(File {
                    key: u64::MAX,
                    id: witness.id,
                    kind: Kind::File,
                    rights: w::WRITABLE,
                });
            }
            client.cwd = (self.fs.as_ref().unwrap().root_id(), client.rights);
            client.mounted = true;
            w::set(a, 8, client.id);
            return Ok(());
        }
        if session != client.id || !client.mounted {
            return Err(rt::DENIED);
        }
        let needs_date = matches!(
            op,
            w::READ | w::READDIR | w::MKDIR_AT | w::RMDIR | w::UNLINK_AT | w::RENAME_AT | w::SYNC
        ) || matches!(op, w::OPEN | w::OPEN_AT) && flags & w::CREATE != 0;
        if needs_date
            && !(op == w::READ && flags == w::CONTINUE)
            && self.writable
            && self
                .fs
                .as_ref()
                .is_some_and(|fs| fs.atime_policy().is_some())
        {
            self.clock.sample()?;
        }
        if (w::PATH_FRAGMENT..=w::GETCWD).contains(&op) {
            return self.directory_request(client, other, q, a);
        }
        let fs = self.fs.as_mut().ok_or(rt::CLOSED)?;
        match op {
            w::INFO => {
                shape(plain && handle == 0)?;
                let stats = fs.accounting().map_err(error)?;
                let available = stats
                    .available_blocks
                    .checked_sub(self.pending.as_ref().map_or(0, |p| p.reserved))
                    .ok_or(w::CORRUPT)?;
                let p = &mut a[w::PAYLOAD..];
                p[..16].copy_from_slice(&fs.ids().lv);
                p[16..32].copy_from_slice(&fs.ids().fs);
                p[32..36].copy_from_slice(&self.sector.to_le_bytes());
                p[36..40].copy_from_slice(&4096u32.to_le_bytes());
                p[40..48].copy_from_slice(&stats.capacity_blocks.to_le_bytes());
                p[48..56].copy_from_slice(&available.to_le_bytes());
                p[56..72].copy_from_slice(&stats.logical_bytes.to_le_bytes());
                p[72..80].copy_from_slice(&fs.generation().to_le_bytes());
                p[80] = if client.rights & w::FILE_WRITE != 0 {
                    3
                } else {
                    1
                };
                p[81] = if fs.atime_policy().is_some() { 9 } else { 0 };
                p[82] = 1; // Transactions CoW de fichiers.
                w::size(a, 83);
            }
            w::OPEN => {
                shape(
                    handle == 0
                        && offset == 0
                        && total == 0
                        && n > 0
                        && flags & !7 == 0
                        && flags & 3 != 0,
                )?;
                if flags & w::CREATE != 0 && flags & w::WRITABLE == 0
                    || client.rights & w::FILE_WRITE == 0 && flags & w::WRITABLE != 0
                    || client.rights & w::FILE_READ == 0 && flags & w::READABLE != 0
                    || client.rights & w::ADD == 0 && flags & w::CREATE != 0
                {
                    return Err(rt::DENIED);
                }
                if client.handles.len() == 32 {
                    return Err(rt::LIMIT);
                }
                let next = self
                    .next
                    .checked_add(1)
                    .filter(|v| *v < 1u64 << 63)
                    .ok_or(rt::LIMIT)?;
                let path = core::str::from_utf8(&q[w::PAYLOAD..w::PAYLOAD + n])
                    .map_err(|_| rt::BAD_ARGUMENT)?;
                shape(
                    path.starts_with('/')
                        && !path.bytes().any(|b| b < 32 || b == 127)
                        && path[1..].split('/').all(|s| !matches!(s, "" | "." | "..")),
                )?;
                client.handles.try_reserve(1).map_err(|_| rt::NO_MEMORY)?;
                let info = match fs.stat(path) {
                    Ok(info) => info,
                    Err(Error::NotFound) if flags & w::CREATE != 0 => {
                        if self.pending.is_some() {
                            return Err(w::BUSY);
                        }
                        fs.create_at(fs.root_id(), &path[1..], Kind::File)
                            .map_err(error)?
                    }
                    Err(e) => return Err(error(e)),
                };
                shape(info.kind == Kind::File)?;
                self.next = next;
                client.handles.push(File {
                    key: next,
                    id: info.id,
                    kind: info.kind,
                    rights: flags & 3,
                });
                w::set(a, 16, next);
            }
            w::CLOSE if handle == 0 => {
                shape(plain)?;
                if self
                    .pending
                    .as_ref()
                    .is_some_and(|p| client.handle(p.file).is_ok())
                {
                    return Err(w::BUSY);
                }
                if other.is_none_or(|c| c.closed) && !self.temporary.enabled {
                    self.close_volume()?;
                }
            }
            w::READ | w::WRITE | w::SYNC | w::CLOSE => {
                let at = client
                    .handles
                    .iter()
                    .position(|f| f.key == handle)
                    .ok_or(rt::REVOKED)?;
                let file = &client.handles[at];
                shape(file.kind == Kind::File)?;
                match op {
                    w::READ => {
                        shape(offset.checked_add(n as u64).is_some())?;
                        if file.rights & w::READABLE == 0 {
                            return Err(rt::DENIED);
                        }
                        if self.pending.is_some()
                            && fs
                                .atime_policy()
                                .is_some_and(|p| p != novafs::time::Atime::No)
                        {
                            return Err(w::BUSY);
                        }
                        if flags != 0 {
                            shape(
                                (!client.scoped
                                    || (client.copy_source == Some(handle) && flags != w::START))
                                    && matches!(flags, w::START | w::CONTINUE | w::IF_REVISION)
                                    && (1..=w::READ_WINDOW as u64).contains(&total)
                                    && n != 0,
                            )?;
                            if self.pending.is_some() {
                                return Err(w::BUSY);
                            }
                            let total = total as usize;
                            let mut window = if flags != w::CONTINUE {
                                shape(
                                    offset.checked_add(total as u64).is_some()
                                        && n == total.min(w::FRAGMENT),
                                )?;
                                // Pas d’interposition entre comparaison, lecture et publication de
                                // la révision résultant d’une éventuelle mise à jour de la date.
                                if flags == w::IF_REVISION
                                    && fs.stat_id(file.id).map_err(error)?.revision
                                        != w::word(q, w::PAYLOAD)
                                {
                                    return Err(rt::REVOKED);
                                }
                                let bytes =
                                    fs.read_access_id(file.id, offset, total).map_err(error)?;
                                let revision = fs.stat_id(file.id).map_err(error)?.revision;
                                if flags == w::IF_REVISION {
                                    w::set(a, 32, revision);
                                }
                                ReadWindow {
                                    handle,
                                    start: offset,
                                    total,
                                    generation: fs.generation(),
                                    revision,
                                    sent: 0,
                                    bytes,
                                }
                            } else {
                                client.read_window.take().ok_or(rt::REVOKED)?
                            };
                            if window.handle != handle {
                                return Err(rt::REVOKED);
                            }
                            if window.generation != fs.generation() {
                                if fs.stat_id(file.id).map_err(error)?.revision != window.revision {
                                    return Err(rt::REVOKED);
                                }
                                window.generation = fs.generation();
                            }
                            shape(
                                window.total == total
                                    && window.start + window.sent as u64 == offset
                                    && n == (total - window.sent).min(w::FRAGMENT),
                            )?;
                            let count = n.min(window.bytes.len() - window.sent);
                            a[w::PAYLOAD..w::PAYLOAD + count]
                                .copy_from_slice(&window.bytes[window.sent..window.sent + count]);
                            w::size(a, count);
                            window.sent += count;
                            if count == n && window.sent < total {
                                client.read_window = Some(window);
                            }
                            return Ok(());
                        }
                        shape(total == 0)?;
                        let bytes = fs.read_access_id(file.id, offset, n).map_err(error)?;
                        a[w::PAYLOAD..w::PAYLOAD + bytes.len()].copy_from_slice(&bytes);
                        let mut count = bytes.len();
                        if let Some(p) = self
                            .pending
                            .as_ref()
                            .filter(|p| p.file == handle && p.bytes.len() == p.size)
                        {
                            // Le reste de la réponse a été initialisé à zéro, y compris un éventuel trou.
                            let end = p.offset + p.size as u64;
                            count = count.max(end.saturating_sub(offset).min(n as u64) as usize);
                            let start = offset.max(p.offset);
                            let stop = (offset + n as u64).min(end);
                            if start < stop {
                                let dst = w::PAYLOAD + (start - offset) as usize;
                                a[dst..dst + (stop - start) as usize].copy_from_slice(
                                    &p.bytes
                                        [(start - p.offset) as usize..(stop - p.offset) as usize],
                                );
                            }
                        }
                        w::size(a, count);
                    }
                    w::WRITE => {
                        if file.rights & w::WRITABLE == 0 {
                            return Err(rt::DENIED);
                        }
                        shape(
                            n > 0
                                && total <= w::MAX_WRITE as u64
                                && n as u64 <= total
                                && matches!(flags, w::START | w::CONTINUE),
                        )?;
                        if flags == w::START {
                            shape(
                                offset
                                    .checked_add(total)
                                    .is_some_and(|end| end <= i64::MAX as u64),
                            )?;
                            if self.pending.is_some() {
                                return Err(w::BUSY);
                            }
                            let mut bytes = Vec::new();
                            bytes
                                .try_reserve_exact(total as usize)
                                .map_err(|_| rt::NO_MEMORY)?;
                            self.pending = Some(Pending {
                                #[cfg(feature = "transactions-t3")]
                                holder: (client.id, client.scoped, client.private_root),
                                #[cfg(feature = "transactions-t3")]
                                grace: crate::transactions::Limits::default().rounds / 2,
                                file: handle,
                                offset,
                                size: total as usize,
                                reserved: 0,
                                bytes,
                            });
                        }
                        let p = self.pending.as_mut().ok_or(rt::BAD_ARGUMENT)?;
                        shape(
                            p.file == handle
                                && total as usize == p.size
                                && p.offset.checked_add(p.bytes.len() as u64) == Some(offset)
                                && n <= p.size - p.bytes.len(),
                        )?;
                        p.bytes.extend_from_slice(&q[w::PAYLOAD..w::PAYLOAD + n]);
                        // Les vues tmp préparent uniquement leurs propres octets.
                        // Leur réservation disque s'effectue dans la transaction de SYNC.
                        if p.bytes.len() == p.size && client.private_root.is_none() {
                            // Le seul écrivain historique reste à cette génération jusqu'à SYNC ou abandon.
                            // La réservation est évaluée par le moteur, y compris le coût des métadonnées.
                            match fs.prepare_write_id(file.id, p.offset, &p.bytes) {
                                Ok(plan) => {
                                    p.reserved = plan.accounting().transaction_reserved;
                                    plan.cancel();
                                }
                                Err(e) => {
                                    self.pending = None;
                                    return Err(error(e));
                                }
                            }
                        }
                        w::set(a, 32, p.bytes.len() as u64);
                    }
                    w::SYNC => {
                        shape(plain)?;
                        if file.rights & w::WRITABLE == 0 {
                            return Err(rt::DENIED);
                        }
                        if let Some(p) = &self.pending {
                            if p.file != handle || p.bytes.len() != p.size {
                                return Err(w::BUSY);
                            }
                            if rt::config(1) == 28 {
                                rt::exit(rt::CANCELLED)
                            }
                            self.dev.start_probe();
                            fs.prepare_write_id(file.id, p.offset, &p.bytes)
                                .map_err(error)?
                                .commit()
                                .map_err(error)?;
                            self.pending = None;
                        } else {
                            self.dev.flush().map_err(error)?;
                        }
                        w::set(a, 32, fs.generation());
                    }
                    _ => {
                        shape(
                            matches!(flags, 0 | w::DISCARD) && n == 0 && total == 0 && offset == 0,
                        )?;
                        if self.pending.as_ref().is_some_and(|p| p.file == handle) {
                            if flags != w::DISCARD {
                                return Err(w::BUSY);
                            }
                            self.pending = None;
                        }
                        if rt::config(1) == 22 && file.rights & w::WRITABLE != 0 {
                            crate::qualification::stop(b"COUPURE fermeture");
                        }
                        client.handles.swap_remove(at);
                    }
                }
            }
            _ => return Err(w::UNSUPPORTED),
        }
        Ok(())
    }
}
mod cache;
mod cache_store;
mod delegated;
mod namespace;
mod selected;
mod configuration;
mod config_store;
mod journal_store;
mod journal;
mod temporary;
mod tmp_store;
#[cfg(feature = "transactions-t3")]
mod transactions;

use crate::runtime::bulk;
impl Session<'_, '_> {
    /// Deux lots indépendants de huit. Une file pleine n'empêche pas de
    /// sonder l'autre, y compris pendant l'édition sur un canal délégué.
    fn serve_private(&mut self, rx:u64) -> rt::Result<bool> {
        let tmp_busy=self.serve_tmp(rx)?;
        let cache_busy=self.serve_cache(rx)?;
        let config_busy = self.serve_configuration()?;
        let journal_busy = self.serve_journal()?;
        Ok(tmp_busy || cache_busy || config_busy || journal_busy)
    }

    fn read_page(
        &mut self,
        c: &Client,
        port: u64,
        tag: u64,
        q: &Frame,
        a: &mut Frame,
    ) -> rt::Result<()> {
        shape(q[0] == w::VERSION && q[2..8] == [0; 6] && q[48..].iter().all(|b| *b == 0))?;
        if !c.mounted || w::word(q, 8) != c.id || c.scoped {
            return Err(rt::DENIED);
        }
        if let Some(e) = self.failed {
            return Err(e);
        }
        if self.pending.is_some() {
            return Err(w::BUSY);
        }
        let f = c.handle(w::word(q, 16))?;
        if f.kind != Kind::File || f.rights & w::READABLE == 0 {
            return Err(rt::DENIED);
        }
        let offset = w::word(q, 24);
        let len = w::word(q, 32);
        shape((1..=4096).contains(&len) && offset.checked_add(len).is_some())?;
        let fs = self.fs.as_mut().ok_or(rt::CLOSED)?;
        let st = fs.stat_id(f.id).map_err(error)?;
        if st.revision != w::word(q, 40) || offset + len > st.size {
            return Err(rt::REVOKED);
        }
        if self.writable && fs.atime_policy().is_some() {
            self.clock.sample()?;
        }
        let bytes = fs
            .read_access_id(f.id, offset, len as usize)
            .map_err(error)?;
        if bytes.len() as u64 != len {
            return Err(rt::REVOKED);
        }
        let revision = fs.stat_id(f.id).map_err(error)?.revision;
        bulk::put(port, tag, &bytes)?;
        w::set(a, 24, len);
        w::set(a, 32, revision);
        Ok(())
    }
}
pub(crate) fn serve(dev: &IpcDevice<'_>, sector: u32, writable: bool) -> rt::Result<()> {
    #[cfg(feature = "novaauth-lab")]
    if writable && rt::config(1) == 41 {
        return crate::identity_probe::run(dev, sector);
    }
    let mut s = Session {
        dev,
        sector,
        writable,
        fs: None,
        clock: Arc::new(Civil(AtomicI64::new(0))),
        next: 0,
        pending: None,
        failed: None,
        cache: None,
        configuration: configuration::State::default(),
        journal: journal::State::default(),
        #[cfg(feature = "transactions-t3")]
        tx: transactions::Transactions::default(),
        temporary: temporary::Views::new(matches!(rt::config(1), 41 | 42)),
    };
    let cli = matches!(rt::config(1), 41 | 42 | 73 | 74);
    if cli {
        s.require_cli_format(s.temporary.enabled)?;
        if s.temporary.enabled {
            s.mount_volume()?;
        }
    }
    let pid = rt::value(rt::call(rt::PROCESS_ID, 0, 0, 0))?;
    fn probe_owner(key: u64) -> rt::Result<()> {
        #[cfg(feature = "transactions-t3")]
        {
            transactions::live_owner(key).and(Err(rt::WOULD_BLOCK))
        }
        #[cfg(not(feature = "transactions-t3"))]
        rt::receive_for(key, 0).map(|_| ())
    }
    let pair = rt::config(6) != 0;
    let mut clients = [
        Client::new(pid, if writable { w::DIR_ALL } else { w::DIR_RO }),
        Client::new(
            pid | (1 << 63),
            w::DIR_RO,
        ),
    ];
    let ports = [
        (rt::config(4), rt::config(5)),
        (rt::config(6), rt::config(7)),
    ];
    let mut last = [0; 2];
    let mut lane = 0;
    let mut admissions: [delegated::Ports; 2] = Default::default();
    #[cfg(feature = "transactions-t3")]
    let mut foreground: Option<delegated::Foreground> = None;
    loop {
        #[cfg(feature = "transactions-t3")]
        let delegated_active = {
            if let Some(job) = &mut foreground {
                job.advance(&mut s, &clients)?;
                if job.closing && !s.tx.pending() {
                    job.grant.retire(&mut s)?;
                    foreground = None;
                }
            }
            foreground.is_some()
        };
        #[cfg(not(feature = "transactions-t3"))]
        let delegated_active = false;
        #[cfg(feature = "transactions-t3")]
        {
            if s.tx.draining() {
                for client in &mut clients {
                    Pending::expire(&mut s.pending, client);
                }
                if let Some(job) = &mut foreground {
                    job.grant.expire(&mut s.pending)
                }
                s.temporary.expire_staging();
            }
            s.tx.legacy(s.pending.is_some() || s.temporary.any_pending());
        }
        let i = lane;
        if pair {
            lane ^= 1;
        }
        let (client, other) = if i == 0 {
            let [c, peer] = &mut clients;
            (c, pair.then_some(&*peer))
        } else {
            let [peer, c] = &mut clients;
            (c, Some(&*peer))
        };
        let admission = &mut admissions[i];
        if client.closed {
            continue;
        }
        #[cfg(feature = "transactions-t3")]
        s.tx.advance();
        #[cfg(feature = "transactions-t3")]
        let guarded = s.tx.pending();
        #[cfg(not(feature = "transactions-t3"))]
        let guarded = false;
        let tmp_busy = if !guarded {
            s.serve_private(ports[i].0)?
        } else {
            #[cfg(feature = "transactions-t3")]
            {
                s.tx.draining() && s.serve_tmp(ports[i].0)?
            }
            #[cfg(not(feature = "transactions-t3"))]
            {
                false
            }
        };
        let timeout = if tmp_busy || delegated_active {
            0
        } else if pair {
            1
        } else if rt::config(14) != 0 || rt::config(16) != 0 {
            8
        } else {
            15000
        };
        #[cfg(feature = "transactions-t3")]
        let timeout = if s.tx.watching() {
            timeout.min(1)
        } else {
            timeout
        };
        let message = rt::receive_options(ports[i].0, timeout, u32::from(cli));
        let supervised = cfg!(feature = "transactions-t3") && rt::config(8 + i) != 0;
        #[cfg(feature = "transactions-t3")]
        let message = if supervised && (message.is_ok() || matches!(message, Err(rt::WOULD_BLOCK))) {
            match transactions::live_owner(rt::config(8+i)) {
                Ok(()) => message,
                Err(rt::REVOKED) => Err(rt::TIMED_OUT),
                Err(e) => return Err(e),
            }
        } else { message };
        let m = match message {
            Err(rt::WOULD_BLOCK) if tmp_busy || delegated_active => continue,
            Err(rt::TIMED_OUT) if cli && !supervised && (!pair || !cfg!(feature = "transactions-t3")) => continue,
            Err(rt::TIMED_OUT) if pair || supervised => match probe_owner(rt::config(8 + i)) {
                Err(rt::WOULD_BLOCK) => continue,
                Err(rt::DENIED | rt::CLOSED | rt::REVOKED) => {
                    #[cfg(feature="transactions-t3")]
                    let own_stage=s.pending.as_ref().is_some_and(|p|p.owned_by(client));
                    #[cfg(not(feature="transactions-t3"))]
                    let own_stage=true;
                    if own_stage && s.pending
                        .as_ref()
                        .is_some_and(|p| client.handle(p.file).is_ok())
                    {
                        s.pending = None;
                    }
                    rt::value(rt::call(rt::IPC_CLOSE, ports[i].0, 0, 0))?;
                    #[cfg(feature = "transactions-t3")]
                    s.tx.closed(client.id);
                    client.closed = true;
                    *admission = Default::default();
                    client.handles.clear();
                    client.paths = Default::default();
                    if other.is_none_or(|c| c.closed) {
                        if let Some(fs) = s.fs.take() {
                            fs.unmount().map_err(error)?;
                        }
                        return s.dev.close().map_err(error);
                    }
                    continue;
                }
                Ok(_) => continue,
                Err(e) => return Err(e),
            },
            r => r?,
        };
        if s.temporary.enabled && m.kind == 2 {
            continue;
        }
        if cli && m.kind == 3 {
            admission.accept(m);
            continue;
        }
        let mut grant = None;
        let mut a = w::frame(m.payload[1], 0, 0);
        let r = if m.kind != 1 || m.len != 128 || m.tag <= last[i] {
            Err(rt::BAD_ARGUMENT)
        } else {
            last[i] = m.tag;
            #[cfg(feature = "transactions-t3")]
            let extension = (m.payload[1] == crate::tx_wire::OP).then(|| {
                s.transaction(
                    client,
                    other,
                    foreground.as_ref().map(|f| &f.grant),
                    &m.payload,
                    &mut a,
                )
            });
            #[cfg(not(feature = "transactions-t3"))]
            let extension: Option<rt::Result<()>> = None;
            #[cfg(feature = "transactions-t3")]
            let implicit_blocked = s.legacy_reply_blocked(client, &m.payload);
            #[cfg(not(feature = "transactions-t3"))]
            let implicit_blocked = false;
            if let Some(result) = extension {
                result
            } else if (implicit_blocked && m.payload[1] != w::INFO)
                || (delegated_active && !matches!(m.payload[1], w::INFO | w::STAT))
            {
                // Close, atime, delegation and private housekeeping can also publish.
                // A legacy operation is admitted here as a conservative whole-lineage request.
                Err(w::BUSY)
            } else if cli && m.payload[1] == w::DELEGATE {
                delegated::prepare(&s, client, &m.payload, admission).map(|g| grant = Some(g))
            } else if cli && m.payload[1] == w::STAGE {
                selected::stage(&s, client, &m.payload)
            } else if cli && m.payload[1] == w::READ_PAGE {
                client.read_window = None;
                s.read_page(client, ports[i].1, m.tag, &m.payload, &mut a)
            } else if m.payload[1] == w::MOUNT && m.payload[2] == w::MOUNT_PROGRESS {
                dev.report_mount(ports[i].1, m.tag, || {
                    s.dispatch(client, other, &m.payload, &mut a)
                })
            } else {
                s.dispatch(client, other, &m.payload, &mut a)
            }
        };
        if cli
            && r.is_ok()
            && m.payload[1] == w::MOUNT
            && m.payload[2] == w::MOUNT_PROGRESS
            && rt::bulk::features(ports[i].1, rt::SEND)? & rt::IPC_FEATURE_PAGE != 0
        {
            w::set(&mut a, 16, w::PAGE_FEATURE);
            if s.writable && matches!(rt::config(1), 41 | 42) {
                w::set(&mut a, 24, w::COMPOSE_FEATURE);
                w::set(&mut a, 32, w::EDIT_CREDIT as u64);
            }
        }
        if let Err(e) = r {
            if m.payload[1] == w::DELEGATE {
                *admission = Default::default();
            }
            a = w::frame(m.payload[1], 0, 0);
            #[cfg(feature = "transactions-t3")]
            if m.payload[1] == crate::tx_wire::OP {
                a = crate::tx_wire::frame(
                    client.id,
                    m.payload[40..72].try_into().unwrap(),
                    w::word(&m.payload, 16),
                    m.payload[2],
                );
            }
            a[3] = e as u8;
            #[cfg(feature = "nvme-lab")]
            if matches!(rt::config(1), 1000..=1002) && matches!(e, w::IO | w::UNCERTAIN)
                && let Some(cause) = s.dev.take_cqe()
            {
                const AT: usize = w::PAYLOAD;
                a[AT..AT + crate::nvme_diagnostic::LEN].copy_from_slice(&cause.encode());
                cause.report(crate::nvme_diagnostic::Layer::Files, a[3]);
            }
            if matches!(e, w::UNCERTAIN | w::IO | w::CORRUPT) {
                s.failed = Some(e);
            }
        }
        let done = r.is_ok() && m.payload[1] == w::CLOSE && w::word(&m.payload, 16) == 0;
        if done {
            if !s.temporary.enabled {
                rt::value(rt::call(rt::IPC_CLOSE, ports[i].0, 0, 0))?;
            }
            #[cfg(feature = "transactions-t3")]
            s.tx.closed(client.id);
            client.closed = true;
            client.handles.clear();
            client.paths = Default::default();
        }
        #[cfg(feature = "transactions-t3")]
        let async_reply = m.payload[1] == crate::tx_wire::OP
            || guarded
            || delegated_active
            || client.tx_negotiated;
        #[cfg(not(feature = "transactions-t3"))]
        let async_reply = false;
        let sent = if async_reply {
            rt::send_frame(ports[i].1, m.tag, &a, 0, false)
        } else {
            rt::send(ports[i].1, m.tag, &a)
        };
        if let Err(e) = sent {
            if async_reply
                && matches!(
                    e,
                    rt::WOULD_BLOCK | rt::TIMED_OUT | rt::CLOSED | rt::REVOKED | rt::DENIED
                )
            {
                // A lost reply cannot resurrect a closed client or orphan a new delegate.
                grant = None;
            } else if !pair
                || !matches!(
                    rt::receive_for(rt::config(8 + i), 0),
                    Err(rt::DENIED | rt::CLOSED | rt::REVOKED)
                )
            {
                return Err(e);
            }
        }
        #[cfg(feature = "transactions-t3")]
        if let Some(g) = grant {
            foreground = Some(delegated::Foreground::new(i, g));
        }
        #[cfg(not(feature = "transactions-t3"))]
        if let Some(mut g) = grant {
            let result = g.serve(&mut s, client);
            let cleanup = g.retire(&mut s);
            result?;
            cleanup?;
        }
        if done && other.is_none_or(|c| c.closed) {
            if s.temporary.enabled {
                s.finish_tmp(ports[i].0)?;
            }
            return Ok(());
        }
    }
}

#[cfg(feature = "installation")]
fn identifiants_installation() -> rt::Result<novafs::Ids> {
    let mut lv = [0; 16];
    lv[..8].copy_from_slice(&rt::config(2).to_le_bytes());
    lv[8..].copy_from_slice(&rt::config(3).to_le_bytes());
    if lv == [0; 16] {
        return Err(rt::BAD_ARGUMENT);
    }
    let mut fs_id = lv;
    fs_id[15] ^= 1;
    Ok(novafs::Ids { fs: fs_id, lv })
}

#[cfg(feature = "installation")]
pub(crate) fn classer(dev: &IpcDevice<'_>) -> rt::Result<()> {
    let ids = identifiants_installation()?;
    let inspecter = || -> novafs::Result<bool> {
        let fs = Engine::mount_current(dev, ids, Mode::ReadOnly)?;
        fs.verify()?;
        if fs.atime_policy() != Some(novafs::time::Atime::Relative) {
            return Ok(false);
        }
        match fs.read("/systeme", 0, 64) {
            Ok(contenu) => Ok(contenu == b"NovaOS\n"),
            Err(novafs::Error::NotFound | novafs::Error::IsDirectory) => Ok(false),
            Err(e) => Err(e),
        }
    };
    let msg: &[u8] = match inspecter() {
        Ok(true) => b"DISQUE installation existante",
        Ok(false) => b"DISQUE non vierge origine indeterminee",
        Err(novafs::Error::Corrupt(_)) => b"DISQUE metadonnees incoherentes",
        Err(_) => b"DISQUE indetermine lecture P9",
    };
    rt::value(rt::call(
        rt::DEBUG_WRITE,
        msg.as_ptr() as u64,
        msg.len() as u64,
        0,
    ))?;
    Ok(())
}

#[cfg(feature = "installation")]
pub(crate) fn initialiser(dev: &IpcDevice<'_>) -> rt::Result<()> {
    use novafs::time::Atime;
    let ids = identifiants_installation()?;
    let clock = Arc::new(Civil(AtomicI64::new(0)));
    let utc = clock.sample()?;
    let mut fs = Engine::format_p9(dev, ids, Atime::Relative, Some(clock)).map_err(error)?;
    let contenu = b"NovaOS\n";
    let script = include_bytes!("verification.nsh");
    if fs.times("/").map_err(error)?.btime != utc {
        return Err(w::CORRUPT);
    }
    fs.create("/systeme").map_err(error)?;
    fs.write("/systeme", 0, contenu).map_err(error)?;
    fs.create("/verification.nsh").map_err(error)?;
    fs.write("/verification.nsh", 0, script).map_err(error)?;
    let mut disk = fs.unmount().map_err(error)?;
    disk.flush().map_err(error)?;
    let fs = Engine::mount_current(disk, ids, Mode::ReadOnly).map_err(error)?;
    fs.verify().map_err(error)?;
    if fs.atime_policy() != Some(Atime::Relative)
        || fs.read("/systeme", 0, 64).map_err(error)? != contenu
        || fs
            .read("/verification.nsh", 0, script.len() + 1)
            .map_err(error)?
            != script
        || fs.times("/systeme").map_err(error)?.btime != utc
    {
        return Err(w::CORRUPT);
    }
    fs.unmount().map_err(error)?;
    Ok(())
}
