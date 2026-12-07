// SPDX-License-Identifier: MIT
#include "nova_net_v1.h"
#include <stdbool.h>
uint64_t nova_example_observe(nova_net_v1_session *s, uint64_t generation,
                              bool observe) {
  nova_net_v1_frame q = nova_net_v1_message(NOVA_NET_IF4, 0);
  uint64_t e = nova_net_v1_request(s, &q);
  if (observe && e)
    return e;
  if (!observe && e != 5)
    return 12;
  if (observe && (q.bytes[24] != 4 || q.bytes[25] != 192 || q.bytes[26] != 0 ||
                  q.bytes[27] != 2 || q.bytes[28] != 1 || q.bytes[7] != 29))
    return 12;
  q = nova_net_v1_message(NOVA_NET_BEGIN, generation);
  return nova_net_v1_request(s, &q) == 5 ? 0 : 12;
}

#ifdef NOVA_NET_AUTO
/* A 253-byte hostname exercises all fragments of one authenticated SDK operation. */
uint64_t nova_example_long_lookup(nova_net_v1_session *s) {
  uint8_t name[253], answer[17];
  for (size_t i = 0; i < sizeof name; ++i) {
    name[i] = (i == 63 || i == 127 || i == 191) ? '.' : 'a';
  }
  uint32_t ttl = 0;
  const uint8_t invalid[] = "node.test..";
  if (nova_dns_v1_resolve(s, invalid, sizeof invalid - 1, 1, answer, &ttl) != 3)
    return 12;
  uint64_t e = nova_dns_v1_resolve(s, name, sizeof name, 1, answer, &ttl);
  if (e) return e;
  return answer[0] == 4 && answer[1] == 203 && answer[4] == 42 && ttl ? 0 : 12;
}
#endif
