#pragma once
#include "config.h"
#include "../common/wire.h"
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

_Static_assert((AV2_QUEUE_RECORDS & (AV2_QUEUE_RECORDS-1u))==0,"ring must be power of two");
_Static_assert(AV2_DMA_BATCH<=AV2_QUEUE_RECORDS,"DMA batch exceeds ring");
_Static_assert(AV2_RECORD_BYTES==AV2_SIZE,"wire record size mismatch");
typedef struct {
    uint8_t records[AV2_QUEUE_RECORDS][AV2_RECORD_BYTES];
    uint32_t head, tail, serial;
    uint32_t losses, high_water, sent;
    uint16_t inflight;
} av2_queue_t;

/* Caller serializes producer and DMA completion. Inflight records stay owned
 * by DMA until ENDTX; no overwrite, including wrap and a full ring. */
static inline uint32_t av2_queue_used(const av2_queue_t *q) { return q->head-q->tail; }
static inline bool av2_queue_push(av2_queue_t *q, uint8_t kind, uint32_t source,
                                  uint32_t seq, uint64_t stamp, const uint8_t *motion) {
    const uint32_t serial=q->serial++;
    const uint32_t used=av2_queue_used(q);
    const bool tag=(kind==AV2_U2 || kind==AV2_U3);
    if (used>=AV2_QUEUE_RECORDS || (tag && used>=AV2_QUEUE_RECORDS-AV2_QUEUE_RESERVED)) {
        q->losses++;
        return false;
    }
    av2_encode(q->records[q->head & (AV2_QUEUE_RECORDS-1u)],kind,AV2_CHANNEL,
               serial,source,seq,stamp,motion,(uint16_t)q->losses,AV2_DOMAIN);
    q->head++;
    if (used+1u>q->high_water) q->high_water=used+1u;
    return true;
}
static inline unsigned av2_queue_start(av2_queue_t *q) {
    if (q->inflight) return 0;
    unsigned count=av2_queue_used(q);
    const unsigned contiguous=AV2_QUEUE_RECORDS-(q->tail & (AV2_QUEUE_RECORDS-1u));
    if (count>contiguous) count=contiguous;
    if (count>AV2_DMA_BATCH) count=AV2_DMA_BATCH;
    q->inflight=(uint16_t)count;
    return count;
}
static inline void av2_queue_complete(av2_queue_t *q) {
    q->tail+=q->inflight;
    q->sent+=q->inflight;
    q->inflight=0;
}

