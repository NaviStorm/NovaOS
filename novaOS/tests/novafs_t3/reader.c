/* SPDX-License-Identifier: MIT */
#include "novafs_t3.h"
_Static_assert(sizeof(nf_t3_session) == 64 && sizeof(nf_t3_id) == 40 &&
                   sizeof(nf_t3_reply) == 128,
               "experimental T3 client ABI");

uint64_t t3_readonly_mount(nf_t3_session *s, uint64_t req, uint64_t rep,
                           uint64_t *file) {
  static const uint8_t path[] = "/marque";
  uint64_t e = nf_t3_mount(s, req, rep);
  if (e)
    return e;
  e = nf_t3_open(s, 0, path, sizeof(path) - 1, 2, 0, file);
  if (e != 5)
    return 3; /* All test modes reject ambient write access on the second mount. */
  return nf_t3_open(s, 0, path, sizeof(path) - 1, 1, 0, file);
}
