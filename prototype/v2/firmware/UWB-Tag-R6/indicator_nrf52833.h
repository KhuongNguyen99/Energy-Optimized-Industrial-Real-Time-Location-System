#ifndef UWB_TAG_R6_INDICATOR_NRF52833_H
#define UWB_TAG_R6_INDICATOR_NRF52833_H

#include <stdbool.h>
#include "indicator.h"

/* DWM3001C carrier routing; override at build time if the board changes. */
#ifndef IND_D1_RED_PIN
#define IND_D1_RED_PIN 12u
#endif
#ifndef IND_D1_GREEN_PIN
#define IND_D1_GREEN_PIN 4u
#endif
#ifndef IND_D2_RED_PIN
#define IND_D2_RED_PIN 11u
#endif
#ifndef IND_D2_GREEN_PIN
#define IND_D2_GREEN_PIN 8u
#endif
#ifndef IND_D2_BLUE_PIN
#define IND_D2_BLUE_PIN 13u
#endif
#ifndef IND_PG_N_PIN
#define IND_PG_N_PIN 6u
#endif
#ifndef IND_STAT_N_PIN
#define IND_STAT_N_PIN 14u
#endif
#ifndef IND_TS_SENSE_PIN
#define IND_TS_SENSE_PIN 5u
#endif

void indicator_nrf52833_init(void);
void indicator_nrf52833_read(bool *pg_n_low, bool *stat_n_low);
void indicator_nrf52833_read_board_input(indicator_input_t *input);
bool indicator_nrf52833_store_ts_sample(indicator_input_t *input,
                                        int16_t raw_12bit, uint32_t sample_ms);
void indicator_nrf52833_apply(const indicator_output_t *output);

#endif
