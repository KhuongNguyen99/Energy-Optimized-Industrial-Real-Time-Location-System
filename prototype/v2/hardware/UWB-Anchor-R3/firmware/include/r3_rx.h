#ifndef R3_RX_H
#define R3_RX_H
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define R3_QUEUE_CAPACITY 1024u
#define R3_HEADER_BYTES 32u
#define R3_RECORD_BYTES 40u
#define R3_MAX_RECORDS 29u
#define R3_PACKET_BYTES (R3_HEADER_BYTES + R3_MAX_RECORDS * R3_RECORD_BYTES)
#define R3_TIMESTAMP_MASK UINT64_C(0xffffffffff)
enum {
    R3_RX_VALID=1, R3_REFERENCE=2, R3_REFERENCE_VALID=4,
    R3_STS_VALID=8, R3_PHASE_VALID=16, R3_MOTION_VALID=32, R3_BENCH=64
};
typedef struct {
    uint64_t rx_timestamp;
    uint32_t tag_id, sequence, reference_sequence, status;
    uint16_t flags;
    int16_t sts_quality, pdoa_q11;
    uint8_t channel, motion[6];
} r3_record_t;
typedef struct {
    uint32_t accepted, invalid, queue_drops, packets_built, packets_sent;
    uint32_t network_errors, network_records_lost, packet_sequence_wraps;
    uint32_t queue_high_water;
} r3_counters_t;
typedef struct {
    /* Exactly one producer and one consumer. Init before either starts. */
    r3_record_t records[R3_QUEUE_CAPACITY];
    _Atomic uint32_t head, tail;
    _Atomic uint32_t accepted, invalid, queue_drops, packets_built, packets_sent;
    _Atomic uint32_t network_errors, network_records_lost, packet_sequence_wraps;
    _Atomic uint32_t queue_high_water;
    uint32_t anchor_id, session_id, packet_sequence;
    uint16_t pending_count;
} r3_context_t;

void r3_init(r3_context_t *ctx, uint32_t anchor_id, uint32_t session_id);
/* Single producer, task context. Never calls networking or allocates memory. */
bool r3_submit(r3_context_t *ctx, const r3_record_t *record);
/* Current tdoa U2 PSDU excluding the two FCS bytes. Caller supplies hardware metadata. */
bool r3_ingest_bench(r3_context_t *ctx, const uint8_t *psdu, size_t len,
                     const r3_record_t *metadata);
/* Single consumer. Zero means empty, too-small buffer or prior packet unresolved. */
size_t r3_build_packet(r3_context_t *ctx, uint8_t *out, size_t capacity);
/* Resolve each nonzero build once, even on network failure. No automatic retry. */
void r3_note_send(r3_context_t *ctx, bool success);
/* Diagnostic snapshot is race-free, individual fields may reflect different instants. */
void r3_counters(const r3_context_t *ctx, r3_counters_t *out);
#endif
