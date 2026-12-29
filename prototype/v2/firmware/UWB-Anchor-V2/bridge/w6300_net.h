#ifndef AV2_W6300_NET_H
#define AV2_W6300_NET_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
void net_init(uint32_t now);
/* Returns records in a previously submitted packet that failed locally. */
uint8_t net_poll(uint32_t now);
bool net_busy(void);
/* Copies bytes into the controller and starts SEND; never waits for ARP or
 * SENDOK. False means this packet was not submitted and must be counted lost. */
bool net_submit(uint8_t *packet, size_t length, uint32_t now);
#endif
