/* SPDX-License-Identifier: MIT */
#ifndef NOVAFS_T3_H
#define NOVAFS_T3_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Experimental, local-incarnation profile. Borrow the exclusive endpoint pair;
 * do not share or copy a mounted session. All nonempty ranges must be disjoint.
 */
typedef struct {
  uint64_t requests, replies, session, tag;
  uint8_t epoch[32];
} nf_t3_session;
typedef struct {
  uint8_t epoch[32];
  uint64_t id;
} nf_t3_id;
typedef struct {
  uint8_t bytes[128];
} nf_t3_reply;
enum nf_t3_op {
  NF_T3_BEGIN = 3,
  NF_T3_DECLARE,
  NF_T3_RESERVE,
  NF_T3_WRITE,
  NF_T3_READ,
  NF_T3_PREPARE,
  NF_T3_COMMIT,
  NF_T3_ABORT,
  NF_T3_QUERY,
  NF_T3_ACK,
  NF_T3_CREATE,
  NF_T3_MKDIR,
  NF_T3_UNLINK,
  NF_T3_RMDIR,
  NF_T3_RENAME_FREE
};
enum nf_t3_state {
  NF_T3_ISSUED = 1,
  NF_T3_DECLARING,
  NF_T3_WAITING,
  NF_T3_ACTIVE,
  NF_T3_READY,
  NF_T3_PUBLISHING,
  NF_T3_COMMITTED,
  NF_T3_ABORTED,
  NF_T3_CONFLICT,
  NF_T3_UNKNOWN
};
enum nf_t3_status {
  NF_T3_UNCERTAIN = 22,
  NF_T3_BUSY = 24,
  NF_T3_UNSUPPORTED = 25,
  NF_T3_STALE = 31,
  NF_T3_REPLAN = 32,
  NF_T3_HISTORY = 33
};
uint64_t nf_t3_mount(nf_t3_session *, uint64_t requests, uint64_t replies);
uint64_t nf_t3_open(nf_t3_session *, uint64_t base, const uint8_t *path,
                    size_t length, uint8_t rights, uint8_t directory,
                    uint64_t *key);
uint64_t nf_t3_id_new(nf_t3_session *, nf_t3_id *out);
uint64_t nf_t3_call(nf_t3_session *, const nf_t3_id *, uint8_t op,
                    uint64_t first, uint64_t second, const uint8_t *data,
                    size_t size, nf_t3_reply *out);
uint64_t nf_t3_submit_prepare(nf_t3_session *, const nf_t3_id *);
uint64_t nf_t3_submit_commit(nf_t3_session *, const nf_t3_id *);
uint64_t nf_t3_close(nf_t3_session *, uint64_t key, uint8_t directory);
#ifdef __cplusplus
}
#endif
#endif
