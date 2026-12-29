#include "../bridge_core.h"
#include "../../common/wire.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static br_state state;
static uint8_t out[BR_PACKET_BYTES];
static void record(uint8_t *r, uint32_t serial) {
    av2_encode(r, 2, 5, serial, 1 + serial % 5000, serial, 123456789,
               NULL, 0, 0xb7);
}
static void push(uint32_t serial, uint32_t t) {
    uint8_t r[32]; record(r, serial);
    for (unsigned i = 0; i < 32; ++i) br_feed(&state, r[i], t);
}
static void check_records(unsigned count, uint32_t first) {
    assert(out[6] == count && !memcmp(out, "AV2D", 4));
    for (unsigned i = 0; i < count; ++i) {
        uint8_t expected[32]; record(expected, first + i);
        assert(!memcmp(out + 32 + 32 * i, expected, 32));
    }
}

static void framing(void) {
    br_init(&state, 0x1234, 0x87654321);
    uint8_t r[32]; record(r, 1);
    /* Noise, overlapping A2 markers, CRC corruption, dropped and inserted
     * bytes must recover to the next complete record without forwarding junk. */
    const uint8_t noise[] = {0xff, 0, 'A', 'A', '2', 0};
    for (unsigned i = 0; i < sizeof(noise); ++i) br_feed(&state, noise[i], 0);
    for (unsigned i = 0; i < 32; ++i) br_feed(&state, r[i], 0);
    assert(br_packet(&state, 4999, out) == 0);
    assert(br_packet(&state, 5000, out) == 64);
    check_records(1, 1);
    assert(out[4] == 0x34 && out[5] == 0x12 && out[7] == 1);
    assert(av2_wire_get32(out + 8) == 0x87654321);
    assert(av2_wire_get32(out + 16) > 0);
    for (unsigned mode = 0; mode < 3; ++mode) {
        record(r, 900);
        if (mode == 0) r[15] ^= 1;
        for (unsigned i = 0; i < 32; ++i) {
            if (mode == 1 && i == 15) continue;
            if (mode == 2 && i == 15) br_feed(&state, 0x55, 10000);
            br_feed(&state, r[i], 10000);
        }
        push(2 + mode, 10000);
    }
    assert(br_packet(&state, 15000, out) == 128);
    check_records(3, 2);
    /* Hardware error invalidates a partial record; following record recovers. */
    for (unsigned i = 0; i < 10; ++i) br_feed(&state, r[i], 16000);
    br_uart_error(&state);
    push(5, 16000);
    assert(br_packet(&state, 21000, out) == 64);
    check_records(1, 5);
    assert(av2_wire_get32(out + 28) == 1);
}

static void bounded_queue(void) {
    br_init(&state, 1, 2);
    state.head = state.tail = UINT32_MAX - 100;
    for (unsigned i = 0; i < BR_QUEUE_SIZE + 73; ++i) push(i, 0);
    assert(state.head - state.tail == BR_QUEUE_SIZE);
    assert(state.queue_losses == 73);
    unsigned total = 0;
    while (br_packet(&state, 10000, out)) {
        check_records(out[6], total);
        total += out[6];
        assert(av2_wire_get32(out + 20) == 73);
    }
    assert(total == BR_QUEUE_SIZE);
    br_network_loss(&state, 40);
    push(42, UINT32_MAX - 1000);
    assert(br_packet(&state, 3998, out) == 0);
    assert(br_packet(&state, 3999, out) == 64);
    assert(av2_wire_get32(out + 24) == 40);
}

static void rate(unsigned per_second, unsigned seconds) {
    br_init(&state, 101, 123);
    unsigned sent = 0, packets = 0;
    uint32_t last_packet = 0;
    for (uint32_t serial = 0; serial < per_second * seconds; ++serial) {
        uint8_t r[32]; record(r, serial);
        uint32_t start = (uint32_t)((uint64_t)serial * 1000000 / per_second);
        /* Real wire occupancy: one byte/10us at 1 Mbaud, 8N1. */
        for (unsigned b = 0; b < 32; ++b) {
            uint32_t t = start + b * 10;
            br_feed(&state, r[b], t);
            /* Simulate one outstanding datagram taking 1ms to complete. */
            if ((uint32_t)(t - last_packet) >= 1000 && br_packet(&state, t, out)) {
                check_records(out[6], sent);
                assert(out[6] <= BR_BATCH_MAX);
                assert(av2_wire_get32(out + 12) == packets++);
                sent += out[6];
                last_packet = t;
            }
        }
    }
    while (br_packet(&state, seconds * 1000000 + 10000, out)) {
        check_records(out[6], sent);
        sent += out[6];
        ++packets;
    }
    assert(sent == per_second * seconds);
    assert(!state.queue_losses && !state.bad_frames && !state.network_losses);
    printf("PASS %u records/s for %us: %u records, %u datagrams, no local losses\n",
           per_second, seconds, sent, packets);
}

int main(void) {
    framing();
    bounded_queue();
    rate(411, 60);
    rate(2011, 60);
    puts("PASS framing recovery, FIFO overflow/order, counters, timer and index wrap");
}
