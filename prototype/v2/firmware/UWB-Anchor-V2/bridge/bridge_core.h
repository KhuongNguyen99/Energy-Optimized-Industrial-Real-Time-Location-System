#ifndef AV2_BRIDGE_CORE_H
#define AV2_BRIDGE_CORE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define BR_RECORD_BYTES 32u
#define BR_HEADER_BYTES 32u
#define BR_BATCH_MAX 40u
#define BR_PACKET_BYTES (BR_HEADER_BYTES + BR_BATCH_MAX * BR_RECORD_BYTES)
#define BR_QUEUE_SIZE 1024u
#define BR_BATCH_US 5000u

typedef struct {
    uint8_t data[BR_RECORD_BYTES];
    uint32_t arrived_us;
} br_entry;

/* One UART IRQ producer and one main-loop consumer. The consumer masks the
 * UART IRQ briefly around br_packet(), never around any Ethernet operation. */
typedef struct {
    br_entry queue[BR_QUEUE_SIZE];
    uint32_t head, tail;
    uint8_t candidate[BR_RECORD_BYTES];
    uint8_t used;
    uint16_t anchor_id;
    uint32_t session, packet_sequence;
    uint32_t bad_frames, queue_losses, network_losses, uart_errors;
} br_state;

void br_init(br_state *s, uint16_t anchor_id, uint32_t session);
void br_feed(br_state *s, uint8_t byte, uint32_t now_us);
void br_uart_error(br_state *s);
/* Returns zero until oldest record is 5ms old or 40 records are queued.
 * Packet sequence increments for every removed batch, including failed sends. */
size_t br_packet(br_state *s, uint32_t now_us, uint8_t out[BR_PACKET_BYTES]);
void br_network_loss(br_state *s, uint8_t count);
#endif
