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
