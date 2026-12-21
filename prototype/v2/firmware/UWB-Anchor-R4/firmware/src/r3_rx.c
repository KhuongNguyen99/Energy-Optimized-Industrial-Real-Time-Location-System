#include "r3_rx.h"
#include <limits.h>
#include <string.h>

_Static_assert(UINT_MAX == UINT32_MAX, "Requires 32-bit unsigned int");
#ifndef ESP_PLATFORM
_Static_assert(ATOMIC_INT_LOCK_FREE == 2, "Host must provide lock-free 32-bit atomics");
#else
/* ESP-IDF can route C11 atomics through its runtime on ESP32. Both owners
   execute in task context. No queue or counter operation belongs in an ISR. */
_Static_assert(sizeof(_Atomic uint32_t)==4, "Check ESP32 atomic layout");
#endif
_Static_assert((R3_QUEUE_CAPACITY & (R3_QUEUE_CAPACITY-1)) == 0, "Power of two queue");

static void inc(_Atomic uint32_t *v) {
    atomic_fetch_add_explicit(v, 1u, memory_order_relaxed);
}
static void be(uint8_t *p, uint64_t v, unsigned n) {
    while(n) { p[--n]=(uint8_t)v; v >>= 8; }
}
void r3_init(r3_context_t *c, uint32_t anchor, uint32_t session) {
    /* No memset of atomic objects or concurrent reinitialization. */
    atomic_init(&c->head,0); atomic_init(&c->tail,0);
    atomic_init(&c->accepted,0); atomic_init(&c->invalid,0);
    atomic_init(&c->queue_drops,0); atomic_init(&c->packets_built,0);
    atomic_init(&c->packets_sent,0); atomic_init(&c->network_errors,0);
    atomic_init(&c->network_records_lost,0); atomic_init(&c->packet_sequence_wraps,0);
    atomic_init(&c->queue_high_water,0);
    c->anchor_id=anchor; c->session_id=session; c->packet_sequence=0; c->pending_count=0;
}
bool r3_submit(r3_context_t *c, const r3_record_t *r) {
    if(!r || !(r->flags & R3_RX_VALID) || (r->flags & ~127u) ||
       ((r->flags & R3_PHASE_VALID) && !(r->flags & R3_STS_VALID)) ||
       r->rx_timestamp > R3_TIMESTAMP_MASK || (r->channel!=5 && r->channel!=9)) {
        inc(&c->invalid); return false;
    }
    uint32_t head=atomic_load_explicit(&c->head,memory_order_relaxed);
    uint32_t tail=atomic_load_explicit(&c->tail,memory_order_acquire);
    uint32_t depth=head-tail;
    if(depth>=R3_QUEUE_CAPACITY) { inc(&c->queue_drops); return false; }
    c->records[head & (R3_QUEUE_CAPACITY-1)]=*r;
    atomic_store_explicit(&c->head,head+1,memory_order_release);
    inc(&c->accepted);
    if(depth+1>atomic_load_explicit(&c->queue_high_water,memory_order_relaxed))
        atomic_store_explicit(&c->queue_high_water,depth+1,memory_order_relaxed);
    return true;
}
bool r3_ingest_bench(r3_context_t *c, const uint8_t *p, size_t n,
                     const r3_record_t *metadata) {
    if(!p || !metadata || (n!=10 && n!=16)) { inc(&c->invalid); return false; }
    uint32_t seq=(uint32_t)p[4] | (uint32_t)p[5]<<8 |
                 (uint32_t)p[6]<<16 | (uint32_t)p[7]<<24;
    if(p[0]!=0xc5 || p[1]!=(uint8_t)seq || p[2]!=0xb7 || p[8]!='U' || p[9]!='2' ||
       !((p[3]==0 && n==10) || ((p[3]==2 || p[3]==3) && n==16))) {
        inc(&c->invalid); return false;
    }
    r3_record_t r=*metadata;
    r.sequence=seq;
    r.flags=(uint16_t)((r.flags & ~(R3_REFERENCE|R3_MOTION_VALID)) | R3_BENCH);
    memset(r.motion,0,sizeof(r.motion));
    if(p[3]==0) {
        r.tag_id=0; r.flags|=R3_REFERENCE; r.reference_sequence=seq;
    } else {
        r.tag_id=(uint32_t)p[3]-1; r.flags|=R3_MOTION_VALID;
        memcpy(r.motion,p+10,sizeof(r.motion));
    }
    return r3_submit(c,&r);
}
static void encode(uint8_t *p, const r3_record_t *r) {
    memset(p,0,R3_RECORD_BYTES);
    be(p,r->tag_id,4); be(p+4,r->sequence,4); be(p+8,r->rx_timestamp,5);
    p[13]=r->channel; be(p+14,r->flags,2); be(p+16,r->status,4);
    be(p+20,(uint16_t)r->sts_quality,2); be(p+22,(uint16_t)r->pdoa_q11,2);
    be(p+24,r->reference_sequence,4);
    if(r->flags & R3_MOTION_VALID) memcpy(p+28,r->motion,6);
}
size_t r3_build_packet(r3_context_t *c, uint8_t *out, size_t capacity) {
    if(!out || capacity<R3_HEADER_BYTES+R3_RECORD_BYTES || c->pending_count) return 0;
    size_t limit=(capacity-R3_HEADER_BYTES)/R3_RECORD_BYTES;
    if(limit>R3_MAX_RECORDS) limit=R3_MAX_RECORDS;
    uint32_t tail=atomic_load_explicit(&c->tail,memory_order_relaxed);
    uint32_t head=atomic_load_explicit(&c->head,memory_order_acquire);
    uint32_t count=head-tail;
    if(count>limit) count=(uint32_t)limit;
    if(!count) return 0;
    memset(out,0,R3_HEADER_BYTES);
    memcpy(out,"R3RX",4); out[4]=1; out[5]=R3_HEADER_BYTES; out[6]=R3_RECORD_BYTES;
    be(out+8,c->anchor_id,4); be(out+12,c->session_id,4);
    be(out+16,c->packet_sequence,4); be(out+20,count,2);
    be(out+24,atomic_load_explicit(&c->queue_drops,memory_order_relaxed),4);
    be(out+28,atomic_load_explicit(&c->network_errors,memory_order_relaxed),4);
    for(uint32_t i=0;i<count;i++)
        encode(out+R3_HEADER_BYTES+i*R3_RECORD_BYTES,&c->records[(tail+i)&(R3_QUEUE_CAPACITY-1)]);
    atomic_store_explicit(&c->tail,tail+count,memory_order_release);
    if(++c->packet_sequence==0) inc(&c->packet_sequence_wraps);
    c->pending_count=(uint16_t)count;
    inc(&c->packets_built);
    return R3_HEADER_BYTES+count*R3_RECORD_BYTES;
}
void r3_note_send(r3_context_t *c, bool success) {
    if(!c->pending_count) return;
    if(success) inc(&c->packets_sent);
    else {
        inc(&c->network_errors);
        atomic_fetch_add_explicit(&c->network_records_lost,c->pending_count,memory_order_relaxed);
    }
    c->pending_count=0;
}
void r3_counters(const r3_context_t *c, r3_counters_t *s) {
#define SNAP(name) s->name=atomic_load_explicit(&c->name,memory_order_relaxed)
    SNAP(accepted); SNAP(invalid); SNAP(queue_drops); SNAP(packets_built); SNAP(packets_sent);
    SNAP(network_errors); SNAP(network_records_lost); SNAP(packet_sequence_wraps);
    SNAP(queue_high_water);
#undef SNAP
}
