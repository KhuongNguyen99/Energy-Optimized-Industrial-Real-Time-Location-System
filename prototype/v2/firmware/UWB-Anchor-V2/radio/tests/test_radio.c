#include "protocol.h"
#include "queue.h"
#include "schedule.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static void test_frames(void) {
    uint8_t p[20]={0};
    av2_frame_t f;
    av2_make_beacon(p,0xb7,0xfedcba98u);
    const uint8_t expected[]={0xc5,0x98,0xb7,0,0x98,0xba,0xdc,0xfe,'U','2'};
    assert(!memcmp(p,expected,10));
    assert(av2_parse_frame(p,10,0xb7,&f));
    assert(f.kind==AV2_REF_RX && f.sequence==0xfedcba98u && f.source==0);
    assert(!av2_parse_frame(p,10,0xb8,&f));
    assert(!av2_parse_frame(NULL,10,0xb7,&f));
    assert(!av2_parse_frame(p,10,0xb7,NULL));
    for (unsigned n=0;n<100;n++) if (n!=10) assert(!av2_parse_frame(p,n,0xb7,&f));
    for (unsigned id=1;id<=2;id++) {
        p[3]=(uint8_t)(id+1);
        for (unsigned i=0;i<6;i++) p[10+i]=(uint8_t)(0xf0+i);
        assert(av2_parse_frame(p,16,0xb7,&f));
        assert(av2_parse_frame(p,16,0xbb,&f)); /* Same T1/T2 in a new cell. */
        assert(f.kind==AV2_U2 && f.source==id && !memcmp(f.motion,p+10,6));
        assert(!av2_parse_frame(p,10,0xb7,&f));
        assert(!av2_parse_frame(p,20,0xb7,&f));
    }
    p[3]=4; p[9]='3';
    for (unsigned i=0;i<6;i++) p[14+i]=(uint8_t)(0x80+i);
    for (unsigned id=0;id<=5001;id++) {
        av2_wire_put32(p+10,id);
        bool accepted=av2_parse_frame(p,20,0xb7,&f);
        assert(accepted==(id>=1 && id<=5000));
        if (accepted) assert(f.kind==AV2_U3 && f.source==id && !memcmp(f.motion,p+14,6));
    }
    av2_wire_put32(p+10,UINT32_MAX);
    assert(!av2_parse_frame(p,20,0xb7,&f));
    av2_wire_put32(p+10,5000);
    for (unsigned d=0xb7;d<=0xbb;d++) {
        assert(av2_parse_frame(p,20,d,&f) && f.source==5000);
        p[2]=0xb8; /* Foreign facility, even at a 0xb8 reference receiver. */
        assert(!av2_parse_frame(p,20,d,&f));
        p[2]=0xb7;
        uint8_t mark[10];
        av2_make_beacon(mark,d,256);
        assert(av2_parse_frame(mark,10,d,&f));
        assert(!av2_parse_frame(mark,10,d+1,&f));
    }
    for (unsigned pos=0;pos<10;pos++) {
        if (pos==5 || pos==6 || pos==7) continue; /* high sequence bytes unrestricted */
        p[pos]^=0x80;
        assert(!av2_parse_frame(p,20,0xb7,&f));
        p[pos]^=0x80;
    }
    /* Sanitizer-backed parser fuzz: valid-length and truncated random payloads. */
    uint32_t rnd=1;
    for (unsigned run=0;run<100000;run++) {
        for (unsigned j=0;j<sizeof(p);j++) { rnd=rnd*1664525u+1013904223u; p[j]=(uint8_t)(rnd>>24); }
        (void)av2_parse_frame(p,run%21,0xb7,&f);
    }
}
static void check_record(const uint8_t *p,uint32_t serial) {
    assert(av2_valid(p));
    assert(av2_wire_get32(p+4)==serial);
    assert(p[3]==5 && p[29]==AV2_DOMAIN);
}
static void test_queue(void) {
    av2_queue_t q={0};
    uint8_t motion[6]={0x81,0x02,0xa3,0x74,0x55,0xe6};
    for (unsigned i=0;i<248;i++) assert(av2_queue_push(&q,AV2_U3,5000,i,UINT64_C(0xabcde12345),motion));
    assert(!av2_queue_push(&q,AV2_U2,1,0,0,motion));
    assert(q.losses==1 && q.serial==249 && q.high_water==248);
    for (unsigned i=0;i<8;i++) assert(av2_queue_push(&q,AV2_REF_TX,0,i,1,NULL));
    assert(q.high_water==256);
    assert(!av2_queue_push(&q,AV2_HEALTH,0,1,0,NULL));
    assert(q.losses==2 && q.serial==258);
    unsigned drained=0;
    while (av2_queue_used(&q)) {
        unsigned n=av2_queue_start(&q);
        assert(n && n<=16);
        assert(!av2_queue_start(&q));
        /* DMA-owned slots must remain unchanged while a full queue rejects data. */
        uint8_t snapshot[16*32];
        memcpy(snapshot,q.records[q.tail&255],n*32);
        uint32_t tail=q.tail;
        if (!drained) assert(!av2_queue_push(&q,AV2_U3,1,0,0,motion));
        assert(q.tail==tail && !memcmp(snapshot,q.records[q.tail&255],n*32));
        for (unsigned i=0;i<n;i++) {
            unsigned ordinal=drained+i;
            const uint8_t *r=q.records[(q.tail+i)&255];
            check_record(r,ordinal<248 ? ordinal:ordinal+1);
            if (ordinal<248) {
                assert(av2_wire_get32(r+8)==5000 && !memcmp(r+21,motion,6));
                assert(av2_wire_get32(r+16)==0xcde12345u && r[20]==0xab);
            } else {
                assert(r[27]==1 && r[28]==0);
                const uint8_t zeros[6]={0};
                assert(!memcmp(r+21,zeros,6));
            }
        }
        av2_queue_complete(&q);
        drained+=n;
    }
    assert(drained==256 && q.sent==256 && q.inflight==0);
    assert(av2_queue_start(&q)==0);
    /* Monotonic queue counters, serial and loss encoding all wrap independently. */
    memset(&q,0,sizeof(q)); q.head=q.tail=UINT32_MAX-3u; q.serial=UINT32_MAX-1u; q.losses=65536u+3u;
    for (unsigned i=0;i<10;i++) assert(av2_queue_push(&q,AV2_U2,1,i,i,motion));
    assert(av2_queue_used(&q)==10 && q.serial==8);
    unsigned ordinal=0;
    while (av2_queue_used(&q)) {
        unsigned n=av2_queue_start(&q);
        assert(n<=AV2_QUEUE_RECORDS-(q.tail&255));
        for (unsigned i=0;i<n;i++) {
            const uint8_t *r=q.records[(q.tail+i)&255];
            check_record(r,UINT32_MAX-1u+ordinal++);
            assert(r[27]==3 && r[28]==0);
        }
        av2_queue_complete(&q);
    }
    assert(ordinal==10);
}

/* Discrete-event model executes the ACTUAL queue operations. DMA transmits
 * 32*10 bits/record at 1 Mbps; allow 10 us IRQ/start overhead for every batch.
 * This proves serial capacity/queue policy only, not RF throughput or MCU time. */
static void load_case(unsigned tag_rate,unsigned duration,bool overload) {
    av2_queue_t q={0};
    const uint64_t end=(uint64_t)duration*1000000u;
    uint64_t tag_at=0,ref_at=0,beat_at=1000000,dma_at=UINT64_MAX,t=0;
    uint32_t tag=0,ref=0,beat=0,controls_dropped=0,emitted=0,last=0;
    while (t<end || av2_queue_used(&q)) {
        uint64_t next=dma_at;
        if (tag_at<end && tag_at<next) next=tag_at;
        if (ref_at<end && ref_at<next) next=ref_at;
        if (beat_at<end && beat_at<next) next=beat_at;
        if (next==UINT64_MAX) break;
        t=next;
        if (t==dma_at) {
            for (unsigned i=0;i<q.inflight;i++) {
                const uint8_t *r=q.records[(q.tail+i)&255];
                assert(av2_valid(r));
                uint32_t serial=av2_wire_get32(r+4);
                if (emitted++) assert(serial>last);
                last=serial;
            }
            av2_queue_complete(&q); dma_at=UINT64_MAX;
        }
        if (t==tag_at && t<end) {
            (void)av2_queue_push(&q,AV2_U3,1+(tag%5000),tag,tag,NULL);
            tag_at=(uint64_t)(++tag)*1000000u/tag_rate;
        }
        if (t==ref_at && t<end) {
            if (!av2_queue_push(&q,AV2_REF_TX,0,ref,ref,NULL)) controls_dropped++;
            ref_at=(uint64_t)(++ref)*100000u;
        }
        if (t==beat_at && t<end) {
            if (!av2_queue_push(&q,AV2_HEALTH,0,++beat,0,NULL)) controls_dropped++;
            beat_at+=1000000u;
        }
        unsigned n=av2_queue_start(&q);
        if (n) dma_at=t+(uint64_t)n*320u+10u;
    }
    assert(tag==duration*tag_rate && ref==duration*10u);
    assert(controls_dropped==0);
    assert(q.sent+q.losses==q.serial);
    assert((q.losses!=0)==overload);
    printf("UART model: %u tag/s + 10 ref/s, %us: attempted=%"PRIu32" sent=%"PRIu32" lost=%"PRIu32" high_water=%"PRIu32" control_lost=%"PRIu32"\n",
           tag_rate,duration,q.serial,q.sent,q.losses,q.high_water,controls_dropped);
}
static void test_time(void) {
    assert(AV2_BEACON_STEP==24960000u && AV2_TX_LEAD==149760u && AV2_TX_MIN_LEAD==37440u);
    assert(av2_until(10,UINT32_MAX-9u)==20);
    assert(av2_until(UINT32_MAX-9u,10)==-20);
    uint32_t target=0xfff00000u;
    for (unsigned i=0;i<1000;i++) {
        uint32_t before=target-AV2_TX_LEAD;
        assert(av2_until(target,before)==AV2_TX_LEAD);
        target+=AV2_BEACON_STEP;
    }
}
int main(void) {
    test_frames(); test_queue(); test_time();
    load_case(400,60,false);
    load_case(3000,10,false);
    load_case(5000,10,true);
    puts("radio parser, queue, wrap and UART load tests passed");
    return 0;
}

