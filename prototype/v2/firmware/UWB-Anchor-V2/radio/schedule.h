#pragma once
#include <stdint.h>
/* DW system time high word: 249600 ticks/ms; wraps every ~17.2 s. */
#define AV2_HI_TICKS_MS 249600u
#define AV2_BEACON_STEP (100u*AV2_HI_TICKS_MS)
/* Use the exact rational conversion, not truncating ticks/us. */
#define AV2_TX_LEAD ((600u*AV2_HI_TICKS_MS)/1000u)
#define AV2_TX_MIN_LEAD ((150u*AV2_HI_TICKS_MS)/1000u)
static inline int32_t av2_until(uint32_t deadline,uint32_t now) { return (int32_t)(deadline-now); }

