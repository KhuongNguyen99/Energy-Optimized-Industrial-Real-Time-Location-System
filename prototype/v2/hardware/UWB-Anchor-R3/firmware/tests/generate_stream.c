#include "r3_rx.h"
#include <assert.h>
#include <stdio.h>
static r3_context_t c;
static void flush(void) {
    uint8_t packet[R3_PACKET_BYTES]; size_t n;
    while((n=r3_build_packet(&c,packet,sizeof(packet)))) {
        uint8_t len[2]={(uint8_t)(n>>8),(uint8_t)n};
        assert(fwrite(len,1,2,stdout)==2); assert(fwrite(packet,1,n,stdout)==n);
        r3_note_send(&c,true);
    }
}
int main(void) {
    r3_init(&c,1,0x12345678);
    for(uint32_t i=0;i<5000;i++) {
        r3_record_t r={.tag_id=i+1,.sequence=0x10000+i,
            .rx_timestamp=(UINT64_C(0xffffffffff)-2500+i)&R3_TIMESTAMP_MASK,
            .channel=5,.flags=R3_RX_VALID};
        assert(r3_submit(&c,&r)); if((i+1)%29==0) flush();
    }
    flush(); return ferror(stdout)!=0;
}
