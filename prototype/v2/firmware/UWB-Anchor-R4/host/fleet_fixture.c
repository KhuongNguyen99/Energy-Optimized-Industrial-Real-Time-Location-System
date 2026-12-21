/* Integration fixture, synthetic receptions only. No radio calls or tag changes. */
#include "r3_u3.h"
#include <stdio.h>
#include <assert.h>
#include <stdlib.h>
static void put32(uint8_t *b, uint32_t x) {
    for(unsigned i=0;i<4;i++) b[i]=(uint8_t)(x>>(8*i));
}
static r3_context_t queue;
static void emit(unsigned ch,uint32_t id,uint32_t seq,uint64_t time) {
    uint8_t app[30]={0xc5,(uint8_t)seq,0xb7,id?1:0,0,0,0,0,'U','3'};
    put32(app+4,seq);
    put32(app+10,id ? id : 90001u);
    r3_record_t rec={.channel=ch,.rx_timestamp=time&R3_TIMESTAMP_MASK,.flags=R3_RX_VALID};
    assert(r3_ingest_u3(&queue,app,sizeof app,&rec));
}
static void flush(void) {
    uint8_t datagram[R3_PACKET_BYTES];
    size_t n;
    while((n=r3_build_packet(&queue,datagram,sizeof datagram))) {
        uint8_t size[2]={(uint8_t)(n>>8),(uint8_t)n};
        assert(fwrite(size,1,2,stdout)==2);
        assert(fwrite(datagram,1,n,stdout)==n);
        r3_note_send(&queue,true);
    }
}
int main(void) {
    /* Four receiving positions per channel, including timestamp and reference rollover. */
    for(unsigned k=0;k<8;k++) {
        r3_init(&queue,100+k,2000+k);
        unsigned ch=k%2?9:5;
        for(unsigned n=0;n<=25;n++) {
            uint64_t start=R3_TIMESTAMP_MASK-45000000+UINT64_C(6389760000)*n+100*k;
            emit(ch,0,UINT32_MAX-10+n,start);
            if(n<25) for(unsigned j=0;j<100;j++) {
                unsigned tag=1+k%2+2*(25*j+n);
                uint64_t us=2000+950*j;
                emit(ch,tag,tag+10000,start+(us*638976u+5)/10);
            }
            flush();
        }
        r3_counters_t c;
        r3_counters(&queue,&c);
        assert(c.accepted==2526 && c.queue_drops==0 && c.invalid==0);
    }
    return ferror(stdout)!=0;
}

