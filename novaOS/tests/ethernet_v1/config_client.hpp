// SPDX-License-Identifier: MIT
#pragma once
#include "nova_net_v1.hpp"
#include "nova_udp_v1.h"
extern "C" uint64_t udp_fixture_wait_for_receiver(uint8_t);
extern "C" uint64_t nova_example_observe(nova_net_v1_session *, uint64_t, bool);
inline uint64_t config_observe(nova::network::session &ctl) {
  if (auto e = udp_fixture_wait_for_receiver(4))
    return e;
  nova_net_v1_frame info{};
  if (auto e = ctl.discover(info))
    return e;
  auto rights = nova_net_v1_value(&info);
  if (rights != 13 && rights != 12)
    return 12;
  return nova_example_observe(ctl.native_handle(),
                              nova_net_v1_generation(&info), (rights & 1) != 0);
}
inline uint64_t config_datagram_b(uint64_t tx, uint64_t rx,
                                  nova::network::session &ctl, bool v6) {
  nova_udp_v1_session s{};
  uint64_t h = 0;
  if (auto e = nova_udp_v1_init(&s, tx, rx))
    return e;
  if (auto e = nova_udp_v1_create(&s, 3, &h))
    return e;
  nova_udp_v1_endpoint local{}, peer{};
  local.family = v6 ? 6 : 4;
  if (v6) {
    local.address[0] = 32;
    local.address[1] = 1;
    local.address[2] = 13;
    local.address[3] = 184;
    local.address[5] = 1;
    local.address[15] = 1;
  } else {
    local.address[0] = 192;
    local.address[2] = 2;
    local.address[3] = 1;
  }
  peer = local;
  peer.port = 43000;
  peer.address[v6 ? 15 : 3] = 2;
  if (auto e = nova_udp_v1_bind(&s, h, &local))
    return e;
  auto q = nova_net_v1_message(NOVA_NET_BOUND_PORT, 0);
  q.bytes[10] = 17;
  if (auto e = ctl.request(q))
    return e;
  if (nova_net_v1_value(&q) < 49152 || nova_net_v1_value(&q) > 49167)
    return 12;
  const uint8_t ready[] = {'B', 'R', 'E', 'A', 'D', 'Y'};
  uint64_t result = 7;
  for (unsigned i = 0; i < 200 && result == 7; i++)
    result = nova_udp_v1_send(&s, h, &peer, ready, sizeof(ready));
  if (result)
    return result;
  uint8_t data[10];
  uint64_t n = 0;
  nova_udp_v1_endpoint from{};
  if (auto e = nova_udp_v1_receive(&s, h, &from, data, sizeof(data), 2500, &n))
    return e;
  if (n != sizeof(ready) + 1 || from.port != peer.port ||
      from.family != peer.family || data[0] != 0xa7)
    return 12;
  for (unsigned i = 0; i < sizeof(ready); i++)
    if (data[i + 1] != ready[i])
      return 12;
  return nova_udp_v1_close(&s, h);
}
