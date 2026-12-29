#ifndef UWB_TAG_R6_INDICATOR_H
#define UWB_TAG_R6_INDICATOR_H

#include <stdbool.h>
#include <stdint.h>

enum {
    INDICATOR_LOW_ENTER_MV = 3500,
    INDICATOR_LOW_EXIT_MV = 3600,
    INDICATOR_FULL_MIN_MV = 4100,
    INDICATOR_DOCK_FULL_MV = 4150,
    INDICATOR_DOCK_FULL_WAIT_MS = 5000,
    INDICATOR_FULL_MAX_MV = 4250,
    INDICATOR_LOW_PERIOD_MS = 10000,
    INDICATOR_LOW_PULSE_MS = 20,
    INDICATOR_STATUS_STABLE_MS = 1500,
    INDICATOR_TS_SETTLE_MS = 100,
    INDICATOR_TS_MIN_MV = 18,
    INDICATOR_TS_MAX_MV = 215,
    INDICATOR_TS_REFRESH_MS = 55000,
    INDICATOR_TS_MAX_AGE_MS = 60000,
    INDICATOR_TS_MISSING_GRACE_MS = 5000
};

typedef struct {
    uint32_t now_ms;                 /* monotonic clock, may wrap */
    bool pg_n_low;                   /* BQ25170 /PG, active low */
    bool stat_n_low;                 /* BQ25170 STAT, active low */
    bool battery_mv_valid;          /* measured cell voltage is trustworthy */
    bool battery_resting;           /* no charge/current transient during measurement */
    uint16_t battery_mv;
    bool confirmed_fitted_pack;     /* one-shot commissioning event, not a level */
    bool pack_service_reset;        /* removal/service event invalidates pack history */
    bool ts_sense_valid;            /* ADC sample of R19/R20 divided TS node */
    uint16_t ts_sense_mv;
    uint32_t ts_sample_ms;          /* timestamp of that ADC sample */
    bool user_red;
    bool user_green;
    bool user_blue;
} indicator_input_t;

typedef struct {
    bool charge_red;
    bool charge_green;
    bool user_red;
    bool user_green;
    bool user_blue;
    bool request_ts_sample;         /* sample after settle or refresh on charger */
    uint32_t next_delay_ms;         /* 0: no timer needed; rely on GPIO/application events */
} indicator_output_t;

typedef struct {
    bool initialized;
    bool last_pg_low;
    bool last_stat_low;
    uint32_t pg_since_ms;
    uint32_t stat_since_ms;
    bool saw_charging;
    bool rested_full;
    bool docked_full_candidate;
    bool ts_missing;
    uint32_t ts_missing_since_ms;
    bool pack_evidence;
    bool battery_only_qualifying;
    uint32_t battery_only_since_ms;
    bool low_latched;
    bool pulse_clock_started;
    uint32_t pulse_start_ms;
} indicator_state_t;

void indicator_init(indicator_state_t *state);
indicator_output_t indicator_update(indicator_state_t *state, const indicator_input_t *input);

#endif
