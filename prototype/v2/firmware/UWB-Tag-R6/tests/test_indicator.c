#include "indicator.h"
#include <assert.h>
#include <stdio.h>

static indicator_input_t input(uint32_t now)
{
    indicator_input_t i = {0};
    i.now_ms = now;
    i.battery_mv_valid = true;
    i.battery_resting = true;
    i.battery_mv = 3800;
    return i;
}

static void test_battery_only_evidence_and_pulse(void)
{
    indicator_state_t s;
    indicator_input_t i = input(0);
    indicator_output_t o;
    indicator_init(&s);
    i.battery_mv = 3499;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 1500);
    i.now_ms = 1500;
    o = indicator_update(&s, &i);
    assert(o.charge_red && o.next_delay_ms == 20 && s.pack_evidence);
    i.now_ms = 1510;
    i.battery_resting = false; /* brief radio activity */
    o = indicator_update(&s, &i);
    assert(!o.charge_red);
    i.now_ms = 1525;
    i.battery_resting = true;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 9975);
    i.now_ms = 11500;
    o = indicator_update(&s, &i);
    assert(o.charge_red && o.next_delay_ms == 20);
    i.now_ms = 11501;
    i.battery_mv_valid = false;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && !s.pack_evidence);
    i.now_ms = 11502;
    i.battery_mv_valid = true;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 1500);
    i.now_ms = 13002;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 8498); /* period retained */
    i.now_ms = 21500;
    o = indicator_update(&s, &i);
    assert(o.charge_red);
    i.now_ms = 21501;
    i.battery_mv = 3600;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 0);
}

static void docked_charge(indicator_state_t *s, indicator_input_t *i)
{
    indicator_output_t o;
    indicator_init(s);
    *i = input(0);
    o = indicator_update(s, i); /* MCU has run from battery alone */
    assert(o.next_delay_ms == 1500);
    i->now_ms = 1500;
    indicator_update(s, i);
    assert(s->pack_evidence);
    i->now_ms = 2000;
    i->pg_n_low = true;
    i->stat_n_low = true;
    i->battery_resting = false;
    o = indicator_update(s, i);
    assert(!o.charge_red && o.next_delay_ms == 100);
    i->now_ms = 2100;
    o = indicator_update(s, i);
    assert(o.request_ts_sample && !o.charge_red);
    i->ts_sense_valid = true;
    i->ts_sense_mv = 100;
    i->ts_sample_ms = 2100;
    o = indicator_update(s, i);
    assert(!o.request_ts_sample && !o.charge_red);
    i->now_ms = 3500;
    o = indicator_update(s, i);
    assert(o.charge_red && !o.charge_green);
}

static void test_red_green_and_ts_grace(void)
{
    indicator_state_t s;
    indicator_input_t i;
    indicator_output_t o;
    docked_charge(&s, &i);
    i.now_ms = 4000;
    i.stat_n_low = false;
    i.battery_mv = 4200;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && !o.charge_green);
    i.now_ms = 4100;
    o = indicator_update(&s, &i);
    assert(o.request_ts_sample && !o.charge_green);
    i.ts_sample_ms = i.now_ms;
    indicator_update(&s, &i);
    i.now_ms = 5500;
    o = indicator_update(&s, &i);
    assert(o.charge_green && !o.charge_red);
    i.now_ms = 5600;
    i.ts_sense_valid = false;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && o.request_ts_sample);
    i.now_ms = 5650;
    i.ts_sense_valid = true;
    i.ts_sample_ms = 5650;
    o = indicator_update(&s, &i);
    assert(o.charge_green); /* brief ADC failure did not erase completion */
    i.now_ms = 5700;
    i.ts_sense_mv = 0; /* measured short, charger inhibited */
    i.ts_sample_ms = 5700;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && !s.saw_charging);
    i.now_ms = 5800;
    i.ts_sense_mv = 100;
    i.ts_sample_ms = 5800;
    o = indicator_update(&s, &i);
    assert(!o.charge_green); /* real TS inhibit requires new charge evidence */
}

static void test_dock_boot_commissioned_pack(void)
{
    indicator_state_t s;
    indicator_input_t i = input(0);
    indicator_output_t o;
    indicator_init(&s);
    i.pg_n_low = true;
    i.stat_n_low = true;
    i.confirmed_fitted_pack = true; /* one-shot physical assembly record */
    o = indicator_update(&s, &i);
    assert(s.pack_evidence && !o.charge_red);
    i.confirmed_fitted_pack = false;
    i.now_ms = 100;
    i.ts_sense_valid = true;
    i.ts_sense_mv = 100;
    i.ts_sample_ms = 100;
    indicator_update(&s, &i);
    i.now_ms = 1500;
    o = indicator_update(&s, &i);
    assert(o.charge_red);
    i.now_ms = 1600;
    i.pack_service_reset = true;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && !s.pack_evidence);
    i.pack_service_reset = false;
    i.now_ms = 1700;
    o = indicator_update(&s, &i);
    assert(!o.charge_red);
}

static void test_ts_window_and_fault(void)
{
    indicator_state_t s;
    indicator_input_t i;
    indicator_output_t o;
    docked_charge(&s, &i);
    i.now_ms = 3600;
    i.ts_sense_mv = 216; /* disconnected/open range */
    i.ts_sample_ms = 3600;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && !o.charge_green);
    i.now_ms = 3700;
    i.ts_sense_mv = 18;
    i.ts_sample_ms = 3700;
    o = indicator_update(&s, &i);
    assert(o.charge_red); /* valid inclusive lower bound */
    i.now_ms = 3800;
    i.ts_sense_mv = 215;
    i.ts_sample_ms = 3800;
    o = indicator_update(&s, &i);
    assert(o.charge_red); /* valid inclusive upper bound */
    for (unsigned n = 0; n < 6; ++n) {
        i.now_ms = 4000 + n * 500;
        i.stat_n_low = (n & 1u) != 0;
        o = indicator_update(&s, &i);
        assert(!o.charge_red && !o.charge_green);
    }
    i.now_ms = 7000;
    i.stat_n_low = false;
    i.battery_mv = 4200;
    o = indicator_update(&s, &i);
    assert(!o.charge_green); /* blink history cannot become full */
    i.now_ms = 8500;
    o = indicator_update(&s, &i);
    assert(!o.charge_green);
}

static void test_ts_staleness_and_unconfirmed_dock(void)
{
    indicator_state_t s;
    indicator_input_t i = input(0);
    indicator_output_t o;
    indicator_init(&s);
    i.pg_n_low = true;
    i.stat_n_low = true;
    indicator_update(&s, &i);
    i.now_ms = 100;
    i.ts_sense_valid = true;
    i.ts_sense_mv = 100;
    i.ts_sample_ms = 100;
    indicator_update(&s, &i);
    i.now_ms = 1500;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && !s.pack_evidence); /* no fictitious cell sensor */

    docked_charge(&s, &i);
    i.now_ms = 4000;
    i.stat_n_low = false;
    i.battery_mv = 4200;
    indicator_update(&s, &i);
    i.now_ms = 4100;
    o = indicator_update(&s, &i);
    assert(o.request_ts_sample && !o.charge_green);
    i.ts_sample_ms = i.now_ms;
    indicator_update(&s, &i);
    i.now_ms = 5500;
    o = indicator_update(&s, &i);
    assert(o.charge_green);
    i.now_ms = 59100; /* refresh before expiry, no dark gap */
    o = indicator_update(&s, &i);
    assert(o.charge_green && o.request_ts_sample && o.next_delay_ms == 5001);
    i.now_ms = 64101; /* more than 60 s after the 4100 ms TS sample */
    o = indicator_update(&s, &i);
    assert(!o.charge_green && o.request_ts_sample);
    i.now_ms = 69102;
    indicator_update(&s, &i);
    i.now_ms = 69103;
    i.ts_sample_ms = 69103;
    o = indicator_update(&s, &i);
    assert(!o.charge_green); /* prolonged missing TS erased charge history */
}

static void test_rgb_and_wrap(void)
{
    indicator_state_t s;
    indicator_input_t i = input(UINT32_MAX - 1600u);
    indicator_output_t o;
    indicator_init(&s);
    i.battery_mv = 3400;
    i.user_red = true;
    i.user_blue = true;
    indicator_update(&s, &i);
    i.now_ms = UINT32_MAX - 100u;
    o = indicator_update(&s, &i);
    assert(o.charge_red && o.user_red && o.user_blue && !o.user_green);
    i.now_ms = UINT32_MAX - 80u;
    o = indicator_update(&s, &i);
    assert(!o.charge_red && o.next_delay_ms == 9980);
}

static void test_transition_and_recharge(void)
{
    indicator_state_t s;
    indicator_input_t i;
    indicator_output_t o;
    docked_charge(&s, &i);
    i.now_ms = 4000;
    i.battery_mv = 4200;
    i.stat_n_low = false;
    indicator_update(&s, &i);
    i.now_ms = 5500;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && o.request_ts_sample); /* stale pre-edge TS */
    i.ts_sample_ms = i.now_ms;
    i.ts_sense_mv = 0;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && !s.saw_charging);

    docked_charge(&s, &i);
    i.now_ms = 4000;
    i.stat_n_low = false;
    indicator_update(&s, &i);
    i.ts_sample_ms = i.now_ms = 5500;
    i.battery_mv = 4099;
    o = indicator_update(&s, &i);
    assert(!o.charge_green);
    i.battery_mv = 4251;
    assert(!indicator_update(&s, &i).charge_green);
    i.battery_mv = 4200;
    for (unsigned mask=0; mask<8; ++mask) {
        i.user_red = mask & 1u;
        i.user_green = mask & 2u;
        i.user_blue = mask & 4u;
        o = indicator_update(&s, &i);
        assert(o.charge_green && !o.charge_red);
        assert(o.user_red==i.user_red && o.user_green==i.user_green && o.user_blue==i.user_blue);
    }
    i.stat_n_low = true;
    i.now_ms = 6000;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && !o.charge_red);
    i.ts_sample_ms = i.now_ms = 7500;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && o.charge_red);
    i.pg_n_low = false;
    o = indicator_update(&s, &i);
    assert(!o.charge_green && !o.charge_red);
}

static void test_full_redock(void)
{
    for (unsigned scenario=0; scenario<4; ++scenario) {
        indicator_state_t s;
        indicator_input_t i = input(0);
        indicator_init(&s);
        i.battery_mv = scenario==1 ? 4050 : 4180;
        indicator_update(&s, &i);
        i.now_ms = 1500;
        indicator_update(&s, &i);
        i.now_ms = 2000;
        i.pg_n_low = true;
        i.battery_resting = false;
        i.battery_mv = 4180;
        assert(!indicator_update(&s,&i).charge_green);
        i.ts_sample_ms = i.now_ms = 2100;
        i.ts_sense_valid = true;
        i.ts_sense_mv = scenario==2 ? 0 : 65;
        indicator_update(&s, &i);
        i.now_ms = 3500;
        assert(!indicator_update(&s, &i).charge_green);
        i.now_ms = 7000;
        indicator_output_t o = indicator_update(&s, &i);
        assert(!o.charge_green);
        if (scenario==0) assert(o.request_ts_sample);
        i.ts_sample_ms = i.now_ms;
        i.ts_sense_mv = scenario==3 ? 400 : 65;
        o = indicator_update(&s, &i);
        assert(o.charge_green==(scenario==0) && !o.charge_red);
    }
}

int main(void)
{
    test_battery_only_evidence_and_pulse();
    test_red_green_and_ts_grace();
    test_dock_boot_commissioned_pack();
    test_ts_window_and_fault();
    test_ts_staleness_and_unconfirmed_dock();
    test_rgb_and_wrap();
    test_transition_and_recharge();
    test_full_redock();
    puts("indicator: all tests passed");
    return 0;
}
