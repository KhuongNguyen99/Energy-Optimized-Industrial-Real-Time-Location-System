#include "bridge_core.h"
#include "../common/wire.h"
#include <string.h>

_Static_assert((BR_QUEUE_SIZE & (BR_QUEUE_SIZE - 1)) == 0, "power of two queue");

static void put32(uint8_t *p, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i) p[i] = (uint8_t)(value >> (8 * i));
}

void br_init(br_state *s, uint16_t anchor_id, uint32_t session) {
    memset(s, 0, sizeof(*s));
    s->anchor_id = anchor_id;
    s->session = session;
}

void br_feed(br_state *s, uint8_t byte, uint32_t now_us) {
    s->candidate[s->used++] = byte;
    /* Keep every possible A2 alignment, including overlapping sync markers. */
    while (s->used && (s->candidate[0] != 'A' ||
           (s->used > 1 && s->candidate[1] != '2'))) {
        memmove(s->candidate, s->candidate + 1, --s->used);
    }
    if (s->used != BR_RECORD_BYTES) return;
    if (av2_valid(s->candidate)) {
        if ((uint32_t)(s->head - s->tail) < BR_QUEUE_SIZE) {
            br_entry *e = &s->queue[s->head & (BR_QUEUE_SIZE - 1)];
            memcpy(e->data, s->candidate, BR_RECORD_BYTES);
            e->arrived_us = now_us;
            ++s->head;
        } else {
            ++s->queue_losses;  /* Drop newest; preserve order of older records. */
        }
        s->used = 0;
    } else {
        ++s->bad_frames;
        memmove(s->candidate, s->candidate + 1, --s->used);
    }
}

void br_uart_error(br_state *s) {
    ++s->uart_errors;
    s->used = 0;
}

size_t br_packet(br_state *s, uint32_t now_us, uint8_t out[BR_PACKET_BYTES]) {
    uint32_t pending = s->head - s->tail;
    if (!pending) return 0;
    if (pending < BR_BATCH_MAX &&
        (uint32_t)(now_us - s->queue[s->tail & (BR_QUEUE_SIZE - 1)].arrived_us)
            < BR_BATCH_US) return 0;
    uint8_t count = (uint8_t)(pending < BR_BATCH_MAX ? pending : BR_BATCH_MAX);
    memcpy(out, "AV2D", 4);
    out[4] = (uint8_t)s->anchor_id;
    out[5] = (uint8_t)(s->anchor_id >> 8);
    out[6] = count;
    out[7] = 1;
    put32(out + 8, s->session);
    put32(out + 12, s->packet_sequence++);
    put32(out + 16, s->bad_frames);
    put32(out + 20, s->queue_losses);
    put32(out + 24, s->network_losses);
    put32(out + 28, s->uart_errors);
    for (unsigned i = 0; i < count; ++i) {
        memcpy(out + BR_HEADER_BYTES + i * BR_RECORD_BYTES,
               s->queue[s->tail & (BR_QUEUE_SIZE - 1)].data, BR_RECORD_BYTES);
        ++s->tail;
    }
    return BR_HEADER_BYTES + count * BR_RECORD_BYTES;
}

void br_network_loss(br_state *s, uint8_t count) { s->network_losses += count; }
