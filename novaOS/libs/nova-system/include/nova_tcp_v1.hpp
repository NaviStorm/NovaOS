// SPDX-License-Identifier: MIT
#pragma once
#include "nova_tcp_v1.h"
namespace nova::tcp {
using endpoint = nova_tcp_v1_endpoint;
using info = nova_tcp_v1_info;
class session {
    nova_tcp_v1_session lane_{};
public:
    session() = default;
    session(const session&) = delete;
    session& operator=(const session&) = delete;
    uint64_t init(uint64_t tx,uint64_t rx) {return nova_tcp_v1_init(&lane_,tx,rx);}
    uint64_t socket(uint16_t rights,uint64_t& h) {return nova_tcp_v1_socket(&lane_,rights,&h);}
    uint64_t bind(uint64_t h,const endpoint& e) {return nova_tcp_v1_bind(&lane_,h,&e);}
    uint64_t connect(uint64_t h,const endpoint& e) {return nova_tcp_v1_connect(&lane_,h,&e);}
    uint64_t listen(uint64_t h) {return nova_tcp_v1_listen(&lane_,h);}
    uint64_t accept(uint64_t h,uint64_t& child,endpoint& e) {return nova_tcp_v1_accept(&lane_,h,&child,&e);}
    uint64_t send(uint64_t h,const uint8_t* p,size_t n,size_t& used) {return nova_tcp_v1_send(&lane_,h,p,n,&used);}
    uint64_t recv(uint64_t h,uint8_t* p,size_t n,size_t& used) {return nova_tcp_v1_recv(&lane_,h,p,n,&used);}
    uint64_t shutdown(uint64_t h) {return nova_tcp_v1_shutdown(&lane_,h);}
    uint64_t close(uint64_t h) {return nova_tcp_v1_close(&lane_,h);}
    uint64_t revoke(uint64_t h) {return nova_tcp_v1_revoke(&lane_,h);}
    uint64_t wait(uint64_t h,uint16_t events,uint16_t ticks,uint16_t& ready) {return nova_tcp_v1_wait(&lane_,h,events,ticks,&ready);}
    uint64_t status(uint64_t h,info& result) {return nova_tcp_v1_status(&lane_,h,&result);}
};
}
