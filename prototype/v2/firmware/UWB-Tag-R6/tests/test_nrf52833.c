#include "indicator_nrf52833.h"
#include <nrf52833.h>
#include <assert.h>
#include <stdio.h>

NRF_GPIO_Type mock_p0, mock_p1;

int main(void)
{
    indicator_output_t o = {0};
    indicator_input_t i = {0};
    bool pg_low, stat_low;
    indicator_nrf52833_init();
    assert(mock_p0.OUTSET == (1u << IND_D2_BLUE_PIN));
    assert(mock_p1.OUTSET == (1u << IND_D2_GREEN_PIN));
    assert(mock_p0.PIN_CNF[IND_D1_RED_PIN] & 1u);
    assert(mock_p1.PIN_CNF[IND_D2_GREEN_PIN] & 1u);
    assert(!(mock_p0.PIN_CNF[IND_PG_N_PIN] & 1u));
    assert(!(mock_p0.PIN_CNF[IND_TS_SENSE_PIN] & 1u));
    assert(mock_p0.PIN_CNF[IND_TS_SENSE_PIN] & 2u); /* digital input buffer disconnected */
    mock_p0.IN = 1u << IND_STAT_N_PIN;
    indicator_nrf52833_read(&pg_low, &stat_low);
    assert(pg_low && !stat_low);
    indicator_nrf52833_read_board_input(&i);
    assert(i.pg_n_low && !i.stat_n_low);
    assert(indicator_nrf52833_store_ts_sample(&i, 683, 123));
    assert(i.ts_sense_valid && i.ts_sense_mv == 100 && i.ts_sample_ms == 123);
    assert(!indicator_nrf52833_store_ts_sample(&i, -1, 124));
    assert(!i.ts_sense_valid);
    o.charge_red = true;
    o.user_green = true;
    indicator_nrf52833_apply(&o);
    assert(mock_p0.OUTCLR == (1u << IND_D1_RED_PIN));
    assert(mock_p1.OUTCLR == (1u << IND_D2_GREEN_PIN));
    assert(mock_p0.OUTSET == (1u << IND_D2_BLUE_PIN));
    puts("nrf adapter: all tests passed");
    return 0;
}
