#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "nrf.h"
#include "deca_device_api.h"
#include "deca_interface.h"
#if ROLE < 1 || ROLE > 6
#error Select 1..4 for A1..A4 or 5..6 for T1..T2
#endif
typedef struct {
    uint8_t prefix[2], id, flags;
    uint32_t epoch, span, tag[2];
} report_t;
_Static_assert(sizeof(report_t)==20, "BLE record size");
extern volatile uint32_t diag[16];
static inline uint32_t now(void) {
    NRF_TIMER2->TASKS_CAPTURE[0] = 1;
    return NRF_TIMER2->CC[0];
}
static inline void led(unsigned pin, bool on) {
    if(on) NRF_P0->OUTCLR=1u<<pin; else NRF_P0->OUTSET=1u<<pin;
}
void ble_init(void);
void ble_poll(void);
void publish(report_t *r);
bool radio_init(void);


void read_frame(uint8_t *frame,unsigned count,uint64_t *ts);
