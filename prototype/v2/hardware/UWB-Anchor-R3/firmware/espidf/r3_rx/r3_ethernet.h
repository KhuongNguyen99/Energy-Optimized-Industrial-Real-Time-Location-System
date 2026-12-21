#ifndef R3_ETHERNET_H
#define R3_ETHERNET_H
#include "r3_rx.h"
/* Call once at application startup after r3_init, before radio task starts.
 * Owns default event loop and netif initialization. IPv4 literal only.
 * Configuration errors abort at startup through ESP_ERROR_CHECK/assert.
 * Component targets ESP-IDF 5.3.2 on ESP32 WROOM, not WROVER.
 */
void r3_ethernet_start(r3_context_t *ctx, const char *destination_ipv4, uint16_t port);
#endif
