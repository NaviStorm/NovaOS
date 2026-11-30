// SPDX-License-Identifier: MIT
#pragma once
#include "nova_net_v1.h"
namespace nova::network {
class session {
  nova_net_v1_session lane_{};

public:
  session() = default;
  session(const session &) = delete;
  session &operator=(const session &) = delete;
  nova_net_v1_session *native_handle() { return &lane_; }
  uint64_t channels(uint64_t &tx, uint64_t &rx) const {
    return nova_net_v1_channels(&lane_, &tx, &rx);
  }
  uint64_t discover(nova_net_v1_frame &info) {
    return nova_net_v1_discover(&lane_, &info);
  }
  uint64_t request(nova_net_v1_frame &frame) {
    return nova_net_v1_request(&lane_, &frame);
  }
};
} // namespace nova::network
