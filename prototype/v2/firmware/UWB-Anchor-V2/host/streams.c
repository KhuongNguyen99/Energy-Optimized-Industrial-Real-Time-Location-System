/* Logical fixture through the real parser, queue and bridge; no actual radios. */
#include "../radio/protocol.h"
#include "../radio/queue.h"
#include "../bridge/bridge_core.h"
#include <stdio.h>
#include <assert.h>
static av2_queue_t q;
static br_state b;
static uint32_t now;
static unsigned aid;
static void output(void) {
    uint8_t d[BR_PACKET_BYTES];
    size_t n=br_packet(&b,now,d);
    if (n) {
        putchar((int)(n>>8)); putchar((int)(n&255));
        assert(fwrite(d,1,n,stdout)==n);
    }
}
static void submit(uint8_t *p,size_t len,uint64_t stamp) {
    av2_frame_t f;
    assert(av2_parse_frame(p,len,AV2_DOMAIN,&f));
    if (aid==1 && f.kind==AV2_REF_RX) f.kind=AV2_REF_TX;
    assert(av2_queue_push(&q,f.kind,f.source,f.sequence,stamp,f.motion));
    assert(av2_queue_start(&q)==1);
    const uint8_t *r=q.records[q.tail&(AV2_QUEUE_RECORDS-1)];
    for(int i=0;i<32;i++){ now+=10; br_feed(&b,r[i],now); }
    av2_queue_complete(&q);
    output();
}
int main(int argc, char **argv) {
    (void)argv;
    const unsigned area=AV2_DOMAIN-0xb7u;
    const unsigned windows=argc>1 ? 25u:125u;
    assert(av2_crc((const uint8_t *)"123456789",9)==0x29b1);
    for (aid=1;aid<=4;++aid) {
        now=0;
        q=(av2_queue_t){0};
        br_init(&b,(uint16_t)(4*area+aid),0x7ffffffeu+aid);
        b.packet_sequence=0xfffffffeu;
        q.serial=0xfffffffeu;
        const uint64_t start=(1ULL<<40)-2000000000u+300000u*aid;
        for (unsigned k=0;k<=windows;k++) {
            uint8_t p[20]={0};
            uint64_t t=start+6389760000ULL*k;
            av2_make_beacon(p,AV2_DOMAIN,0xfffffffeu+k);
            submit(p,10,t);
            if (k==windows) break;
            for (unsigned j=0;j<40;j++) {
                unsigned id=area*1000+k*40+j+1;
                p[2]=AV2_FACILITY; p[3]=4; p[9]='3'; p[1]=(uint8_t)id;
                av2_wire_put32(p+4,0x10000u+id);
                av2_wire_put32(p+10,id);
                p[14]=(uint8_t)(id%55);
                submit(p,20,t+(j+1)*150000000ULL+4*aid);
            }
        }
        now+=6000; output();
        assert(b.tail==b.head && !b.queue_losses && !b.bad_frames && !q.losses);
    }
    return ferror(stdout)!=0;
}
