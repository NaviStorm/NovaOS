// SPDX-License-Identifier: MIT
// Second application, compiled separately and linked to the C ABI of
// nova-system.
#include "nova_udp_v1.hpp"
extern "C" uint64_t udp_fixture_revoke();
extern "C" uint64_t udp_fixture_wait_for_receiver(uint8_t family);
extern "C" uint64_t udp_c_probe(nova_udp_v1_session *, uint64_t, uint64_t);

static nova_udp_v1_endpoint endpoint(uint8_t family, uint8_t host,
                                     uint16_t port) {
  nova_udp_v1_endpoint e{};
  e.family = family;
  e.port = port;
  if (family == 4) {
    e.address[0] = 192;
    e.address[2] = 2;
    e.address[3] = host;
  } else {
    e.address[0] = 0x20;
    e.address[1] = 1;
    e.address[2] = 0x0d;
    e.address[3] = 0xb8;
    e.address[5] = 1;
    e.address[15] = host;
  }
  return e;
}
extern "C" uint64_t udp_application_b(uint64_t requests, uint64_t replies) {
  constexpr auto denied = NOVA_UDP_V1_DENIED,
                 would_block = NOVA_UDP_V1_WOULD_BLOCK,
                 timeout = NOVA_UDP_V1_TIMED_OUT, revoked = NOVA_UDP_V1_REVOKED;
  nova_udp_v1_session session{};
  if (auto e = udp_c_probe(&session, requests, replies))
    return e;
  for (uint8_t version = 4; version <= 6; version += 2) {
    if (auto e = udp_fixture_wait_for_receiver(version))
      return e;
    nova::udp_v1::socket s(session);
    const auto local = endpoint(version, 1, 42002),
               remote = endpoint(version, 2, 43000);
    if (auto e = s.create(NOVA_UDP_V1_RX | NOVA_UDP_V1_TX))
      return e;
    if (s.bind(endpoint(version, 1, 42001)) != denied)
      return 101;
    if (auto e = s.bind(local))
      return e;
    nova_udp_v1_info info{};
    if (auto e = s.capabilities(info))
      return e;
    if (info.rights != 3 || info.last_service_error != denied ||
        info.queue_capacity != 2 ||
        info.max_payload != (version == 4 ? 1472 : 1452))
      return 102;
    nova_udp_v1_endpoint source{};
    uint8_t bytes[1472]{};
    uint64_t n = 0;
    if (s.receive(source, bytes, sizeof(bytes), 0, n) != would_block ||
        s.receive(source, bytes, sizeof(bytes), 2, n) != timeout)
      return 103;
    const uint8_t hello[] = {'N', 'U', 'D', 'P', 'B', version};
    if (s.send_to(endpoint(version, 2, 43001), hello, sizeof(hello)) != denied)
      return 104;
    uint64_t sent = would_block;
    for (unsigned i = 0; i < 1000 && sent == would_block; ++i)
      sent = s.send_to(remote, hello, sizeof(hello));
    if (sent)
      return sent;
    if (auto e = s.receive(source, bytes, sizeof(bytes), 2500, n))
      return e;
    if (source.port != remote.port || source.family != version ||
        n != info.max_payload)
      return 105;
    for (unsigned i = 0; i < 16; ++i)
      if (source.address[i] != remote.address[i])
        return 106;
    for (unsigned i = 0; i < sizeof(hello); ++i)
      if (bytes[i] != hello[i])
        return 107;
    if (auto e = s.send_to(source, bytes, n))
      return e;
    if (auto e = s.receive(source, nullptr, 0, 2500, n))
      return e;
    if (n != 0)
      return 108;
    if (version == 4) {
      if (auto e = s.close())
        return e;
      if (auto e = s.create(NOVA_UDP_V1_RX))
        return e;
      if (s.bind(local) != denied)
        return 109;
      if (auto e = s.close())
        return e;
    } else {
      if (auto e = udp_fixture_revoke())
        return e;
      auto tx = s.send_to(remote, hello, sizeof(hello)),
           rx = s.receive(source, bytes, sizeof(bytes), 0, n);
      if ((tx != denied && tx != revoked) || (rx != denied && rx != revoked))
        return 110;
    }
  }
  return 0;
}
