#include "protocol.h"
#include <string.h>

static uint32_t get32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}
bool av2_parse_frame(const uint8_t *p, size_t n, uint8_t domain, av2_frame_t *out) {
    if (!p || !out || (n!=10 && n!=16 && n!=20)) return false;
    /* Only marks select the timing domain. Never admit a neighbor's clock. */
    if (p[0]!=0xc5 || p[2]!=(p[3]==0 ? domain : AV2_FACILITY) ||
        p[1]!=p[4] || p[8]!='U') return false;
    av2_frame_t f={0};
    f.sequence=get32(p+4);
    if (p[9]=='2' && p[3]==0 && n==10) {
        f.kind=AV2_REF_RX;
    } else if (p[9]=='2' && (p[3]==2 || p[3]==3) && n==16) {
        f.kind=AV2_U2;
        f.source=p[3]-1u;
        memcpy(f.motion,p+10,6);
    } else if (p[9]=='3' && p[3]==4 && n==20) {
        f.kind=AV2_U3;
        f.source=get32(p+10);
        if (!f.source || f.source>5000u) return false;
        memcpy(f.motion,p+14,6);
    } else return false;
    *out=f;
    return true;
}
void av2_make_beacon(uint8_t p[10], uint8_t domain, uint32_t sequence) {
    p[0]=0xc5; p[1]=(uint8_t)sequence; p[2]=domain; p[3]=0;
    for (unsigned i=0;i<4;i++) p[4+i]=(uint8_t)(sequence>>(8*i));
    p[8]='U'; p[9]='2';
}

