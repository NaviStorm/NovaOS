// SPDX-License-Identifier: MIT
#pragma once
#include "nova_udp_v1.h"

namespace nova::udp_v1 {
// The session must outlive the socket. Construction performs no IPC.
class socket {
  nova_udp_v1_session *session_;
  uint64_t handle_ = 0;

public:
  explicit socket(nova_udp_v1_session &session) noexcept : session_(&session) {}
  socket(const socket &) = delete;
  socket &operator=(const socket &) = delete;
  socket(socket &&other) noexcept
      : session_(other.session_), handle_(other.handle_) {
    other.handle_ = 0;
  }
  socket &operator=(socket &&) = delete;
  ~socket() {
    if (handle_)
      (void)close();
  }
  uint64_t create(uint16_t rights) noexcept {
    if (handle_)
      return NOVA_UDP_V1_LIMIT;
    return nova_udp_v1_create(session_, rights, &handle_);
  }
  uint64_t bind(const nova_udp_v1_endpoint &local) noexcept {
    return nova_udp_v1_bind(session_, handle_, &local);
  }
  uint64_t send_to(const nova_udp_v1_endpoint &dest, const uint8_t *data,
                   uint64_t n) noexcept {
    return nova_udp_v1_send(session_, handle_, &dest, data, n);
  }
  uint64_t receive(nova_udp_v1_endpoint &source, uint8_t *out, uint64_t n,
                   uint64_t ticks, uint64_t &received) noexcept {
    return nova_udp_v1_receive(session_, handle_, &source, out, n, ticks,
                               &received);
  }
  uint64_t capabilities(nova_udp_v1_info &info) noexcept {
    return nova_udp_v1_capabilities(session_, handle_, &info);
  }
  uint64_t close() noexcept {
    auto status = nova_udp_v1_close(session_, handle_);
    if (!status)
      handle_ = 0;
    return status;
  }
  uint64_t revoke() noexcept {
    auto status = nova_udp_v1_revoke(session_, handle_);
    if (!status)
      handle_ = 0;
    return status;
  }
};
} // namespace nova::udp_v1
