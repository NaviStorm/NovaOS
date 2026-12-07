// SPDX-License-Identifier: MPL-2.0
//! Un plan privé conserve l'ordre physique de publication. Les octets et
//! l'index grandissent à la demande, sans réservation proportionnelle au volume.
use crate::{Block, Error, Result};
use alloc::vec::Vec;
use zeroize::Zeroizing;

struct Page {
    block: u64,
    data: bool,
    // Une allocation faillible d'un seul bloc, effacée y compris à l'abandon.
    storage: Vec<Zeroizing<Block>>,
}

#[derive(Default)]
pub(super) struct Staging {
    pages: Vec<Page>,
    data_pages: usize,
}

impl Staging {
    pub fn len(&self) -> usize {
        self.pages.len()
    }
    pub fn is_empty(&self) -> bool {
        self.pages.is_empty()
    }
    pub fn data_pages(&self) -> usize {
        self.data_pages
    }
    fn position(&self, block: u64) -> core::result::Result<usize, usize> {
        self.pages.binary_search_by_key(&block, |p| p.block)
    }
    pub fn get(&self, block: u64) -> Option<&Block> {
        self.position(block)
            .ok()
            .map(|i| &*self.pages[i].storage[0])
    }
    pub fn insert(&mut self, block: u64, bytes: &Block, data: bool) -> Result<()> {
        let index = match self.position(block) {
            Ok(i) => {
                let page = &mut self.pages[i];
                if page.data != data {
                    return Err(Error::Corrupt("type de page privée"));
                }
                page.storage[0].copy_from_slice(bytes);
                return Ok(());
            }
            Err(i) => i,
        };
        self.pages.try_reserve(1).map_err(|_| Error::NoMemory)?;
        let mut storage = Vec::new();
        storage.try_reserve_exact(1).map_err(|_| Error::NoMemory)?;
        storage.push(Zeroizing::new(*bytes));
        self.pages.insert(
            index,
            Page {
                block,
                data,
                storage,
            },
        );
        self.data_pages += usize::from(data);
        Ok(())
    }
    pub fn remove(&mut self, block: u64) -> bool {
        if let Ok(i) = self.position(block) {
            self.data_pages -= usize::from(self.pages.remove(i).data);
            true
        } else {
            false
        }
    }
    pub fn write_to<D: crate::Device>(&self, dev: &mut D) -> Result<()> {
        let limit = dev.group_pages().min(self.len());
        let mut group = Vec::new();
        if self.len() < 16 || limit < 2 || group.try_reserve_exact(limit).is_err() {
            for (block, page) in self.ordered() {
                dev.write(block, page)?;
            }
        } else {
            for chunk in self.pages.chunks(limit) {
                group.clear();
                group.extend(chunk.iter().map(|p| (p.block, &*p.storage[0])));
                dev.write_group(&group)?;
            }
        }
        Ok(())
    }
    pub fn ordered(&self) -> impl Iterator<Item = (u64, &Block)> {
        self.pages.iter().map(|p| (p.block, &*p.storage[0]))
    }
}
