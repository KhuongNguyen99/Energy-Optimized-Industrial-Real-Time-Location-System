#pragma once
#include "config.h"
#include "protocol.h"
#include "nrf.h"
#include "deca_device_api.h"
#include "deca_interface.h"
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint32_t magic, role, boot_reset_reason, init_stage, device_id;
    uint32_t init_failures, spi_timeouts, rx_good, rx_invalid, rx_errors, rx_timeouts;
    uint32_t rx_rearm_failures, ref_tx, ref_missed, tx_timeouts;
    uint32_t uart_sent, uart_drops, uart_high_water, radio_ready;
    uint32_t max_rx_service_us, max_loop_us, radio_restarts;
} av2_diag_t;
extern volatile av2_diag_t av2_diag;
static inline uint32_t now_us(void) {
    NRF_TIMER2->TASKS_CAPTURE[0]=1;
    return NRF_TIMER2->CC[0];
}
void uart_init(void);
void uart_publish(uint8_t kind,uint32_t source,uint32_t seq,uint64_t stamp,const uint8_t *motion);
void uart_diagnostics(void);
bool radio_init(void);
bool radio_rearm(bool recover);
bool radio_bus_ok(void);
unsigned radio_read_frame(uint8_t frame[20],uint64_t *stamp);
uint32_t radio_time_hi(void);

