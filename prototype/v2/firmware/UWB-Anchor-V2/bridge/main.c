#include "bridge_core.h"
#include "w6300_net.h"
#include "config.h"
#include "pico/stdlib.h"
#include "pico/rand.h"
#include "hardware/irq.h"
#include "hardware/sync.h"
#include "hardware/uart.h"

static br_state bridge;
static uint8_t packet[BR_PACKET_BYTES];

static void uart_rx_irq(void) {
    /* Read DR directly so framing, parity, break and overrun flags survive.
     * No TX pin, UART output, logging, SPI or waits run in this interrupt. */
    while (uart_is_readable(uart0)) {
        const uint32_t dr = uart_get_hw(uart0)->dr;
        if (dr & (UART_UARTDR_OE_BITS | UART_UARTDR_BE_BITS |
                  UART_UARTDR_PE_BITS | UART_UARTDR_FE_BITS)) {
            br_uart_error(&bridge);
            uart_get_hw(uart0)->rsr = 0;
        } else {
            br_feed(&bridge, (uint8_t)dr, time_us_32());
        }
    }
}

int main(void) {
    br_init(&bridge, AV2_ANCHOR_ID, get_rand_32());
    uart_init(uart0, 1000000);
    uart_set_format(uart0, 8, 1, UART_PARITY_NONE);
    uart_set_hw_flow(uart0, false, false);
    uart_set_fifo_enabled(uart0, true);
    gpio_set_function(1, GPIO_FUNC_UART);
    gpio_pull_up(1);
    /* RX-only peripheral as well as RX-only pin mux. GP0 remains reset input. */
    hw_clear_bits(&uart_get_hw(uart0)->cr, UART_UARTCR_TXE_BITS);
    irq_set_exclusive_handler(UART0_IRQ, uart_rx_irq);
    irq_set_priority(UART0_IRQ, 0);
    irq_set_enabled(UART0_IRQ, true);
    uart_set_irq_enables(uart0, true, false);
    net_init(time_us_32());
    for (;;) {
        const uint32_t now = time_us_32();
        br_network_loss(&bridge, net_poll(now));
        if (!net_busy()) {
            /* At most 40 small copies + header; Ethernet never runs masked. */
            const uint32_t saved = save_and_disable_interrupts();
            const size_t n = br_packet(&bridge, now, packet);
            restore_interrupts(saved);
            if (n && !net_submit(packet, n, now)) br_network_loss(&bridge, packet[6]);
        }
        tight_loop_contents();
    }
}
