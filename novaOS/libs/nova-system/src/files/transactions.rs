// SPDX-License-Identifier: MIT
use super::*;
use crate::file_client::transactions::Channel;
impl Session {
    /// Open the original mounted-session capability pair. The server decides available extensions.
    pub fn mount(requests: Endpoint, replies: Endpoint) -> Result<Self> {
        let mut session = Self::delegated(requests, replies);
        session.client.mount().map_err(Error)?;
        Ok(session)
    }
    /// Experimental T3. Negotiation on delegated or unsupported endpoints is refused.
    pub fn transactions(&mut self) -> Result<Transactions<'_>> {
        let channel = self.transaction_channel()?;
        Ok(Transactions {
            client: &mut self.client,
            channel,
        })
    }
    fn transaction_channel(&mut self) -> Result<Channel> {
        if let Some(channel) = self.channel {
            return Ok(channel);
        }
        let channel = Channel::negotiate(&mut self.client).map_err(Error)?;
        self.channel = Some(channel);
        Ok(channel)
    }
    /// The session owns the endpoint pair. Close these independent keys explicitly.
    pub fn transaction_file(&mut self, path: &[u8], rights: u8) -> Result<TransactionHandle> {
        let epoch = self.transaction_channel()?.epoch;
        self.client
            .open(path, rights)
            .map(|key| TransactionHandle {
                epoch,
                session: self.client.session,
                key,
                directory: false,
            })
            .map_err(Error)
    }
    pub fn transaction_directory(
        &mut self,
        base: u64,
        path: &[u8],
        rights: u8,
    ) -> Result<TransactionHandle> {
        let epoch = self.transaction_channel()?.epoch;
        self.client
            .directory(base, path, rights)
            .map(|key| TransactionHandle {
                epoch,
                session: self.client.session,
                key,
                directory: true,
            })
            .map_err(Error)
    }
    pub fn close_transaction_handle(&mut self, h: &TransactionHandle) -> Result<()> {
        if self.transaction_channel()?.epoch != h.epoch || self.client.session != h.session {
            return Err(Error(crate::abi::DENIED));
        }
        self.client
            .simple(
                if h.directory {
                    protocol::DIR_CLOSE
                } else {
                    protocol::CLOSE
                },
                h.key,
            )
            .map(|_| ())
            .map_err(Error)
    }
}
pub use crate::file_client::transactions::{Ticket, wire as transaction_wire};
pub struct TransactionHandle {
    epoch: [u8; 32],
    session: u64,
    key: u64,
    directory: bool,
}
impl TransactionHandle {
    /// Session-local key for the versioned directory operations.
    pub fn key(&self) -> u64 {
        self.key
    }
}
pub struct Transactions<'a> {
    client: &'a mut Client,
    channel: crate::file_client::transactions::Channel,
}
impl Transactions<'_> {
    pub fn id_new(&mut self) -> Result<Ticket> {
        self.channel.id_new(self.client).map_err(Error)
    }
    pub fn call(
        &mut self,
        id: &Ticket,
        op: u8,
        first: u64,
        second: u64,
        body: &[u8],
    ) -> Result<[u8; 128]> {
        if id.epoch != self.channel.epoch {
            return Err(Error(transaction_wire::HISTORY.into()));
        }
        self.channel
            .call(self.client, id.id, op, first, second, body)
            .map_err(Error)
    }
    pub fn begin(&mut self, id: &Ticket) -> Result<()> {
        self.call(id, transaction_wire::BEGIN, 0, 0, &[])
            .map(|_| ())
    }
    pub fn declare(&mut self, id: &Ticket, h: &TransactionHandle, exclusive: bool) -> Result<()> {
        if h.epoch != self.channel.epoch || h.session != self.client.session {
            return Err(Error(crate::abi::DENIED));
        }
        let flags = u64::from(exclusive) | (u64::from(h.directory) << 1);
        self.call(id, transaction_wire::DECLARE, h.key, flags, &[])
            .map(|_| ())
    }
    pub fn reserve(&mut self, id: &Ticket) -> Result<u64> {
        self.call(id, transaction_wire::RESERVE, 0, 0, &[])
            .map(|r| transaction_wire::word(&r, 24))
    }
    pub fn write(
        &mut self,
        id: &Ticket,
        seq: u64,
        h: &TransactionHandle,
        offset: u64,
        data: &[u8],
    ) -> Result<()> {
        if h.epoch != self.channel.epoch || h.session != self.client.session || h.directory {
            return Err(Error(crate::abi::DENIED));
        }
        if data.len() > transaction_wire::DATA {
            return Err(Error(crate::abi::LIMIT));
        }
        let mut body = [0; transaction_wire::CAPACITY];
        body[..8].copy_from_slice(&offset.to_le_bytes());
        body[8..8 + data.len()].copy_from_slice(data);
        self.call(
            id,
            transaction_wire::WRITE,
            seq,
            h.key,
            &body[..8 + data.len()],
        )
        .map(|_| ())
    }
    pub fn read(
        &mut self,
        id: &Ticket,
        seq: u64,
        h: &TransactionHandle,
        offset: u64,
        out: &mut [u8],
    ) -> Result<usize> {
        if h.epoch != self.channel.epoch || h.session != self.client.session || h.directory {
            return Err(Error(crate::abi::DENIED));
        }
        if out.len() > transaction_wire::CAPACITY {
            return Err(Error(crate::abi::LIMIT));
        }
        let mut body = [0; 9];
        body[..8].copy_from_slice(&offset.to_le_bytes());
        body[8] = out.len() as u8;
        let r = self.call(id, transaction_wire::READ, seq, h.key, &body)?;
        let data = transaction_wire::body(&r)
            .filter(|v| v.len() <= out.len())
            .ok_or(Error(crate::abi::BAD_ARGUMENT))?;
        out[..data.len()].copy_from_slice(data);
        Ok(data.len())
    }
    pub fn prepare(&mut self, id: &Ticket) -> Result<()> {
        self.call(id, transaction_wire::PREPARE, 0, 0, &[])
            .map(|_| ())
    }
    pub fn commit(&mut self, id: &Ticket) -> Result<[u8; 128]> {
        self.call(id, transaction_wire::COMMIT, 0, 0, &[])
    }
    pub fn abort(&mut self, id: &Ticket) -> Result<[u8; 128]> {
        self.call(id, transaction_wire::ABORT, 0, 0, &[])
    }
    pub fn acknowledge(&mut self, id: &Ticket, receipt: &[u8]) -> Result<()> {
        self.call(id, transaction_wire::ACK, 0, 0, receipt)
            .map(|_| ())
    }
    pub fn reconcile(&mut self, id: &Ticket) -> Result<[u8; 128]> {
        self.channel
            .reconcile(self.client, id)
            .map(|(_, r)| r)
            .map_err(Error)
    }
    pub fn query(&mut self, id: &Ticket) -> Result<[u8; 128]> {
        self.channel.query(self.client, id).map_err(Error)
    }
}
