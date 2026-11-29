// SPDX-License-Identifier: MPL-2.0
//! Transactions P9 expérimentales du moteur. Aucun identifiant n'est un jeton IPC.
use super::*;
use crate::engine::Plan;
use crate::time::Times;
use crate::{Ref, ReservationCost, sync::Arc};
use zeroize::Zeroizing;

/// Une incarnation locale de l'écrivain. Le backend garantit son exclusivité.
/// La référence mutable interdit toute modification externe du montage pendant ce bail.
pub struct BatchWriter<'a, D> {
    engine: &'a mut Engine<D>,
    incarnation: Arc<()>,
}

/// Précondition de tête entière. Inutilisable sur un autre montage ou une copie.
#[derive(Clone)]
pub struct BatchBase {
    incarnation: Arc<()>,
    head: Ref,
}

impl BatchBase {
    pub fn receipt(&self) -> Ref {
        self.head
    }

    fn same(&self, other: &Self) -> bool {
        self.head == other.head && Arc::ptr_eq(&self.incarnation, &other.incarnation)
    }
}

/// Identité canonique observée avant le lot, liée à son écrivain et à sa tête.
pub struct BatchObject {
    base: BatchBase,
    stat: Stat,
    times: Times,
}

impl BatchObject {
    pub fn stat(&self) -> Stat {
        self.stat
    }

    pub fn times(&self) -> Times {
        self.times
    }
}

#[derive(Clone, Copy)]
pub enum BatchTarget<'a> {
    Path(&'a str),
    Object(&'a BatchObject),
}

impl BatchTarget<'_> {
    fn resolve(self, view: &impl View, base: &BatchBase) -> Result<Object> {
        match self {
            Self::Path(path) => resolve(view, &components(path)?),
            Self::Object(obj) if obj.base.same(base) => by_id(view, obj.stat.id),
            Self::Object(_) => Err(Error::Invalid("handle étranger ou périmé")),
        }
    }
}

/// Toutes les préconditions portent sur la vue initiale, avant le premier effet privé.
pub enum BatchCondition<'a> {
    Absent(&'a str),
    Entry(&'a str, &'a BatchObject),
}

pub enum BatchOp<'a> {
    Create {
        path: &'a str,
        kind: Kind,
    },
    Write {
        target: BatchTarget<'a>,
        offset: u64,
        bytes: &'a [u8],
    },
    Rename {
        from: &'a str,
        to: &'a str,
    },
    Remove {
        path: &'a str,
        kind: Kind,
    },
    /// Inspection sans atime. Les octets sont provisoires avant confirmation.
    Inspect {
        target: BatchTarget<'a>,
        offset: u64,
        limit: usize,
    },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BatchState {
    Prepared,
    Committed(Ref),
    Aborted,
    Conflict,
    Indeterminate,
}

/// Le lot possède ses pages privées. Les adresses candidates ne confèrent
/// aucun droit d'E/S avant la comparaison finale sous l'écrivain exclusif.
#[must_use = "publier ou abandonner le lot préparé"]
pub struct Batch {
    base: BatchBase,
    state: BatchState,
    plan: Option<Plan>,
    cost: ReservationCost,
    inspections: Vec<Zeroizing<Vec<u8>>>,
}

impl Batch {
    pub fn state(&self) -> BatchState {
        self.state
    }

    pub fn cost(&self) -> ReservationCost {
        self.cost
    }

    pub fn inspection(&self, index: usize) -> Option<&[u8]> {
        self.inspections.get(index).map(|bytes| bytes.as_slice())
    }

    pub fn abort(&mut self) -> Result<()> {
        match self.state {
            BatchState::Prepared => {
                self.plan = None;
                self.inspections.clear();
                self.state = BatchState::Aborted;
                Ok(())
            }
            BatchState::Aborted | BatchState::Conflict => Ok(()),
            BatchState::Indeterminate => Err(Error::UnknownOutcome),
            BatchState::Committed(_) => Err(Error::Invalid("lot déjà publié")),
        }
    }
}

impl<'a, D: Device> BatchWriter<'a, D> {
    pub fn new(engine: &'a mut Engine<D>) -> Result<Self> {
        engine.check_health()?;
        if engine.read_only() {
            return Err(Error::ReadOnly);
        }
        if engine.manifest().atime.is_none() {
            return Err(Error::Invalid("un volume déjà au format P9 est requis"));
        }
        Ok(Self {
            engine,
            incarnation: Arc::new(()),
        })
    }

    pub fn base(&self) -> BatchBase {
        BatchBase {
            head: self.engine.receipt(),
            incarnation: self.incarnation.clone(),
        }
    }

    pub fn object(&self, path: &str) -> Result<BatchObject> {
        let observed = self
            .engine
            .checked_access(|| resolve(self.engine, &components(path)?))?;
        Ok(BatchObject {
            base: self.base(),
            stat: observed.stat,
            times: observed.times,
        })
    }

    /// Le programme et ses préconditions sont immuables durant l'appel. Aucune
    /// page du périphérique n'est écrite, même si une opération tardive échoue.
    pub fn prepare(
        &self,
        base: &BatchBase,
        conditions: &[BatchCondition<'_>],
        operations: &[BatchOp<'_>],
    ) -> Result<Batch> {
        self.engine.check_health()?;
        if !Arc::ptr_eq(&self.incarnation, &base.incarnation) {
            return Err(Error::Invalid("écrivain du lot"));
        }
        if base.head != self.engine.receipt() {
            return Err(Error::Busy);
        }
        // Un lot explicite utilise uniquement l'espace ordinaire. La réserve
        // de maintenance demeure accessible à unlink/collect implicites.
        let (plan, inspections) = self.engine.prepare(false, |tx| {
            for condition in conditions {
                match condition {
                    BatchCondition::Absent(path) => {
                        let (parent, name) = directory_and_leaf(tx, ROOT, path)?;
                        if get(tx, Family::Names, &name_key(parent.stat.id, name))?.is_some() {
                            return Err(Error::Exists);
                        }
                    }
                    BatchCondition::Entry(path, obj) => {
                        if !obj.base.same(base) {
                            return Err(Error::Invalid("précondition étrangère ou périmée"));
                        }
                        let current = resolve(tx, &components(path)?)?;
                        if current.stat != obj.stat || current.times != obj.times {
                            return Err(Error::Busy);
                        }
                    }
                }
            }
            let mut inspections = Vec::new();
            for op in operations {
                match *op {
                    BatchOp::Create { path, kind } => {
                        stage_create(tx, ROOT, path, kind)?;
                    }
                    BatchOp::Rename { from, to } => stage_move(tx, ROOT, from, ROOT, to)?,
                    BatchOp::Remove { path, kind } => stage_remove(tx, ROOT, path, Some(kind))?,
                    BatchOp::Write {
                        target,
                        offset,
                        bytes,
                    } => {
                        let end = data::write_end(offset, bytes)?;
                        data::stage_write(tx, offset, bytes, end, |view| {
                            target.resolve(view, base)
                        })?;
                    }
                    BatchOp::Inspect {
                        target,
                        offset,
                        limit,
                    } => {
                        if limit > MAX_IO || offset > i64::MAX as u64 {
                            return Err(Error::Invalid("plage de lecture"));
                        }
                        let stat = target.resolve(tx, base)?.stat;
                        if stat.kind != Kind::File {
                            return Err(Error::IsDirectory);
                        }
                        inspections.try_reserve(1).map_err(|_| Error::NoMemory)?;
                        inspections.push(Zeroizing::new(data::read_extent_data(
                            tx, stat, &mut None, offset, limit,
                        )?));
                    }
                }
            }
            Ok(inspections)
        })?;
        let cost = plan.as_ref().map_or(
            ReservationCost {
                data_blocks: 0,
                metadata_blocks: 0,
            },
            |p| p.cost,
        );
        Ok(Batch {
            base: base.clone(),
            state: BatchState::Prepared,
            plan,
            cost,
            inspections,
        })
    }

    /// Répéter la requête sur le même objet restitue la décision en mémoire.
    /// Un remontage n'authentifie jamais un ancien résultat à partir du disque.
    pub fn commit(&mut self, batch: &mut Batch) -> Result<Ref> {
        if !Arc::ptr_eq(&self.incarnation, &batch.base.incarnation) {
            return Err(Error::Invalid("écrivain du lot"));
        }
        match batch.state {
            BatchState::Committed(receipt) => return Ok(receipt),
            BatchState::Indeterminate => return Err(Error::UnknownOutcome),
            BatchState::Conflict => return Err(Error::Busy),
            BatchState::Aborted => return Err(Error::Invalid("lot abandonné")),
            BatchState::Prepared => {}
        }
        self.engine.check_health()?;
        if self.engine.receipt() != batch.base.head {
            batch.abort()?;
            batch.state = BatchState::Conflict;
            return Err(Error::Busy);
        }
        match self
            .engine
            .commit_ticket(batch.base.head, batch.plan.take())
        {
            Ok(receipt) => {
                batch.state = BatchState::Committed(receipt);
                Ok(receipt)
            }
            Err(error) => {
                batch.inspections.clear();
                batch.state = if matches!(error, Error::Publication { .. } | Error::UnknownOutcome)
                {
                    BatchState::Indeterminate
                } else {
                    BatchState::Aborted
                };
                Err(error)
            }
        }
    }
}

#[cfg(test)]
mod ownership;
