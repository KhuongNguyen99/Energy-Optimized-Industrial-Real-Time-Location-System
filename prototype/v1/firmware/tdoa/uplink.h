#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "motion.h"

// On UWB the counter is a beacon index for A1 and an independent transmit
// sequence for each tag. They are never compared to one another.
typedef struct __attribute__((packed)) {
    uint8_t marker,seq,net,kind;
    uint32_t epoch;
    uint8_t signature[2];
} frame_t;
typedef struct {
    frame_t header;
    motion_record_t sample;
} tag_frame_t;

enum { BEACON=0, TAG1=2, TAG2=3 };
enum { SYNC_OK=1, HAS_T1=2, HAS_T2=4, RADIO_OK=8, DT_HIGH=16 };

// U2 sends a single blink per record. Both counters and the exact 33-bit
// timestamps fit the 20-byte ATT payload. Valid spans always have bit 32 set.
typedef struct {
    uint8_t prefix[2], id, flags;
    uint32_t sequence, beacon, span, dt;
} report_t;
typedef struct {
    uint8_t prefix[2], id, present;
    uint32_t epoch;
    motion_record_t tag[2];
} motion_report_t;
_Static_assert(sizeof(frame_t)==10 && sizeof(tag_frame_t)==16, "UWB packet sizes");
_Static_assert(sizeof(report_t)==20 && sizeof(motion_report_t)==20, "BLE packet sizes");

#define TICKS_MS 63897600ULL
#define MASK40 ((1ULL<<40)-1)
#define BURST_CAPACITY 10u
typedef struct {
    uint64_t timestamp;
    report_t time;
    motion_report_t motion;
} blink_t;
typedef struct {
    blink_t records[BURST_CAPACITY];
    unsigned count, pending;
    bool have_mark, paired;
    uint64_t start;
    uint32_t index, span_low;
} uplink_t;

bool uplink_frame_valid(const tag_frame_t *frame, unsigned size);
bool uplink_blink(uplink_t *u, uint8_t anchor, const tag_frame_t *frame, uint64_t stamp);
void uplink_mark(uplink_t *u, uint32_t index, uint64_t stamp);
void uplink_lost(uplink_t *u);
report_t uplink_heartbeat(const uplink_t *u, uint8_t anchor, bool radio_ok);
