// SPDX-License-Identifier: MIT
#pragma once
#include "novafs_t3.h"

namespace novafs::experimental {
// Explicit resolution: destroying this local object can never abort an
// uncertain commit.
class transaction {
  nf_t3_session &session_;
  nf_t3_id id_{};

public:
  explicit transaction(nf_t3_session &session) noexcept : session_(session) {}
  transaction(const transaction &) = delete;
  transaction &operator=(const transaction &) = delete;
  uint64_t issue() noexcept {
    if (id_.id != 0)
      return NF_T3_BUSY;
    return nf_t3_id_new(&session_, &id_);
  }
  const nf_t3_id &ticket() const noexcept { return id_; }
  uint64_t call(nf_t3_op op, nf_t3_reply &reply, uint64_t first = 0,
                uint64_t second = 0, const uint8_t *body = nullptr,
                size_t n = 0) noexcept {
    return nf_t3_call(&session_, &id_, static_cast<uint8_t>(op), first, second,
                      body, n, &reply);
  }
};
} // namespace novafs::experimental
