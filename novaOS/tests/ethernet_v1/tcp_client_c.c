/* SPDX-License-Identifier: MIT
 * Called on an established socket owned by the caller. Report progress even
 * when a later short write, cancellation or deadline ends the operation. */
#include "nova_tcp_v1.h"

uint64_t tcp_write_c11(nova_tcp_v1_session *session, uint64_t stream,
                       const uint8_t *bytes, size_t length, size_t *written) {
  *written = 0;
  while (*written < length) {
    size_t copied = 0;
    uint64_t status = nova_tcp_v1_send(session, stream, bytes + *written,
                                       length - *written, &copied);
    if (status == NOVA_TCP_V1_WOULD_BLOCK) {
      uint16_t ready = 0;
      status =
          nova_tcp_v1_wait(session, stream, NOVA_TCP_V1_WRITABLE, 250, &ready);
    }
    if (status != 0)
      return status;
    *written += copied;
  }
  return 0;
}
