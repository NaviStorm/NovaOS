/* SPDX-License-Identifier: MIT
 * Borrowed directional IPC endpoints. Serialize calls on each session.
 * On success send/recv report a possibly short prefix; recv of zero means EOF.
 */
#ifndef NOVA_TCP_V1_H
#define NOVA_TCP_V1_H
#include <stddef.h>
#include "nova_udp_v1.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { uint64_t private_words[3]; } nova_tcp_v1_session;
typedef nova_udp_v1_endpoint nova_tcp_v1_endpoint;
typedef struct { uint16_t state, rights; uint8_t last_error, reserved; uint16_t rto_seconds; uint64_t retransmissions; } nova_tcp_v1_info;
enum { NOVA_TCP_V1_RX=1, NOVA_TCP_V1_TX=2, NOVA_TCP_V1_WOULD_BLOCK=7 };
enum { NOVA_TCP_V1_CLOSED, NOVA_TCP_V1_SYN_SENT, NOVA_TCP_V1_SYN_RECEIVED,
       NOVA_TCP_V1_ESTABLISHED, NOVA_TCP_V1_FIN_WAIT1, NOVA_TCP_V1_FIN_WAIT2,
       NOVA_TCP_V1_CLOSING, NOVA_TCP_V1_CLOSE_WAIT, NOVA_TCP_V1_LAST_ACK,
       NOVA_TCP_V1_TIME_WAIT, NOVA_TCP_V1_RESET, NOVA_TCP_V1_TIMED_OUT,
       NOVA_TCP_V1_BOUND=256, NOVA_TCP_V1_LISTENING=257 };
uint64_t nova_tcp_v1_init(nova_tcp_v1_session *, uint64_t requests, uint64_t replies);
uint64_t nova_tcp_v1_socket(nova_tcp_v1_session *, uint16_t rights, uint64_t *handle);
uint64_t nova_tcp_v1_bind(nova_tcp_v1_session *,uint64_t,const nova_tcp_v1_endpoint *);
uint64_t nova_tcp_v1_connect(nova_tcp_v1_session *,uint64_t,const nova_tcp_v1_endpoint *);
uint64_t nova_tcp_v1_listen(nova_tcp_v1_session *,uint64_t);
uint64_t nova_tcp_v1_accept(nova_tcp_v1_session *,uint64_t,uint64_t *,nova_tcp_v1_endpoint *);
uint64_t nova_tcp_v1_send(nova_tcp_v1_session *,uint64_t,const uint8_t *,size_t,size_t *);
uint64_t nova_tcp_v1_recv(nova_tcp_v1_session *,uint64_t,uint8_t *,size_t,size_t *);
uint64_t nova_tcp_v1_shutdown(nova_tcp_v1_session *,uint64_t);
uint64_t nova_tcp_v1_close(nova_tcp_v1_session *,uint64_t);
uint64_t nova_tcp_v1_revoke(nova_tcp_v1_session *,uint64_t);
enum { NOVA_TCP_V1_READABLE=1,NOVA_TCP_V1_WRITABLE=2,NOVA_TCP_V1_ACCEPTABLE=4,NOVA_TCP_V1_TERMINAL=8 };
uint64_t nova_tcp_v1_wait(nova_tcp_v1_session *,uint64_t,uint16_t events,uint16_t ticks,uint16_t *ready);
uint64_t nova_tcp_v1_status(nova_tcp_v1_session *,uint64_t,nova_tcp_v1_info *);
#ifdef __cplusplus
}
#endif
#endif
