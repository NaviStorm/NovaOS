// SPDX-License-Identifier: MIT
use super::*;

// Resolve from engine object identity. Channel-local handles are looked up before entry here.
struct Object {
    path: String,
    chain: Vec<u64>,
}
fn resolve<D: Device>(fs: &Engine<D>, cap: Cap) -> Result<(String, Vec<u64>)> {
    let stat = fs.stat_id(cap.id).map_err(engine_error)?;
    if (stat.kind == Kind::Directory) != cap.directory {
        return Err(w::DENIED);
    }
    let mut id = cap.id;
    let mut names = Vec::new();
    let mut ids = Vec::new();
    loop {
        if ids.contains(&id) || ids.len() > Engine::<D>::MAX_DIRECTORY_DEPTH {
            return Err(21);
        }
        ids.try_reserve(1).map_err(|_| 13u8)?;
        ids.push(id);
        if id == fs.root_id() {
            break;
        }
        let (parent, name) = fs.parent_name(id).map_err(engine_error)?;
        valid_name(name.as_bytes())?;
        names.try_reserve(1).map_err(|_| 13u8)?;
        names.push(name);
        id = parent;
    }
    let mut path = String::new();
    let len = names
        .iter()
        .try_fold(0usize, |n, s| n.checked_add(s.len() + 1))
        .ok_or(w::LIMIT)?;
    path.try_reserve_exact(len.max(1)).map_err(|_| 13u8)?;
    if names.is_empty() {
        path.push('/')
    }
    for n in names.iter().rev() {
        path.push('/');
        path.push_str(n)
    }
    Ok((path, ids))
}
fn valid_name(b: &[u8]) -> Result<&str> {
    let s = core::str::from_utf8(b).map_err(|_| w::INVALID)?;
    if s.is_empty()
        || s == "."
        || s == ".."
        || s.len() > 255
        || b.iter().any(|&v| v < 32 || v == 127 || v == b'/')
    {
        Err(w::INVALID)
    } else {
        Ok(s)
    }
}
fn child(mut path: String, leaf: &[u8]) -> Result<String> {
    let s = valid_name(leaf)?;
    path.try_reserve(s.len() + 1).map_err(|_| 13u8)?;
    if path != "/" {
        path.push('/')
    }
    path.push_str(s);
    Ok(path)
}
pub(super) struct Claim {
    pub key: u64,
    pub cap: Cap,
    chain: Vec<u64>,
    flags: u8,
}
impl Claim {
    pub fn new<D: Device>(fs: &Engine<D>, key: u64, cap: Cap, flags: u8) -> Result<Self> {
        let tree = flags & w::SUBTREE != 0;
        let x = flags & w::EXCLUSIVE != 0;
        if tree != cap.directory {
            return Err(w::INVALID);
        }
        if cap.directory {
            if cap.rights & 1 == 0
                || (x && cap.rights & (8 | 16 | 32 | 64) == 0)
                || (!x && cap.rights & (2 | 4) == 0)
            {
                return Err(w::DENIED);
            }
        } else if cap.rights & (if x { 2 } else { 1 }) == 0 {
            return Err(w::DENIED);
        }
        Ok(Self {
            key,
            cap,
            chain: resolve(fs, cap)?.1,
            flags,
        })
    }
    pub fn same(&self, c: &Self) -> bool {
        self.key == c.key && self.cap == c.cap && self.flags == c.flags
    }
    pub fn conflicts(&self, c: &Self) -> bool {
        (self.flags | c.flags) & w::EXCLUSIVE != 0
            && (self.cap.id == c.cap.id
                || self.flags & w::SUBTREE != 0 && c.chain.contains(&self.cap.id)
                || c.flags & w::SUBTREE != 0 && self.chain.contains(&c.cap.id))
    }
    fn covers(&self, chain: &[u64], x: bool) -> bool {
        (!x || self.flags & w::EXCLUSIVE != 0)
            && (chain.first() == Some(&self.cap.id)
                || self.flags & w::SUBTREE != 0 && chain.contains(&self.cap.id))
    }
}
pub(super) struct Action {
    pub request: Zeroizing<w::Frame>,
    pub answer: Zeroizing<Vec<u8>>,
    first: (u64, Cap),
    second: Option<(u64, Cap)>,
    path: String,
    dest: String,
}
impl Action {
    pub fn authorized(&self, cap: &impl Fn(u64) -> Option<Cap>) -> bool {
        cap(self.first.0) == Some(self.first.1)
            && self.second.is_none_or(|(k, h)| cap(k) == Some(h))
    }
    pub fn new<D: Device>(
        fs: &Engine<D>,
        q: &w::Frame,
        key: u64,
        body: &[u8],
        cap: &impl Fn(u64) -> Option<Cap>,
        claims: &[Claim],
    ) -> Result<Self> {
        let checked = |key: u64, dir: bool, rights: u8| -> Result<(Cap, Object)> {
            let h = cap(key).ok_or(w::DENIED)?;
            if h.directory != dir || h.rights & rights != rights {
                return Err(w::DENIED);
            }
            let (path, chain) = resolve(fs, h)?;
            Ok((h, Object { path, chain }))
        };
        let op = q[2];
        let dir = !matches!(op, w::READ | w::WRITE | w::WRITE_FROM);
        let rights = match op {
            w::READ => 1,
            w::WRITE | w::WRITE_FROM => 2,
            w::CREATE => 1 | 8 | 64,
            w::MKDIR => 1 | 8,
            w::REMOVE_FILE | w::REMOVE_DIR => 1 | 16,
            w::RENAME_FREE => 1 | 16 | 32,
            _ => return Err(w::INVALID),
        };
        let (first, obj) = checked(key, dir, rights)?;
        if !claims.iter().any(|c| c.covers(&obj.chain, op != w::READ)) {
            return Err(w::REPLAN);
        }
        let mut a = Self {
            request: Zeroizing::new(*q),
            answer: Zeroizing::new(Vec::new()),
            first: (key, first),
            second: None,
            path: obj.path,
            dest: String::new(),
        };
        match op {
            w::WRITE_FROM if body.len() == 32 => {
                let second = u64::from_le_bytes(body[..8].try_into().unwrap());
                let (src, source) = checked(second, false, 1)?;
                if src.id == first.id {
                    return Err(w::INVALID);
                }
                if !claims.iter().any(|c| c.covers(&source.chain, false)) {
                    return Err(w::REPLAN);
                }
                a.second = Some((second, src));
                a.dest = source.path;
            }
            w::READ if body.len() == 9 && usize::from(body[8]) <= w::CAPACITY => (),
            w::WRITE if body.len() > 8 => (),
            w::CREATE | w::MKDIR | w::REMOVE_FILE | w::REMOVE_DIR => a.path = child(a.path, body)?,
            w::RENAME_FREE if body.len() > 9 => {
                let second = u64::from_le_bytes(body[..8].try_into().unwrap());
                let split = 9 + usize::from(body[8]);
                if split >= body.len() {
                    return Err(w::INVALID);
                }
                let (to, dest) = checked(second, true, 1 | 8 | 32)?;
                if !claims.iter().any(|c| c.covers(&dest.chain, true)) {
                    return Err(w::REPLAN);
                }
                a.second = Some((second, to));
                a.path = child(a.path, &body[9..split])?;
                a.dest = child(dest.path, &body[split..])?;
            }
            _ => return Err(w::INVALID),
        }
        Ok(a)
    }
    pub fn source<D: Device>(&self, writer: &BatchWriter<D>) -> Result<Option<BatchObject>> {
        if self.request[2] != w::WRITE_FROM {
            return Ok(None);
        }
        let (_, src) = self.second.ok_or(w::DENIED)?;
        let object = writer.object(&self.dest).map_err(engine_error)?;
        if object.stat().id != src.id {
            return Err(w::DENIED);
        }
        Ok(Some(object))
    }
    pub fn object<D: Device>(&self, w: &BatchWriter<D>) -> Result<Option<BatchObject>> {
        if self.first.1.directory {
            return Ok(None);
        }
        let o = w.object(&self.path).map_err(engine_error)?;
        if o.stat().id != self.first.1.id {
            return Err(w::DENIED);
        }
        Ok(Some(o))
    }
    // The path spelling of an authorised directory must still refer to the same
    // object in the private view. Replan when a preceding operation moved or
    // removed an ancestor, even if its name was subsequently recreated.
    pub fn check_removal<D: Device>(
        &self,
        fs: &Engine<D>,
        pinned: &impl Fn(u64) -> bool,
    ) -> Result<()> {
        if matches!(self.request[2], w::REMOVE_FILE | w::REMOVE_DIR)
            && pinned(fs.stat(&self.path).map_err(engine_error)?.id)
        {
            // The pin owner may need legacy CLOSE, which cannot run behind our
            // exclusive set. Drop this attempt before returning to the client.
            return Err(w::REPLAN);
        }
        Ok(())
    }
    pub fn parent_moved_by(&self, old: &Self) -> bool {
        if matches!(self.request[2], w::REMOVE_FILE | w::REMOVE_DIR)
            && matches!(
                old.request[2],
                w::CREATE | w::MKDIR | w::RENAME_FREE | w::REMOVE_FILE | w::REMOVE_DIR
            )
        {
            return true;
        }
        if !self.first.1.directory || !matches!(old.request[2], w::RENAME_FREE | w::REMOVE_DIR) {
            return false;
        }
        [&self.path, &self.dest].iter().any(|p| {
            p.strip_prefix(&old.path)
                .is_some_and(|rest| rest.starts_with('/'))
                || !old.dest.is_empty()
                    && p.strip_prefix(&old.dest)
                        .is_some_and(|rest| rest.starts_with('/'))
        })
    }
    pub fn op<'a>(
        &'a self,
        obj: Option<&'a BatchObject>,
        source: Option<&'a BatchObject>,
    ) -> Result<BatchOp<'a>> {
        let body = w::body(&self.request).ok_or(w::INVALID)?;
        Ok(match self.request[2] {
            w::WRITE_FROM => BatchOp::CopyFrom {
                target: BatchTarget::Object(obj.ok_or(w::DENIED)?),
                source: BatchTarget::Object(source.ok_or(w::DENIED)?),
                source_at: u64::from_le_bytes(body[8..16].try_into().unwrap()),
                dest_at: u64::from_le_bytes(body[16..24].try_into().unwrap()),
                length: u64::from_le_bytes(body[24..32].try_into().unwrap()),
            },
            w::READ | w::WRITE => {
                let offset = u64::from_le_bytes(body[..8].try_into().unwrap());
                let target = BatchTarget::Object(obj.ok_or(w::DENIED)?);
                if self.request[2] == w::READ {
                    BatchOp::Inspect {
                        target,
                        offset,
                        limit: usize::from(body[8]),
                    }
                } else {
                    BatchOp::Write {
                        target,
                        offset,
                        bytes: &body[8..],
                    }
                }
            }
            w::CREATE | w::MKDIR => BatchOp::Create {
                path: &self.path,
                kind: if self.request[2] == w::MKDIR {
                    Kind::Directory
                } else {
                    Kind::File
                },
            },
            w::REMOVE_FILE | w::REMOVE_DIR => BatchOp::Remove {
                path: &self.path,
                kind: if self.request[2] == w::REMOVE_DIR {
                    Kind::Directory
                } else {
                    Kind::File
                },
            },
            w::RENAME_FREE => BatchOp::Rename {
                from: &self.path,
                to: &self.dest,
            },
            _ => return Err(w::INVALID),
        })
    }
}
