// SPDX-License-Identifier: MIT
#ifndef NOVA_NET_V1_H
#define NOVA_NET_V1_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
  uint64_t private_words[3];
} nova_net_v1_session;
typedef struct {
  uint8_t bytes[64];
} nova_net_v1_frame;
enum nova_net_v1_op {
  NOVA_NET_DISCOVER = 1,
  NOVA_NET_IF4,
  NOVA_NET_IF6,
  NOVA_NET_ROUTE,
  NOVA_NET_BEGIN,
  NOVA_NET_ADDRESS,
  NOVA_NET_INSTALL,
  NOVA_NET_REMOVE,
  NOVA_NET_COMMIT,
  NOVA_NET_ABORT,
  NOVA_NET_BOUND_PORT,
  NOVA_NET_CLOSE
};
enum nova_net_v1_right {
  NOVA_NET_OBSERVE = 1,
  NOVA_NET_CONFIGURE = 2,
  NOVA_NET_LISTEN = 4,
  NOVA_NET_TRANSMIT = 8
};
uint64_t nova_net_v1_discover(nova_net_v1_session *, nova_net_v1_frame *);
uint64_t nova_net_v1_channels(const nova_net_v1_session *, uint64_t *requests,
                              uint64_t *replies);
uint64_t nova_net_v1_request(nova_net_v1_session *, nova_net_v1_frame *);
static inline nova_net_v1_frame nova_net_v1_message(enum nova_net_v1_op op,
                                                    uint64_t generation) {
  nova_net_v1_frame f = {{'N', 'C', 'F', 'G', 1, (uint8_t)op, 0, 0, 1}};
  for (unsigned i = 0; i < 8; i++)
    f.bytes[16 + i] = (uint8_t)(generation >> (8 * i));
  return f;
}
static inline uint64_t nova_net_v1_generation(const nova_net_v1_frame *f) {
  uint64_t n = 0;
  for (unsigned i = 0; i < 8; i++)
    n |= (uint64_t)f->bytes[16 + i] << (8 * i);
  return n;
}
static inline uint16_t nova_net_v1_value(const nova_net_v1_frame *f) {
  return (uint16_t)(f->bytes[10] | ((uint16_t)f->bytes[11] << 8));
}
#ifdef __cplusplus
}
#endif
#endif
