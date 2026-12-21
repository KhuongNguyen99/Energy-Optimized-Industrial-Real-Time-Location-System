#include "motion.h"
#include "nrf.h"

/* DWM3001CDK Zephyr board DTS: LIS2DH12 at 0x19, SDA P0.24,
 * SCL P1.04, INT1 P0.16. I2C lines need pullups on this board. */
#define SDA_PIN 24u
#define SCL_PIN 4u
#define SDA_MASK (1u << SDA_PIN)
#define SCL_MASK (1u << SCL_PIN)
#define INT_MASK (1u << MOTION_INT_PIN)
#define LIS_ADDR 0x19u

/* Register addresses. */
#define WHO_AM_I 0x0fu
#define CTRL_REG1 0x20u
#define CTRL_REG2 0x21u
#define CTRL_REG3 0x22u
#define CTRL_REG4 0x23u
#define CTRL_REG5 0x24u
#define REFERENCE 0x26u
#define INT1_CFG 0x30u
#define INT1_SRC 0x31u
#define INT1_THS 0x32u
#define INT1_DURATION 0x33u

static uint32_t status_word;
static uint32_t event_count;
static bool ready;

/* Open-drain by direction switching; outputs are always driven low.
 * Keeping input pullups enabled prevents a floating bus during idle. */
static void sda_release(void) { NRF_P0->DIRCLR = SDA_MASK; }
static void sda_low(void) { NRF_P0->DIRSET = SDA_MASK; }
static void scl_release(void) { NRF_P1->DIRCLR = SCL_MASK; }
static void scl_low(void) { NRF_P1->DIRSET = SCL_MASK; }
static bool sda_high(void) { return (NRF_P0->IN & SDA_MASK) != 0; }
static bool scl_high(void) { return (NRF_P1->IN & SCL_MASK) != 0; }

static void delay_half(void)
{
    /* Roughly 3 us at the normal 64 MHz CPU clock. */
    for (volatile unsigned i = 0; i < 32u; ++i) __NOP();
}

static bool clock_high(void)
{
    scl_release();
    for (unsigned i = 0; i < 3000u; ++i) {
        if (scl_high()) { delay_half(); return true; }
    }
    status_word |= MOTION_ERR_BUS;
    return false;
}

static bool i2c_start(void)
{
    sda_release();
    if (!clock_high()) return false;
    if (!sda_high()) { status_word |= MOTION_ERR_BUS; return false; }
    sda_low();
    delay_half();
    scl_low();
    return true;
}

static bool i2c_restart(void)
{
    sda_release();
    delay_half();
    if (!clock_high()) return false;
    sda_low();
    delay_half();
    scl_low();
    return true;
}

static void i2c_stop(void)
{
    sda_low();
    delay_half();
    (void)clock_high();
    sda_release();
    delay_half();
}

static bool i2c_write_byte(uint8_t value)
{
    for (unsigned bit = 0; bit < 8u; ++bit) {
        if (value & 0x80u) sda_release(); else sda_low();
        delay_half();
        if (!clock_high()) return false;
        scl_low();
        value <<= 1;
    }
    sda_release();
    delay_half();
    if (!clock_high()) return false;
    bool ack = !sda_high();
    scl_low();
    if (!ack) status_word |= MOTION_ERR_NACK;
    return ack;
}

static bool i2c_read_byte(uint8_t *value)
{
    uint8_t v = 0;
    sda_release();
    for (unsigned bit = 0; bit < 8u; ++bit) {
        v <<= 1;
        delay_half();
        if (!clock_high()) return false;
        if (sda_high()) v |= 1u;
        scl_low();
    }
    /* NACK the only byte. */
    sda_release();
    delay_half();
    if (!clock_high()) return false;
    scl_low();
    *value = v;
    return true;
}

static bool reg_write(uint8_t reg, uint8_t value)
{
    bool ok = i2c_start();
    if (ok) ok = i2c_write_byte(LIS_ADDR << 1);
    if (ok) ok = i2c_write_byte(reg);
    if (ok) ok = i2c_write_byte(value);
    i2c_stop();
    return ok;
}

static bool reg_read(uint8_t reg, uint8_t *value)
{
    bool ok = i2c_start();
    if (ok) ok = i2c_write_byte(LIS_ADDR << 1);
    if (ok) ok = i2c_write_byte(reg);
    if (ok) ok = i2c_restart();
    if (ok) ok = i2c_write_byte((LIS_ADDR << 1) | 1u);
    if (ok) ok = i2c_read_byte(value);
    i2c_stop();
    return ok;
}

static void bus_recover(void)
{
    sda_release();
    for (unsigned i = 0; i < 9u && !sda_high(); ++i) {
        scl_low(); delay_half();
        if (!clock_high()) break;
    }
    i2c_stop();
}

bool motion_init(void)
{
    ready = false;
    status_word = 0;
    event_count = 0;
    NRF_P0->OUTCLR = SDA_MASK;
    NRF_P1->OUTCLR = SCL_MASK;
    /* DIR input, INPUT connected, internal pull-up. */
    NRF_P0->PIN_CNF[SDA_PIN] = (3u << 2);
    NRF_P1->PIN_CNF[SCL_PIN] = (3u << 2);
    bus_recover();
    if (!sda_high() || !scl_high()) {
        status_word |= MOTION_ERR_BUS;
        return false;
    }

    uint8_t id = 0;
    if (!reg_read(WHO_AM_I, &id)) return false;
    status_word = (status_word & ~0xffu) | id;
    if (id != 0x33u) {
        status_word |= MOTION_ERR_ID;
        return false;
    }

    /* LP mode, 25 Hz, all axes. 2 g full scale gives 16 mg/THS LSB.
     * HP filter feeds INT1. OR of high-pass magnitude events on all axes.
     * The sensor latches INT1 until INT1_SRC is read. */
    bool ok = reg_write(CTRL_REG3, 0x00u) &&
              reg_write(CTRL_REG1, 0x00u) &&
              reg_write(CTRL_REG2, 0x01u) &&
              reg_write(CTRL_REG4, 0x00u) &&
              reg_write(CTRL_REG5, 0x08u) &&
              reg_write(INT1_THS, 0x06u) && /* 96 mg nominal */
              reg_write(INT1_DURATION, 0x01u) && /* one 40 ms sample */
              reg_write(CTRL_REG1, 0x3fu);
    if (ok) {
        uint8_t dummy;
        ok = reg_read(REFERENCE, &dummy) &&
             reg_write(INT1_CFG, 0x2au) &&
             reg_read(INT1_SRC, &dummy) &&
             reg_write(CTRL_REG3, 0x40u);
    }
    if (!ok) {
        status_word |= MOTION_ERR_CONFIG;
        (void)reg_write(CTRL_REG3, 0x00u);
        (void)reg_write(CTRL_REG1, 0x00u);
        return false;
    }

    /* P0.16 input, pulldown, sense HIGH. Caller owns GPIOTE PORT IRQ. */
    NRF_P0->PIN_CNF[MOTION_INT_PIN] = (1u << 2) | (2u << 16);
    ready = true;
    return true;
}

bool motion_take(void)
{
    if (!ready || !(NRF_P0->IN & INT_MASK)) return false;
    uint8_t src = 0;
    if (!reg_read(INT1_SRC, &src)) return false;
    if (!(src & 0x40u)) return false;
    ++event_count;
    return true;
}

uint32_t motion_status(void)
{
    return status_word | (ready ? MOTION_READY : 0u) |
           ((event_count & 0x7fffu) << 17);
}

bool motion_test_set(bool enable)
{
    if (!ready) return false;
    /* ST0 applies positive electrostatic test force. Rising edge after
     * two samples normally exceeds the 96 mg wake threshold. */
    if (!reg_write(CTRL_REG4, enable ? 0x02u : 0x00u)) return false;
    return true;
}
