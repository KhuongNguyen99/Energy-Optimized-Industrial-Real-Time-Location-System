#include "app.h"
#include "queue.h"

/* One main-context producer; only ENDTX advances tail. All DMA memory is RAM. */
static av2_queue_t queue;
static void kick(void) {
    unsigned n=av2_queue_start(&queue);
    if (!n) return;
    NRF_UARTE0->EVENTS_ENDTX=0;
    NRF_UARTE0->TXD.PTR=(uint32_t)queue.records[queue.tail & (AV2_QUEUE_RECORDS-1u)];
    NRF_UARTE0->TXD.MAXCNT=n*AV2_RECORD_BYTES;
    __DMB();
    NRF_UARTE0->TASKS_STARTTX=1;
}
void UARTE0_UART0_IRQHandler(void) {
    if (NRF_UARTE0->EVENTS_ENDTX) {
        NRF_UARTE0->EVENTS_ENDTX=0;
        av2_queue_complete(&queue);
        kick();
    }
    __DSB();
}
void uart_init(void) {
    NRF_P0->OUTSET=1u<<27;
    NRF_P0->DIRSET=1u<<27;
    NRF_UARTE0->ENABLE=0;
    NRF_UARTE0->PSEL.TXD=27; /* DWM3001CDK J10.19 */
    NRF_UARTE0->PSEL.RXD=0xffffffffu;
    NRF_UARTE0->PSEL.CTS=0xffffffffu;
    NRF_UARTE0->PSEL.RTS=0xffffffffu;
    NRF_UARTE0->CONFIG=0; /* 8 data bits, no parity, one stop, no flow control */
    NRF_UARTE0->BAUDRATE=UARTE_BAUDRATE_BAUDRATE_Baud1M;
    NRF_UARTE0->INTENCLR=0xffffffffu;
    NRF_UARTE0->EVENTS_ENDTX=0;
    NRF_UARTE0->ENABLE=UARTE_ENABLE_ENABLE_Enabled;
    NRF_UARTE0->INTENSET=UARTE_INTENSET_ENDTX_Msk;
    NVIC_ClearPendingIRQ(UARTE0_UART0_IRQn);
    NVIC_SetPriority(UARTE0_UART0_IRQn,3);
    NVIC_EnableIRQ(UARTE0_UART0_IRQn);
}
void uart_publish(uint8_t kind,uint32_t source,uint32_t seq,uint64_t stamp,const uint8_t *motion) {
    /* Bounded (32-byte encode) critical section. No UART or RF waits here. */
    uint32_t mask=__get_PRIMASK();
    __disable_irq();
    av2_queue_push(&queue,kind,source,seq,stamp,motion);
    kick();
    __set_PRIMASK(mask);
}
void uart_diagnostics(void) {
    uint32_t mask=__get_PRIMASK();
    __disable_irq();
    av2_diag.uart_sent=queue.sent;
    av2_diag.uart_drops=queue.losses;
    av2_diag.uart_high_water=queue.high_water;
    __set_PRIMASK(mask);
}

