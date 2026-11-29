// SPDX-License-Identifier: MPL-2.0
use super::*;
use crate::{BLOCK_BYTES, Block, codec::data_hash};
use zeroize::Zeroizing;

/// Read the immutable source with the same reference, checksum and tail checks
/// as a scalar read. A hole contributes only zeros. The device sees LBAs only.
impl<D: Device> Engine<D> {
    pub fn verified_file(
        &self,
        id: u64,
        revision: u64,
        limit: usize,
    ) -> Result<Zeroizing<Vec<u8>>> {
        self.verified_file_reserved(id, revision, limit, 0)
    }

    fn verified_file_reserved(
        &self,
        id: u64,
        revision: u64,
        limit: usize,
        capacity: usize,
    ) -> Result<Zeroizing<Vec<u8>>> {
        self.checked_access(|| {
            let file = by_id(self, id)?.stat;
            if file.kind != Kind::File {
                return Err(Error::IsDirectory);
            }
            if file.revision != revision {
                return Err(Error::Busy);
            }
            let size = usize::try_from(file.size).map_err(|_| Error::NoMemory)?;
            if size > limit {
                return Err(Error::Limit("crédit de lecture privée"));
            }
            let count = size.div_ceil(BLOCK_BYTES);
            let rounded = count.checked_mul(BLOCK_BYTES).ok_or(Error::NoMemory)?;
            let mut bytes = Zeroizing::new(Vec::new());
            bytes
                .try_reserve_exact(rounded.max(capacity))
                .map_err(|_| Error::NoMemory)?;
            bytes.resize(rounded, 0);
            let pages = bytes.as_chunks_mut::<BLOCK_BYTES>().0;
            let window = self.backing().group_pages().max(1).min(count);
            let mut refs = Vec::new();
            let mut blocks = Vec::new();
            refs.try_reserve_exact(window)
                .map_err(|_| Error::NoMemory)?;
            blocks
                .try_reserve_exact(window)
                .map_err(|_| Error::NoMemory)?;
            let mut end = 0;
            let mut start = 0;
            while let Some((first, run)) = data::first_extent(self, id, end)? {
                if first < end || run.end(first)? > count as u64 {
                    return Err(Error::Corrupt("extent hors du fichier"));
                }
                if first != end {
                    self.read_references(&refs, &blocks, &mut pages[start..start + refs.len()])?;
                    refs.clear();
                    blocks.clear();
                }
                end = run.end(first)?;
                for i in 0..run.hashes.len() {
                    if refs.is_empty() {
                        start = first as usize + i;
                    }
                    let r = run.reference(i);
                    blocks.push(r.block);
                    refs.push(r);
                    if refs.len() == window {
                        self.read_references(
                            &refs,
                            &blocks,
                            &mut pages[start..start + refs.len()],
                        )?;
                        refs.clear();
                        blocks.clear();
                    }
                }
            }
            self.read_references(&refs, &blocks, &mut pages[start..start + refs.len()])?;
            if bytes[size..].iter().any(|&b| b != 0) {
                return Err(Error::Corrupt("suffixe non nul"));
            }
            bytes.truncate(size);
            Ok(bytes)
        })
    }

    pub(super) fn read_references(&self, refs: &[Ref], blocks: &[u64], pages: &mut [Block]) -> Result<()> {
        if refs.is_empty() {
            return Ok(());
        }
        self.backing().read_group(blocks, pages)?;
        for (r, page) in refs.iter().zip(pages) {
            if data_hash(self.ids(), r.block, r.birth, page) != r.hash {
                return Err(Error::Corrupt("somme du bloc de données"));
            }
        }
        Ok(())
    }

    /// Publish the complete edited text under one previously absent name.
    /// The caller owns the source/parent capabilities and revalidates their
    /// scope. All tree changes, including a due source atime, share one plan.
    pub fn publish_text_copy(
        &mut self,
        parent: u64,
        leaf: &str,
        source: Stat,
        edit: core::ops::Range<usize>,
        insert: &[u8],
        limit: usize,
    ) -> Result<Ref> {
        if !valid_name(leaf) || edit.start > edit.end || edit.end as u64 > source.size {
            return Err(Error::Invalid("plage de composition"));
        }
        if get(self, Family::Names, &name_key(parent, leaf))?.is_some() {
            return Err(Error::Exists);
        }
        let len = usize::try_from(source.size).map_err(|_| Error::NoMemory)?;
        let final_len = (len - edit.len())
            .checked_add(insert.len())
            .ok_or(Error::NoMemory)?;
        if final_len > limit {
            return Err(Error::Limit("crédit de publication"));
        }
        let mut bytes =
            self.verified_file_reserved(source.id, source.revision, limit, final_len)?;
        if bytes.len() != len {
            return Err(Error::Busy);
        }
        // Preserve the bytes on either side of the edit within the same private buffer.
        if final_len > len {
            bytes.resize(final_len, 0);
        }
        bytes.copy_within(edit.end..len, edit.start + insert.len());
        bytes[edit.start..edit.start + insert.len()].copy_from_slice(insert);
        use zeroize::Zeroize;
        bytes[final_len..].zeroize();
        bytes.truncate(final_len);
        let text = core::str::from_utf8(&bytes).map_err(|_| Error::Invalid("UTF-8"))?;
        if text
            .match_indices('\r')
            .any(|(i, _)| !text[i..].starts_with("\r\n"))
            || text
                .chars()
                .any(|c| c.is_control() && !matches!(c, '\t' | '\r' | '\n'))
        {
            return Err(Error::Invalid("contrôle dans le texte"));
        }
        let (plan, ()) = self.prepare_limited(false, self.ordinary_floor(), usize::MAX, |tx| {
            let entry = stage_create(tx, parent, leaf, Kind::File)?;
            for (i, part) in bytes.chunks(MAX_IO).enumerate() {
                let at = (i * MAX_IO) as u64;
                data::stage_write(tx, at, part, data::write_end(at, part)?, |v| {
                    by_id(v, entry.id)
                })?;
            }
            if len != 0
                && let Some(policy) = tx.manifest().atime
            {
                let mut obj = by_id(tx, source.id)?;
                if policy.update(obj.times, tx.now) {
                    obj.times.atime = tx.now;
                    obj.stat.revision = generation(tx)?;
                    save_object(tx, &obj)?;
                }
            }
            Ok(())
        })?;
        self.publish(plan)?;
        Ok(self.receipt())
    }
}
