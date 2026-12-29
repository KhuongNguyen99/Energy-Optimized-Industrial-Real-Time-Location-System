#ifndef MOCK_ETHCHIP_H
#define MOCK_ETHCHIP_H
#include <stdint.h>
#include <string.h>
extern unsigned mock_id, mock_cr, mock_sr, mock_ir, mock_link, mock_space, mock_sends;
extern uint8_t mock_mac[6], mock_ip[4];
#define Sn_MR_UDP 2
#define SOCK_UDP 0x22
#define Sn_CR_OPEN 1
#define Sn_CR_SEND 0x20
#define Sn_IR_SENDOK 0x10
#define Sn_IR_TIMEOUT 8
#define PHYSR_LNK_UP 1
#define NETMR_IP6B 2
#define reg_ethchip_cs_cbfunc(a,b) ((void)(a),(void)(b))
#define reg_ethchip_cris_cbfunc(a,b) ((void)(a),(void)(b))
#define reg_ethchip_qspi_cbfunc(a,b) ((void)(a),(void)(b))
#define CHIPUNLOCK() ((void)0)
#define NETUNLOCK() ((void)0)
#define getCIDR() mock_id
#define setSHAR(p) memcpy(mock_mac,p,6)
#define getSHAR(p) memcpy(p,mock_mac,6)
#define setSIPR(p) memcpy(mock_ip,p,4)
#define getSIPR(p) memcpy(p,mock_ip,4)
#define setGAR(p) ((void)(p))
#define setSUBR(p) ((void)(p))
#define setNETMR(p) ((void)(p))
#define setRTR(p) ((void)(p))
#define setRCR(p) ((void)(p))
#define setSn_TXBUF_SIZE(s,n) ((void)(s),(void)(n))
#define setSn_RXBUF_SIZE(s,n) ((void)(s),(void)(n))
#define setSn_MR(s,n) ((void)(s),(void)(n))
#define setSn_MR2(s,n) ((void)(s),(void)(n))
#define setSn_PORTR(s,n) ((void)(s),(void)(n))
#define setSn_DIPR(s,n) ((void)(s),(void)(n))
#define setSn_DPORTR(s,n) ((void)(s),(void)(n))
#define setSn_IR(s,n) ((void)(s), mock_ir &= ~(n))
#define setSn_CR(s,n) ((void)(s), mock_cr = (n))
#define getSn_CR(s) ((void)(s), mock_cr)
#define getSn_SR(s) ((void)(s), mock_sr)
#define getSn_IR(s) ((void)(s), mock_ir)
#define getPHYSR() mock_link
#define _Sn_TX_FSR_(s) (s)
static inline void NETCHIP_READ_BUF(unsigned a, uint8_t *b, unsigned n) {
    (void)a; (void)n; b[0] = mock_space >> 8; b[1] = mock_space;
}
static inline void eth_send_data(unsigned s, uint8_t *b, unsigned n) {
    (void)s; (void)b; (void)n; ++mock_sends;
}
#endif
