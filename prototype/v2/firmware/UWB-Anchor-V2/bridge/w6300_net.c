#include "w6300_net.h"
#include "config.h"
#include "hardware/spi.h"
#include "pico/stdlib.h"
#include "ethchip_conf.h"
#include <string.h>

enum { PIN_MISO = 16, PIN_CS = 17, PIN_SCK = 18, PIN_MOSI = 19,
       PIN_RESET = 20, PIN_INT = 21, SOCKET = 0 };
enum net_state { RESET_LOW, RESET_HIGH, RETRY, OPENING, READY, SENDING };
static enum net_state state;
static uint32_t deadline;
static uint8_t in_flight;
static uint8_t mac[] = AV2_MAC;
static uint8_t ip[] = AV2_IPV4;
static uint8_t mask[] = AV2_NETMASK;
static uint8_t gateway[] = AV2_GATEWAY;
static uint8_t collector[] = AV2_COLLECTOR;

static bool expired(uint32_t now) { return (int32_t)(now - deadline) >= 0; }
static void select_chip(void) { gpio_put(PIN_CS, 0); }
static void deselect_chip(void) { gpio_put(PIN_CS, 1); }
static void no_lock(void) { }

/* W6300 SSPI framing is opcode + 16-bit address + dummy byte, as used by
 * Waveshare ethchip_sspi_read/write. Only main accesses SPI. Keep UART IRQs on
 * throughout a 1312-byte transfer (about 0.53ms at 20MHz). */
static void read_spi(uint8_t opcode, uint16_t addr, uint8_t *p, uint16_t n) {
    const uint8_t cmd[] = { opcode, (uint8_t)(addr >> 8), (uint8_t)addr, 0 };
    spi_write_blocking(spi0, cmd, sizeof(cmd));
    spi_read_blocking(spi0, 0xff, p, n);
}
static void write_spi(uint8_t opcode, uint16_t addr, uint8_t *p, uint16_t n) {
    const uint8_t cmd[] = { opcode, (uint8_t)(addr >> 8), (uint8_t)addr, 0 };
    spi_write_blocking(spi0, cmd, sizeof(cmd));
    spi_write_blocking(spi0, p, n);
}

static void reset_chip(uint32_t now) {
    gpio_put(PIN_RESET, 0);
    deadline = now + 100000;
    state = RESET_LOW;
}

void net_init(uint32_t now) {
    spi_init(spi0, 20000000);
    spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);
    gpio_set_function(PIN_MISO, GPIO_FUNC_SPI);
    gpio_set_function(PIN_MOSI, GPIO_FUNC_SPI);
    gpio_set_function(PIN_SCK, GPIO_FUNC_SPI);
    gpio_init(PIN_CS);
    gpio_put(PIN_CS, 1);
    gpio_set_dir(PIN_CS, GPIO_OUT);
    gpio_init(PIN_RESET);
    gpio_set_dir(PIN_RESET, GPIO_OUT);
    gpio_init(PIN_INT);  /* Poll controller; INT is an input, never driven. */
    gpio_set_dir(PIN_INT, GPIO_IN);
    reg_ethchip_cs_cbfunc(select_chip, deselect_chip);
    reg_ethchip_cris_cbfunc(no_lock, no_lock);
    reg_ethchip_qspi_cbfunc(read_spi, write_spi);
    in_flight = 0;
    reset_chip(now);
}

static bool configure_chip(void) {
    if (getCIDR() != 0x6300) return false;
    CHIPUNLOCK();
    NETUNLOCK();
    setSHAR(mac);
    setGAR(gateway);
    setSUBR(mask);
    setSIPR(ip);
    setNETMR(NETMR_IP6B);
    /* ARP retries at 20ms, one retry. Software also caps SEND at 100ms. */
    setRTR(200);
    setRCR(1);
    for (unsigned s = 0; s < 8; ++s) {
        setSn_TXBUF_SIZE(s, s == SOCKET ? 4 : 0);
        setSn_RXBUF_SIZE(s, s == SOCKET ? 4 : 0);
    }
    uint8_t check[6];
    getSHAR(check);
    if (memcmp(check, mac, 6)) return false;
    getSIPR(check);
    if (memcmp(check, ip, 4)) return false;
    setSn_MR(SOCKET, Sn_MR_UDP);
    setSn_MR2(SOCKET, 0);
    setSn_PORTR(SOCKET, AV2_UDP_PORT);
    setSn_DIPR(SOCKET, collector);
    setSn_DPORTR(SOCKET, AV2_UDP_PORT);
    setSn_IR(SOCKET, 0xff);
    setSn_CR(SOCKET, Sn_CR_OPEN);
    return true;
}

uint8_t net_poll(uint32_t now) {
    uint8_t lost = 0;
    switch (state) {
    case RESET_LOW:
        if (expired(now)) {
            gpio_put(PIN_RESET, 1);
            deadline = now + 100000;
            state = RESET_HIGH;
        }
        break;
    case RESET_HIGH:
        if (!expired(now)) break;
        if (configure_chip()) {
            deadline = now + 10000;
            state = OPENING;
        } else {
            deadline = now + 1000000;
            state = RETRY;
        }
        break;
    case RETRY:
        if (expired(now)) reset_chip(now);
        break;
    case OPENING:
        if (getSn_CR(SOCKET) == 0 && getSn_SR(SOCKET) == SOCK_UDP) state = READY;
        else if (expired(now)) reset_chip(now);
        break;
    case READY:
        if (getCIDR() != 0x6300 || getSn_SR(SOCKET) != SOCK_UDP) reset_chip(now);
        break;
    case SENDING: {
        const uint8_t ir = getSn_IR(SOCKET);
        if (getSn_CR(SOCKET) == 0 && (ir & Sn_IR_SENDOK)) {
            setSn_IR(SOCKET, Sn_IR_SENDOK);
            in_flight = 0;
            state = READY;
        } else if (expired(now) || (ir & Sn_IR_TIMEOUT) ||
                   getSn_SR(SOCKET) != SOCK_UDP || !(getPHYSR() & PHYSR_LNK_UP)) {
            lost = in_flight;
            in_flight = 0;
            reset_chip(now);
        }
        break;
    }
    }
    return lost;
}

bool net_busy(void) { return state == SENDING; }

static uint16_t tx_free_once(void) {
    uint8_t b[2];
    NETCHIP_READ_BUF(_Sn_TX_FSR_(SOCKET), b, 2);
    return (uint16_t)((uint16_t)b[0] << 8 | b[1]);
}

bool net_submit(uint8_t *packet, size_t length, uint32_t now) {
    if (state != READY || !(getPHYSR() & PHYSR_LNK_UP)) return false;
    if (getSn_CR(SOCKET) || getSn_SR(SOCKET) != SOCK_UDP) {
        reset_chip(now);
        return false;
    }
    /* Bound the free-space consistency check; vendor getSn_TX_FSR spins. */
    const uint16_t first = tx_free_once(), second = tx_free_once();
    if (first != second || second < length) {
        reset_chip(now);
        return false;
    }
    setSn_IR(SOCKET, 0xff);
    eth_send_data(SOCKET, packet, (uint16_t)length);
    setSn_CR(SOCKET, Sn_CR_SEND);
    in_flight = packet[6];
    deadline = now + 100000;
    state = SENDING;
    return true;
}
