/* SPDX-License-Identifier: MIT */
#include "nova_udp_v1.h"

/* This probe belongs to application B. It uses the C11 header and no libc. */
uint64_t udp_c_probe(nova_udp_v1_session *s, uint64_t requests,
                     uint64_t replies) {
  uint64_t socket = 0;
  nova_udp_v1_info info;
  uint64_t e = nova_udp_v1_init(s, requests, replies);
  if (e)
    return e;
  if (nova_udp_v1_create(s, 0, &socket) != 5 || socket)
    return 111;
  if ((e = nova_udp_v1_create(s, NOVA_UDP_V1_RX, &socket)))
    return e;
  if ((e = nova_udp_v1_capabilities(s, socket, &info)))
    return e;
  if (info.rights != NOVA_UDP_V1_RX || info.queued)
    return 112;
  if ((e = nova_udp_v1_close(s, socket)))
    return e;
  if (nova_udp_v1_capabilities(s, socket, &info) != 10)
    return 113;
  return 0;
}
