// Serveur applicatif indépendant. Le client du banc choisit les octets du flux.
#include "nova_tcp_v1.hpp"
#ifdef NOVA_NET_CONFIG
#include "config_client.hpp"
#endif
extern "C" uint64_t udp_fixture_revoke(void);
#ifdef NOVA_NET_AUTO
extern "C" uint64_t nova_example_long_lookup(nova_net_v1_session *);
#endif
template <class F>
static uint64_t wait_for(nova::tcp::session &session, uint64_t handle,
                         uint16_t events, F op) {
  auto r = op();
  if (r != NOVA_TCP_V1_WOULD_BLOCK)
    return r;
  uint16_t actual = 0;
  if (auto e = session.wait(handle, events, 2500, actual))
    return e;
  return op();
}
extern "C" uint64_t tcp_application_b(uint64_t tx, uint64_t rx) {
#ifdef NOVA_NET_CONFIG
  nova::network::session control;
#ifdef NOVA_NET_CONSOLE
  nova_net_v1_frame descriptor{};
  if(auto e=control.discover(descriptor))return e;
#ifdef NOVA_NET_AUTO
  if(nova_net_v1_value(&descriptor)!=(NOVA_NET_OBSERVE|NOVA_NET_RESOLVE))return 12;
  nova_net_v1_frame forbidden=nova_net_v1_message(NOVA_NET_BEGIN,nova_net_v1_generation(&descriptor));
  if(control.request(forbidden)!=5)return 12;
  uint8_t address[17]={};uint32_t ttl=0;
  uint64_t e=44;
  for(unsigned i=0;i<1000 && (e==44 || e==10);++i)
    e=control.resolve("second.test",11,true,address,ttl);
  if(e || address[0]!=6 || address[16]!=42 || !ttl)return e?e:12;
  if(auto err=nova_example_long_lookup(control.native_handle()))return err;
  return udp_fixture_revoke();
#else
  if(nova_net_v1_value(&descriptor)!=NOVA_NET_OBSERVE)return 12;
  if(auto e=nova_example_observe(control.native_handle(),nova_net_v1_generation(&descriptor),true))return e;
  return udp_fixture_revoke();
#endif
#endif
  if(auto e=config_observe(control))return e;
  if(auto e=control.channels(tx,rx))return e;
#endif
  nova::tcp::session s;
  uint64_t listener = 0, child = 0;
  nova::tcp::endpoint local{}, peer{};
#ifdef TCP_ACTIVE_V6
  local.family = 4;
  local.address[0] = 192;
  local.address[2] = 2;
  local.address[3] = 1;
#else
  local.family = 6;
  local.address[0] = 32;
  local.address[1] = 1;
  local.address[2] = 13;
  local.address[3] = 184;
  local.address[5] = 1;
  local.address[15] = 1;
#endif
  local.port = 42102;
  if (auto e = s.init(tx, rx))
    return e;
  if (auto e = s.socket(3, listener))
    return e;
  if (auto e = s.bind(listener, local))
    return e;
  if (auto e = s.listen(listener))
    return e;
#ifdef NOVA_NET_CONFIG
  if(auto e=config_datagram_b(tx,rx,control,local.family==6))return e;
#endif
  if (auto e = wait_for(s, listener, NOVA_TCP_V1_ACCEPTABLE,
                        [&] { return s.accept(listener, child, peer); }))
    return e;
  if (child == listener || peer.port != 43100 || peer.family != local.family)
    return 12;
  uint8_t buf[77];
  size_t seen = 0;
  while (seen < 1691) {
    size_t n = 0;
    if (auto e = wait_for(s, child, NOVA_TCP_V1_READABLE,
                          [&] { return s.recv(child, buf, sizeof(buf), n); }))
      return e;
    if (!n || n > 1691 - seen)
      return 12;
    for (size_t i = 0; i < n; i++)
      buf[i] ^= 0x5a;
    for (size_t offset = 0; offset < n;) {
      size_t used = 0;
      if (auto e = wait_for(s, child, NOVA_TCP_V1_WRITABLE, [&] {
            return s.send(child, buf + offset, n - offset, used);
          }))
        return e;
      offset += used;
    }
    seen += n;
  }
  nova::tcp::info info{};
  if (auto e = wait_for(s, child, NOVA_TCP_V1_TERMINAL, [&]() -> uint64_t {
        auto v = s.status(child, info);
        if (v)
          return v;
        return info.state == NOVA_TCP_V1_RESET ? 0 : NOVA_TCP_V1_WOULD_BLOCK;
      }))
    return e;
  if (auto e = s.close(child))
    return e;
  if (auto e = s.status(listener, info))
    return e;
  if (info.state != NOVA_TCP_V1_LISTENING)
    return 12;
  return udp_fixture_revoke();
}
