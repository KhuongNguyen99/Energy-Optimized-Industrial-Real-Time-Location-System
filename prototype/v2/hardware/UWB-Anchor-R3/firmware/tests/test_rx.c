#include "r3_rx.h"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>

static r3_context_t c;
static uint8_t packet[R3_PACKET_BYTES];
static uint64_t get(const uint8_t *p, unsigned n) {
    uint64_t v=0; while(n--) v=(v<<8)|*p++; return v;
}
static r3_record_t record(uint32_t id, uint32_t seq) {
    return (r3_record_t){.tag_id=id,.sequence=seq,.channel=5,
        .rx_timestamp=(UINT64_C(0xff12345678)+seq)&R3_TIMESTAMP_MASK,.flags=R3_RX_VALID};
}
static unsigned drain(bool success) {
    unsigned total=0; size_t n;
    while((n=r3_build_packet(&c,packet,sizeof(packet)))) {
        unsigned count=(unsigned)get(packet+20,2);
        assert(n==32+count*40 && n<=1192 && count<=29);
        assert(!r3_build_packet(&c,packet,sizeof(packet)));
        total+=count; r3_note_send(&c,success);
    }
    return total;
}
static void wire(void) {
    r3_init(&c,0x01020304,0x11223344);
    r3_record_t r={.tag_id=0x89abcdef,.sequence=0x10203040,
        .rx_timestamp=UINT64_C(0xabcdef0123),.channel=9,.flags=0x3d,
        .status=0x55667788,.sts_quality=-2,.pdoa_q11=-4096,
        .reference_sequence=0x87654321,.motion={1,2,3,7,0x34,0x12}};
    assert(r3_submit(&c,&r));
    assert(!r3_build_packet(&c,packet,71));
    assert(r3_build_packet(&c,packet,sizeof(packet))==72);
    assert(memcmp(packet,"R3RX\x01\x20\x28\0",8)==0);
    assert(get(packet+8,4)==0x01020304 && get(packet+12,4)==0x11223344);
    assert(get(packet+16,4)==0 && get(packet+20,2)==1);
    assert(get(packet+32,4)==r.tag_id && get(packet+36,4)==r.sequence);
    assert(get(packet+40,5)==r.rx_timestamp && packet[45]==9);
    assert(get(packet+46,2)==0x3d && get(packet+48,4)==r.status);
    assert(get(packet+52,2)==65534 && get(packet+54,2)==61440);
    assert(get(packet+56,4)==r.reference_sequence && memcmp(packet+60,r.motion,6)==0);
    for(unsigned i=66;i<72;i++) assert(packet[i]==0);
    FILE *f=fopen("golden.hex","r");
    assert(f);
    for(unsigned i=0;i<72;i++) { unsigned v; assert(fscanf(f,"%2x",&v)==1); assert(packet[i]==v); }
    fclose(f);
    r3_note_send(&c,true);
}
static void bench(void) {
    r3_init(&c,1,1);
    uint8_t tag[]={0xc5,0x78,0xb7,2,0x78,0x56,0x34,0x12,'U','2',0xff,2,3,7,0x34,0x12};
    r3_record_t m=record(999,999); m.reference_sequence=88;
    assert(r3_ingest_bench(&c,tag,sizeof(tag),&m));
    assert(r3_build_packet(&c,packet,sizeof(packet))==72);
    assert(get(packet+32,4)==1 && get(packet+36,4)==0x12345678);
    assert(get(packet+56,4)==88 && memcmp(packet+60,tag+10,6)==0);
    assert((get(packet+46,2)&(R3_BENCH|R3_MOTION_VALID))==96);
    r3_note_send(&c,true);
    tag[3]=3; assert(r3_ingest_bench(&c,tag,sizeof(tag),&m)); assert(drain(true)==1);
    tag[3]=0; assert(r3_ingest_bench(&c,tag,10,&m));
    assert(r3_build_packet(&c,packet,sizeof(packet))==72);
    assert(get(packet+32,4)==0 && get(packet+56,4)==0x12345678);
    assert(get(packet+46,2)&R3_REFERENCE); r3_note_send(&c,true);
    for(size_t n=0;n<18;n++) if(n!=10) assert(!r3_ingest_bench(&c,tag,n,&m));
    tag[0]=0; assert(!r3_ingest_bench(&c,tag,10,&m)); tag[0]=0xc5;
    tag[1]++; assert(!r3_ingest_bench(&c,tag,10,&m)); tag[1]--;
    tag[9]='1'; assert(!r3_ingest_bench(&c,tag,10,&m));
    m.flags=R3_RX_VALID|R3_PHASE_VALID; assert(!r3_submit(&c,&m));
    m.flags=0; assert(!r3_submit(&c,&m));
    m.flags=R3_RX_VALID; m.rx_timestamp=UINT64_C(1)<<40; assert(!r3_submit(&c,&m));
    m.rx_timestamp=1; m.channel=7; assert(!r3_submit(&c,&m));
    assert(!r3_submit(&c,NULL)); assert(!r3_ingest_bench(&c,NULL,10,&m));
}
static void overflow_wrap(void) {
    r3_init(&c,1,2);
    atomic_store(&c.head,UINT32_MAX-50); atomic_store(&c.tail,UINT32_MAX-50);
    c.packet_sequence=UINT32_MAX;
    for(unsigned i=0;i<1500;i++) { r3_record_t r=record(i,i); assert(r3_submit(&c,&r)==(i<1024)); }
    assert(r3_build_packet(&c,packet,sizeof(packet))==1192);
    assert(get(packet+16,4)==UINT32_MAX && get(packet+24,4)==476);
    for(unsigned i=0;i<29;i++) assert(get(packet+32+40*i,4)==i);
    r3_note_send(&c,false);
    assert(r3_build_packet(&c,packet,sizeof(packet))==1192);
    assert(get(packet+16,4)==0 && get(packet+28,4)==1);
    r3_note_send(&c,true); assert(drain(true)==966);
    r3_counters_t s; r3_counters(&c,&s);
    assert(s.accepted==1024 && s.queue_drops==476 && s.queue_high_water==1024);
    assert(s.packet_sequence_wraps==1 && s.network_errors==1 && s.network_records_lost==29);
    r3_record_t r=record(UINT32_MAX,UINT32_MAX); assert(r3_submit(&c,&r));
    r.sequence=0; r.rx_timestamp=0; assert(r3_submit(&c,&r)); assert(drain(true)==2);
}
static void schedule(unsigned rate,unsigned population) {
    r3_init(&c,4,9);
    unsigned submitted=0,consumed=0;
    /* Logical 10 seconds. Sender pause 200 ms simulates bounded backlog. */
    for(unsigned ms=0;ms<10000;ms++) {
        unsigned due=((ms+1)*rate)/1000-(ms*rate)/1000;
        for(unsigned i=0;i<due;i++) {
            r3_record_t r=record(1+submitted%population,0x10000+submitted);
            assert(r3_submit(&c,&r)); submitted++;
        }
        if(ms%100==0) { r3_record_t r=record(0,ms/100); r.flags|=R3_REFERENCE; assert(r3_submit(&c,&r)); }
        if(ms%10==0 && !(ms>=300 && ms<500)) consumed+=drain(true);
    }
    consumed+=drain(true);
    assert(consumed==rate*10+100);
    r3_counters_t s; r3_counters(&c,&s); assert(s.queue_drops==0);
    printf("PASS logical %u blinks/s + 10 references/s, %u identities, %u records, 200 ms pause\n",rate,population,consumed);
}
static void *producer(void *unused) {
    (void)unused;
    for(uint32_t i=0;i<100000;i++) {
        r3_record_t r=record(i%5000+1,i);
        while(!r3_submit(&c,&r)) sched_yield();
    }
    return NULL;
}
static void concurrent(void) {
    r3_init(&c,1,1); pthread_t thread;
    assert(!pthread_create(&thread,NULL,producer,NULL));
    uint32_t expected=0;
    while(expected<100000) {
        size_t n=r3_build_packet(&c,packet,sizeof(packet));
        if(!n) { sched_yield(); continue; }
        for(unsigned i=0;i<get(packet+20,2);i++) {
            uint8_t *p=packet+32+40*i;
            assert(get(p,4)==expected%5000+1 && get(p+4,4)==expected);
            assert(get(p+8,5)==((UINT64_C(0xff12345678)+expected)&R3_TIMESTAMP_MASK)); expected++;
        }
        r3_note_send(&c,true);
    }
    assert(!pthread_join(thread,NULL));
    printf("PASS concurrent SPSC 100000 records, 5000 identities, exact ordering\n");
}
int main(void) {
    wire(); bench(); overflow_wrap(); schedule(400,1000); schedule(2000,5000); concurrent();
    printf("PASS wire, bench parsing, invalid frames, queue overflow/recovery, sequence wrap and send loss\n");
    printf("Context bytes %zu, record RAM bytes %zu, maximum UDP payload %u\n",sizeof(c),sizeof(r3_record_t),R3_PACKET_BYTES);
    return 0;
}
