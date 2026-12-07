# Déclarations proposées / Proposed declarations

[Contrat français](api.fr.md) · [English contract](api.en.md)

Les trois vues décrivent le même service proposé. Les valeurs numériques, l’encodage IPC et les symboles exportés nécessitent une revue distincte. Ces déclarations décrivent la forme des appels. / These three views describe one proposed service. Numeric values, IPC encoding and exported symbols require separate review. These declarations specify call shape.

## C11

```c
#include <stddef.h>
#include <stdint.h>
typedef struct nf_mount nf_mount;
typedef struct nf_tx nf_tx;
typedef struct { uint8_t bytes[32]; } nf_id;
typedef struct { uint64_t local; } nf_handle;
typedef struct { const uint8_t *p; size_t n; } nf_view;
typedef struct { uint8_t *p; size_t n; } nf_buf;
typedef enum { NF_OPT, NF_PESS } nf_mode;
typedef enum { NF_LOCAL, NF_WITNESSED } nf_profile;
typedef enum { NF_OBJECT, NF_NAME, NF_DIRECTORY, NF_SUBTREE, NF_METADATA } nf_scope;
typedef enum { NF_SHARED, NF_EXCLUSIVE } nf_access;
typedef struct { nf_handle base; nf_view name; nf_scope scope; nf_access access; } nf_claim;
typedef struct { uint64_t operations, read_bytes, write_bytes, names; } nf_budget;
typedef enum { NF_READ, NF_STAT, NF_LIST, NF_WRITE, NF_CREATE, NF_MKDIR, NF_RENAME_FREE, NF_REMOVE, NF_SET_TIMES } nf_op;
typedef struct { nf_op op; nf_claim src, dst; uint64_t offset; nf_view input; } nf_request;
typedef enum { NF_OK, NF_BUSY, NF_CONFLICT, NF_REPLAN, NF_DENIED, NF_REVOKED, NF_CROSS_VOLUME, NF_UNSUPPORTED, NF_SPACE, NF_QUOTA, NF_MEMORY, NF_LIMIT, NF_INVALID, NF_NOT_FOUND, NF_EXISTS, NF_READ_ONLY, NF_NOT_EMPTY, NF_TYPE, NF_BUFFER, NF_IO, NF_CORRUPT, NF_INDETERMINATE, NF_RECOVERY, NF_HISTORY, NF_TIMEOUT } nf_status;
typedef enum { NF_UNKNOWN, NF_ACTIVE, NF_READY, NF_PUBLISHING, NF_COMMITTED, NF_ABORTED } nf_state;
typedef struct { nf_status status; nf_state state; nf_id ticket, receipt; size_t used; } nf_result;
nf_result nf_id_new(nf_mount *m, nf_id *out);
nf_result nf_tx_begin(nf_mount *m, nf_id id, nf_mode mode, nf_profile profile, nf_tx **out);
nf_result nf_tx_reserve(nf_tx *tx, const nf_claim *set, size_t count, nf_budget budget);
nf_result nf_tx_apply(nf_tx *tx, uint64_t sequence, const nf_request *req, nf_buf out);
nf_result nf_tx_prepare(nf_tx *tx);
nf_result nf_tx_commit(nf_tx *tx);
nf_result nf_tx_abort(nf_tx *tx);
nf_result nf_tx_query(nf_mount *m, nf_id id);
nf_result nf_tx_wait(nf_mount *m, nf_id ticket, uint64_t timeout_ns);
nf_result nf_tx_ack(nf_mount *m, nf_id id, nf_id receipt);
void nf_tx_release(nf_tx *tx);
```

## Rust no_std

```rust
pub struct Id(pub [u8; 32]);
pub struct Handle(pub u64);
pub enum Mode { Optimistic, Pessimistic }
pub enum Profile { Local, Witnessed }
pub enum Scope { Object, Name, Directory, Subtree, Metadata }
pub enum Access { Shared, Exclusive }
pub struct Claim<'a> { pub base: &'a Handle, pub name: &'a [u8], pub scope: Scope, pub access: Access }
pub struct Budget { pub operations: u64, pub read_bytes: u64, pub write_bytes: u64, pub names: u64 }
pub enum Op { Read, Stat, List, Write, Create, Mkdir, RenameFree, Remove, SetTimes }
pub struct Request<'a> { pub op: Op, pub src: Claim<'a>, pub dst: Option<Claim<'a>>, pub offset: u64, pub input: &'a [u8] }
pub enum State { Unknown, Active, Ready, Publishing, Committed, Aborted }
pub enum Status { Ok, Busy, Conflict, ReplanRequired, Denied, Revoked, CrossVolume, UnsupportedProfile, NoSpace, Quota, NoMemory, Limit, Invalid, NotFound, Exists, ReadOnly, NotEmpty, WrongType, BufferTooSmall, Io, Corrupt, Indeterminate, RecoveryRequired, HistoryUnavailable, TimedOut }
pub struct Outcome { pub status: Status, pub state: State, pub ticket: Option<Id>, pub receipt: Option<Id>, pub used: usize }
pub trait Volume {
    type Tx: Transaction;
    fn id_new(&self) -> Result<Id, Outcome>;
    fn begin(&self, id: &Id, mode: Mode, profile: Profile) -> Result<Self::Tx, Outcome>;
    fn query(&self, id: &Id) -> Outcome;
    fn wait(&self, ticket: &Id, timeout_ns: u64) -> Outcome;
    fn ack(&self, id: &Id, receipt: &Id) -> Outcome;
}
pub trait Transaction {
    fn reserve(&mut self, set: &[Claim<'_>], budget: Budget) -> Outcome;
    fn apply(&mut self, sequence: u64, req: &Request<'_>, out: &mut [u8]) -> Outcome;
    fn prepare(&mut self) -> Outcome;
    fn commit(&mut self) -> Outcome;
    fn abort(&mut self) -> Outcome;
}
```

## C++20

Le SDK envelopperait le contrat C déclaré ci-dessus avec liaison C. / The SDK would wrap the C contract above with C linkage.

```cpp
#include <cstdint>
#include <optional>
#include <span>
namespace novafs {
class transaction {
public:
    transaction(const transaction&) = delete;
    transaction& operator=(const transaction&) = delete;
    transaction(transaction&&) noexcept;
    transaction& operator=(transaction&&) noexcept;
    ~transaction() noexcept;
    nf_result reserve(std::span<const nf_claim>, nf_budget) noexcept;
    nf_result apply(std::uint64_t sequence, const nf_request&, std::span<std::uint8_t> out) noexcept;
    nf_result prepare() noexcept;
    nf_result commit() noexcept;
    nf_result abort() noexcept;
private:
    friend class volume;
    explicit transaction(nf_tx*) noexcept;
    nf_tx* handle_;
};
class volume {
public:
    explicit volume(nf_mount*) noexcept;
    nf_result id_new(nf_id& out) noexcept;
    nf_result begin(nf_id, nf_mode, nf_profile, std::optional<transaction>& out) noexcept;
    nf_result query(nf_id) noexcept;
    nf_result wait(nf_id ticket, std::uint64_t timeout_ns) noexcept;
    nf_result ack(nf_id id, nf_id receipt) noexcept;
private:
    nf_mount* handle_;
};
}
```
