#include "indicator.h"

static uint32_t elapsed(uint32_t now, uint32_t then)
{
    return now - then;
}

static void schedule(indicator_output_t *out, uint32_t delay)
{
    if (delay != 0 && (out->next_delay_ms == 0 || delay < out->next_delay_ms)) {
        out->next_delay_ms = delay;
    }
}

void indicator_init(indicator_state_t *state)
{
    *state = (indicator_state_t){0};
}

indicator_output_t indicator_update(indicator_state_t *state, const indicator_input_t *in)
{
    indicator_output_t out = {0};
    uint32_t pg_age;
    uint32_t stat_age;
    bool good_input;
    bool new_dock = in->pg_n_low && (!state->initialized || !state->last_pg_low);
    bool valid_voltage;
    bool valid_pack;
    uint32_t stable_age;
    bool ts_fresh = false;
    bool ts_good = false;
    bool low_allowed;

    if (!state->initialized) {
        state->initialized = true;
        state->last_pg_low = in->pg_n_low;
        state->last_stat_low = in->stat_n_low;
        state->pg_since_ms = in->now_ms;
        state->stat_since_ms = in->now_ms;
    }
    if (in->pg_n_low != state->last_pg_low) {
        state->last_pg_low = in->pg_n_low;
        state->pg_since_ms = in->now_ms;
        state->saw_charging = false;
    }
    if (in->stat_n_low != state->last_stat_low) {
        /* A sub-qualification phase is consistent with the charger's 1 Hz
         * fault blink. Do not let an earlier charge prove a later high phase. */
        if (elapsed(in->now_ms, state->stat_since_ms) < INDICATOR_STATUS_STABLE_MS) {
            state->saw_charging = false;
        }
        state->last_stat_low = in->stat_n_low;
        state->stat_since_ms = in->now_ms;
    }

    pg_age = elapsed(in->now_ms, state->pg_since_ms);
    stat_age = elapsed(in->now_ms, state->stat_since_ms);
    stable_age = pg_age < stat_age ? pg_age : stat_age;
    good_input = in->pg_n_low && pg_age >= INDICATOR_STATUS_STABLE_MS;
    valid_voltage = in->battery_mv_valid &&
                    in->battery_mv >= 2500 && in->battery_mv <= 4400;
    if (in->pack_service_reset || !valid_voltage) {
        state->pack_evidence = false;
        state->battery_only_qualifying = false;
    } else if (in->confirmed_fitted_pack) {
        state->pack_evidence = true;
    }
    if (!state->pack_evidence && !in->pg_n_low && valid_voltage &&
        in->battery_resting && !in->pack_service_reset) {
        if (!state->battery_only_qualifying) {
            state->battery_only_qualifying = true;
            state->battery_only_since_ms = in->now_ms;
        }
        {
            uint32_t battery_age = elapsed(in->now_ms, state->battery_only_since_ms);
            if (battery_age >= INDICATOR_STATUS_STABLE_MS) {
                state->pack_evidence = true;
            } else {
                schedule(&out, INDICATOR_STATUS_STABLE_MS - battery_age);
            }
        }
    } else {
        state->battery_only_qualifying = false;
    }
    valid_pack = state->pack_evidence && valid_voltage;
    /* A full pack can be returned to the dock with no new charging interval.
     * Require prior battery-only evidence or an explicit commissioning event. */
    if (new_dock) {
        state->docked_full_candidate = valid_pack &&
            (state->rested_full || in->confirmed_fitted_pack);
    }
    if (in->pg_n_low || !valid_pack) {
        state->rested_full = false;
    } else if (in->battery_resting) {
        state->rested_full = in->battery_mv >= INDICATOR_DOCK_FULL_MV &&
                             in->battery_mv <= INDICATOR_FULL_MAX_MV;
    }
    if (!valid_pack || !in->pg_n_low || in->stat_n_low ||
        in->battery_mv < INDICATOR_DOCK_FULL_MV || in->battery_mv > INDICATOR_FULL_MAX_MV) {
        state->docked_full_candidate = false;
    }

    /* Never carry a charging sample across a STAT transition. A shorted TS
     * input can stop charging and release STAT just like termination. */
    if (in->pg_n_low) {
        if (stable_age < INDICATOR_TS_SETTLE_MS) {
            schedule(&out, INDICATOR_TS_SETTLE_MS - stable_age);
        } else {
            uint32_t age = elapsed(in->now_ms, in->ts_sample_ms);
            ts_fresh = in->ts_sense_valid && age <= INDICATOR_TS_MAX_AGE_MS &&
                       age <= stable_age - INDICATOR_TS_SETTLE_MS;
            /* Refresh before expiry to avoid a periodic dark gap on D1. */
            out.request_ts_sample = !ts_fresh || age >= INDICATOR_TS_REFRESH_MS;
            if (ts_fresh) {
                uint32_t deadline = out.request_ts_sample ?
                    INDICATOR_TS_MAX_AGE_MS + 1u : INDICATOR_TS_REFRESH_MS;
                schedule(&out, deadline - age);
            }
        }
        ts_good = ts_fresh && in->ts_sense_mv >= INDICATOR_TS_MIN_MV &&
                  in->ts_sense_mv <= INDICATOR_TS_MAX_MV;
    }
    if (state->ts_missing &&
        elapsed(in->now_ms, state->ts_missing_since_ms) > INDICATOR_TS_MISSING_GRACE_MS) {
        state->saw_charging = false;
        state->docked_full_candidate = false;
    }
    if (in->pg_n_low && !ts_fresh) {
        if (!state->ts_missing) {
            state->ts_missing = true;
            state->ts_missing_since_ms = in->now_ms;
        }
        uint32_t missing_age = elapsed(in->now_ms, state->ts_missing_since_ms);
        if (missing_age <= INDICATOR_TS_MISSING_GRACE_MS)
            schedule(&out, INDICATOR_TS_MISSING_GRACE_MS + 1u - missing_age);
    } else {
        state->ts_missing = false;
    }
    /* Missing ADC data blanks D1 immediately, but a brief failed conversion
     * need not erase a previously observed charge-complete transition. An
     * out-of-window, measured TS value is a real inhibit and erases it. */
    if (!in->pg_n_low || !valid_pack || (ts_fresh && !ts_good)) {
        state->saw_charging = false;
    }

    if (ts_fresh && !ts_good) {
        state->docked_full_candidate = false;
    }

    /* User feedback belongs to D2. It never borrows D1 charger colors. */
    out.user_red = in->user_red;
    out.user_green = in->user_green;
    out.user_blue = in->user_blue;

    if (in->battery_resting && valid_voltage) {
        if (in->battery_mv < INDICATOR_LOW_ENTER_MV) {
            state->low_latched = true;
        } else if (in->battery_mv >= INDICATOR_LOW_EXIT_MV) {
            state->low_latched = false;
        }
    }
    if (!state->low_latched) {
        state->pulse_clock_started = false;
    }

    if (in->pg_n_low && !good_input) {
        schedule(&out, INDICATOR_STATUS_STABLE_MS - pg_age);
    }
    if (good_input && valid_pack && ts_good) {
        if (stat_age < INDICATOR_STATUS_STABLE_MS) {
            schedule(&out, INDICATOR_STATUS_STABLE_MS - stat_age);
        } else if (in->stat_n_low) {
            state->saw_charging = true;
            out.charge_red = true;
        } else if (state->saw_charging && in->battery_mv >= INDICATOR_FULL_MIN_MV &&
                   in->battery_mv <= INDICATOR_FULL_MAX_MV) {
            out.charge_green = true;
        } else if (state->docked_full_candidate) {
            if (pg_age < INDICATOR_DOCK_FULL_WAIT_MS) {
                schedule(&out, INDICATOR_DOCK_FULL_WAIT_MS - pg_age);
            } else if (elapsed(in->ts_sample_ms, state->pg_since_ms) < INDICATOR_DOCK_FULL_WAIT_MS) {
                /* The caller also refreshes pack voltage with every TS sample. */
                out.request_ts_sample = true;
            } else {
                out.charge_green = true;
            }
        }
    }

    /* Battery warning never overrides a valid dock input. */
    low_allowed = !in->pg_n_low && valid_pack && in->battery_resting &&
                  state->low_latched;
    if (!low_allowed) {
        return out;
    }

    if (!state->pulse_clock_started) {
        state->pulse_clock_started = true;
        state->pulse_start_ms = in->now_ms;
    }
    {
        uint32_t phase = elapsed(in->now_ms, state->pulse_start_ms) % INDICATOR_LOW_PERIOD_MS;
        out.charge_red = phase < INDICATOR_LOW_PULSE_MS;
        schedule(&out, phase < INDICATOR_LOW_PULSE_MS ?
                 INDICATOR_LOW_PULSE_MS - phase : INDICATOR_LOW_PERIOD_MS - phase);
    }
    return out;
}
