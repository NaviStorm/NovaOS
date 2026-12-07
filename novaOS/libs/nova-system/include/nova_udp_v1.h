/* SPDX-License-Identifier: MIT
 * NovaOS UDP v1. Handles and pointers are local to the calling process.
 * Serialize every call on a session. The session borrows the two IPC rights.
 */
#ifndef NOVA_UDP_V1_H
#define NOVA_UDP_V1_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
  uint64_t private_words[3];
} nova_udp_v1_session;
typedef struct {
  uint8_t family, reserved;
  uint16_t port;
  uint8_t address[16];
} nova_udp_v1_endpoint;
typedef struct {
  uint64_t dropped_full;
  uint16_t rights, max_payload, queue_capacity, queued;
  uint8_t last_service_error, reserved[7];
} nova_udp_v1_info;
enum { NOVA_UDP_V1_RX = 1, NOVA_UDP_V1_TX = 2 };
enum {
  NOVA_UDP_V1_OK = 0,
  NOVA_UDP_V1_BAD_ARGUMENT = 3,
  NOVA_UDP_V1_DENIED = 5,
  NOVA_UDP_V1_LIMIT = 6,
  NOVA_UDP_V1_WOULD_BLOCK = 7,
  NOVA_UDP_V1_TIMED_OUT = 8,
  NOVA_UDP_V1_REVOKED = 10
};
uint64_t nova_udp_v1_init(nova_udp_v1_session *, uint64_t requests,
                          uint64_t replies);
uint64_t nova_udp_v1_create(nova_udp_v1_session *, uint16_t rights,
                            uint64_t *socket);
uint64_t nova_udp_v1_bind(nova_udp_v1_session *, uint64_t socket,
                          const nova_udp_v1_endpoint *);
uint64_t nova_udp_v1_send(nova_udp_v1_session *, uint64_t socket,
                          const nova_udp_v1_endpoint *, const uint8_t *,
                          uint64_t bytes);
uint64_t nova_udp_v1_receive(nova_udp_v1_session *, uint64_t socket,
                             nova_udp_v1_endpoint *, uint8_t *,
                             uint64_t capacity, uint64_t ticks,
                             uint64_t *received);
uint64_t nova_udp_v1_capabilities(nova_udp_v1_session *, uint64_t socket,
                                  nova_udp_v1_info *);
uint64_t nova_udp_v1_close(nova_udp_v1_session *, uint64_t socket);
uint64_t nova_udp_v1_revoke(nova_udp_v1_session *, uint64_t socket);
#ifdef __cplusplus
}
static_assert(sizeof(nova_udp_v1_session) == 24 &&
              sizeof(nova_udp_v1_endpoint) == 20 &&
              sizeof(nova_udp_v1_info) == 24);
#else
_Static_assert(sizeof(nova_udp_v1_session) == 24 &&
                   sizeof(nova_udp_v1_endpoint) == 20 &&
                   sizeof(nova_udp_v1_info) == 24,
               "NovaOS UDP v1 layout");
#endif
#endif
