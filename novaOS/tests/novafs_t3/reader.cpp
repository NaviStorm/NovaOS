// SPDX-License-Identifier: MIT
#include "novafs_t3.hpp"
extern "C" uint64_t t3_readonly_mount(nf_t3_session *, uint64_t, uint64_t,
                                      uint64_t *);
extern "C" uint64_t t3_signal(uint64_t);
extern "C" uint64_t t3_wait(uint64_t);
extern "C" uint64_t t3_observe_phase(uint64_t);
extern "C" uint64_t t3_reader(uint64_t req, uint64_t rep) {
  nf_t3_session session{};
  nf_t3_reply reply{};
  uint64_t file = 0;
  uint64_t e = t3_readonly_mount(&session, req, rep, &file);
  if (e)
    return e;
#ifdef T3_DEATH
  const uint8_t witness[] = "/peerpub";
  uint64_t refused = 0;
  if (nf_t3_open(&session, 0, witness, sizeof(witness) - 1, 2, 0, &refused) != 5)
    return 3;
  // This fixture receives one write-only, pre-opened handle at mount. No path
  // on the second session can be opened for writing, including the witness.
  constexpr uint64_t dest = UINT64_MAX;
#endif
  novafs::experimental::transaction tx(session);
  if ((e = t3_signal(9)) || (e = t3_wait(1)) || (e = tx.issue()) ||
      (e = tx.call(NF_T3_BEGIN, reply)) ||
      (e = tx.call(NF_T3_DECLARE, reply, file, 0)))
    return e;
#ifdef T3_DEATH
  if ((e = tx.call(NF_T3_DECLARE, reply, dest, 1)))
    return e;
#endif
  if ((e = tx.call(NF_T3_RESERVE, reply)))
    return e;
  if (reply.bytes[24] != NF_T3_ACTIVE)
    return 3;
  uint8_t read[9] = {};
  read[8] = 3;
  if ((e = tx.call(NF_T3_READ, reply, 1, file, read, sizeof(read))))
    return e;
  if (reply.bytes[4] != 3 || reply.bytes[72] != 'p' || reply.bytes[73] != 'e' ||
      reply.bytes[74] != 'r')
    return 3;
#ifdef T3_DEATH
  uint8_t body[] = {0, 0, 0, 0, 0, 0, 0, 0, 'a', 'f', 't', 'e', 'r', 'F', '1'};
  if ((e = tx.call(NF_T3_WRITE, reply, 2, dest, body, sizeof(body))))
    return e;
#endif
#ifdef T3_PREPARE_DEATH
  if ((e = t3_signal(2)) || (e = t3_wait(3)) ||
      (e = nf_t3_submit_prepare(&session, &tx.ticket())))
    return e;
  return t3_observe_phase(0x54335030);
#endif
  if ((e = tx.call(NF_T3_PREPARE, reply)) || reply.bytes[24] != NF_T3_READY)
    return e ? e : 3;
  if ((e = t3_signal(2)) || (e = t3_wait(3)))
    return e;
#ifdef T3_DEATH
  if ((e = nf_t3_submit_commit(&session, &tx.ticket())))
    return e;
  return t3_observe_phase(0x54334631);
#endif
  // Exit while READY. No client-side abort and no closure handshake.
  return 0;
}
