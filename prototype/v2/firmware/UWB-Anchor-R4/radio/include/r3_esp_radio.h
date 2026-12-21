#ifndef R3_ESP_RADIO_H
#define R3_ESP_RADIO_H
#include "r3_qm33120.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"

/* Run open, start, wait, service and close on one dedicated radio task. */
esp_err_t r3_esp_radio_open(uint32_t fast_hz, bool scope_verified);
bool r3_esp_radio_start(r3_qm_t *radio, r3_context_t *output,
                        const r3_qm_options_t *options);
void r3_esp_radio_wait(TickType_t timeout);
void r3_esp_radio_close(r3_qm_t *radio);
bool r3_esp_radio_transport_ok(void);
#endif
