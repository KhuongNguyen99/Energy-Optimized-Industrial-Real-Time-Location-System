#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include "nrf.h"
#include "deca_device_api.h"
#include "deca_interface.h"
#include "motion.h"
#if ROLE < 1 || ROLE > 6
#error Select 1..4 for A1..A4 or 5..6 for T1..T2
#endif
typedef struct {
    uint8_t prefix[2], id, flags;
    uint32_t epoch, span, tag[2];
} report_t;
_Static_assert(sizeof(report_t)==20, "BLE record size");
typedef struct __attribute__((packed)) {
    uint8_t marker,seq,net,kind;
    uint32_t epoch;
    uint8_t signature[2];
} frame_t;
typedef struct {
    frame_t header;
    motion_record_t sample;
} tag_frame_t;
typedef struct {
    uint8_t prefix[2], id, present;
    uint32_t epoch;
    motion_record_t tag[2];
} motion_report_t;
_Static_assert(sizeof(frame_t)==10 && sizeof(tag_frame_t)==16, "UWB packet sizes");
_Static_assert(sizeof(motion_report_t)==20, "motion notification size");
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
void publish_motion(const motion_report_t *r);
bool radio_init(void);


unsigned read_frame(uint8_t *frame,unsigned capacity,uint64_t *ts);
