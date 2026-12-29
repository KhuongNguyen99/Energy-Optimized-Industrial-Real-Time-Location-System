#include "indicator_nrf52833.h"
#include <nrf.h>

static void output_off(NRF_GPIO_Type *port, unsigned pin)
{
    port->OUTSET = 1u << pin; /* active-low sinks: latch off before DIR output */
    port->PIN_CNF[pin] = (GPIO_PIN_CNF_DIR_Output << GPIO_PIN_CNF_DIR_Pos) |
                         (GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos) |
                         (GPIO_PIN_CNF_PULL_Disabled << GPIO_PIN_CNF_PULL_Pos) |
                         (GPIO_PIN_CNF_DRIVE_S0S1 << GPIO_PIN_CNF_DRIVE_Pos) |
                         (GPIO_PIN_CNF_SENSE_Disabled << GPIO_PIN_CNF_SENSE_Pos);
}

static void input_external_pullup(NRF_GPIO_Type *port, unsigned pin)
{
    port->PIN_CNF[pin] = (GPIO_PIN_CNF_DIR_Input << GPIO_PIN_CNF_DIR_Pos) |
                         (GPIO_PIN_CNF_INPUT_Connect << GPIO_PIN_CNF_INPUT_Pos) |
                         (GPIO_PIN_CNF_PULL_Disabled << GPIO_PIN_CNF_PULL_Pos) |
                         (GPIO_PIN_CNF_SENSE_Disabled << GPIO_PIN_CNF_SENSE_Pos);
}

static void analog_hi_z(NRF_GPIO_Type *port, unsigned pin)
{
    port->PIN_CNF[pin] = (GPIO_PIN_CNF_DIR_Input << GPIO_PIN_CNF_DIR_Pos) |
                         (GPIO_PIN_CNF_INPUT_Disconnect << GPIO_PIN_CNF_INPUT_Pos) |
                         (GPIO_PIN_CNF_PULL_Disabled << GPIO_PIN_CNF_PULL_Pos) |
                         (GPIO_PIN_CNF_SENSE_Disabled << GPIO_PIN_CNF_SENSE_Pos);
}

static void sink(NRF_GPIO_Type *port, unsigned pin, bool on)
{
    if (on) {
        port->OUTCLR = 1u << pin;
    } else {
        port->OUTSET = 1u << pin;
    }
}

void indicator_nrf52833_init(void)
{
    output_off(NRF_P0, IND_D1_RED_PIN);
    output_off(NRF_P0, IND_D1_GREEN_PIN);
    output_off(NRF_P0, IND_D2_RED_PIN);
    output_off(NRF_P1, IND_D2_GREEN_PIN);
    output_off(NRF_P0, IND_D2_BLUE_PIN);
    input_external_pullup(NRF_P0, IND_PG_N_PIN);
    input_external_pullup(NRF_P0, IND_STAT_N_PIN);
    /* P0.05/AIN3 observes TS only through the high-impedance R19/R20 node.
     * Never enable a pull or configure this pin as an output. */
    analog_hi_z(NRF_P0, IND_TS_SENSE_PIN);
}

void indicator_nrf52833_read_board_input(indicator_input_t *input)
{
    indicator_nrf52833_read(&input->pg_n_low, &input->stat_n_low);
}

bool indicator_nrf52833_store_ts_sample(indicator_input_t *input,
                                        int16_t raw_12bit, uint32_t sample_ms)
{
    /* SAADC: AIN3, internal 0.6 V reference, gain 1, 12 bits,
     * single ended, 40 us acquisition, with offset calibration. */
    input->ts_sample_ms = sample_ms;
    input->ts_sense_valid = raw_12bit >= 0 && raw_12bit <= 4095;
    input->ts_sense_mv = input->ts_sense_valid ?
        (uint16_t)(((uint32_t)raw_12bit * 600u + 2048u) / 4096u) : 0u;
    return input->ts_sense_valid;
}

void indicator_nrf52833_read(bool *pg_n_low, bool *stat_n_low)
{
    *pg_n_low = (NRF_P0->IN & (1u << IND_PG_N_PIN)) == 0;
    *stat_n_low = (NRF_P0->IN & (1u << IND_STAT_N_PIN)) == 0;
}

void indicator_nrf52833_apply(const indicator_output_t *output)
{
    sink(NRF_P0, IND_D1_RED_PIN, output->charge_red);
    sink(NRF_P0, IND_D1_GREEN_PIN, output->charge_green);
    sink(NRF_P0, IND_D2_RED_PIN, output->user_red);
    sink(NRF_P1, IND_D2_GREEN_PIN, output->user_green);
    sink(NRF_P0, IND_D2_BLUE_PIN, output->user_blue);
}
