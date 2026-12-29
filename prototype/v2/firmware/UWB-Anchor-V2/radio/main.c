#include "app.h"
#include "schedule.h"

volatile av2_diag_t av2_diag;
static bool ready,tx_pending;
static uint32_t tx_started,tx_sequence,next_beacon,beacon_sequence;
#define RX_ERRORS (SYS_STATUS_ALL_RX_ERR|DWT_INT_RXOVRR_BIT_MASK)
#define RX_TERMINAL (DWT_INT_RXFCG_BIT_MASK|RX_ERRORS|SYS_STATUS_ALL_RX_TO)

static void clocks(void) {
    NRF_TIMER2->BITMODE=TIMER_BITMODE_BITMODE_32Bit;
    NRF_TIMER2->PRESCALER=4;
    NRF_TIMER2->TASKS_START=1;
    NRF_CLOCK->EVENTS_HFCLKSTARTED=0;
    NRF_CLOCK->TASKS_HFCLKSTART=1;
    while (!NRF_CLOCK->EVENTS_HFCLKSTARTED && now_us()<100000u) {}
    /* A locked binary-driver wait cannot silently disable an anchor forever. */
    NRF_WDT->CONFIG=WDT_CONFIG_SLEEP_Run;
    NRF_WDT->CRV=4u*32768u-1u;
    NRF_WDT->RREN=WDT_RREN_RR0_Msk;
    NRF_WDT->TASKS_START=1;
}
static void poll_receive(void) {
    uint32_t status=dwt_readsysstatuslo();
    if (!(status&RX_TERMINAL)) return;
    const uint32_t start=now_us();
    uint8_t bytes[20];
    uint64_t stamp=0;
    unsigned size=0;
    bool error=(status&RX_ERRORS)!=0;
    if ((status&DWT_INT_RXFCG_BIT_MASK) && !error) size=radio_read_frame(bytes,&stamp);
    if (error) av2_diag.rx_errors++;
    if (status&SYS_STATUS_ALL_RX_TO) av2_diag.rx_timeouts++;
    /* Capture exactly one frame, then rearm BEFORE validation/CRC/UART work. */
    ready=radio_rearm(error);
    uint32_t elapsed=now_us()-start;
    if (elapsed>av2_diag.max_rx_service_us) av2_diag.max_rx_service_us=elapsed;
    if (!size) {
        if (status&DWT_INT_RXFCG_BIT_MASK) av2_diag.rx_invalid++;
        return;
    }
    av2_frame_t f;
    if (!av2_parse_frame(bytes,size,AV2_DOMAIN,&f)) { av2_diag.rx_invalid++; return; }
    av2_diag.rx_good++;
    uart_publish(f.kind,f.source,f.sequence,stamp,f.kind==AV2_REF_RX ? NULL:f.motion);
}
static void poll_reference(void) {
    if (tx_pending) {
        if (dwt_readsysstatuslo()&DWT_INT_TXFRS_BIT_MASK) {
            uint64_t stamp=0;
            dwt_readtxtimestamp((uint8_t*)&stamp);
            dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
            tx_pending=false;
            /* DWT_RESPONSE_EXPECTED already enabled RX in hardware. Do not
             * clear RX status here: an arriving tag may already be complete. */
            if (radio_bus_ok()) {
                av2_diag.ref_tx++;
                uart_publish(AV2_REF_TX,0,tx_sequence,stamp,NULL);
            } else ready=false;
        } else if (now_us()-tx_started>3000u) {
            av2_diag.tx_timeouts++; av2_diag.ref_missed++;
            tx_pending=false;
            ready=radio_rearm(true);
        }
        return;
    }
    uint32_t current=radio_time_hi();
    int32_t left=av2_until(next_beacon,current);
    if (left>(int32_t)AV2_TX_LEAD) return;
    tx_sequence=beacon_sequence++;
    uint32_t target=next_beacon;
    next_beacon+=AV2_BEACON_STEP;
    if (left<(int32_t)AV2_TX_MIN_LEAD) { av2_diag.ref_missed++; return; }
    uint8_t beacon[10];
    av2_make_beacon(beacon,AV2_DOMAIN,tx_sequence);
    dwt_forcetrxoff();
    dwt_writesysstatuslo(RX_TERMINAL|SYS_STATUS_ALL_RX_GOOD|DWT_INT_TXFRS_BIT_MASK);
    dwt_writetxdata(sizeof(beacon),beacon,0);
    dwt_writetxfctrl(sizeof(beacon)+2,0,1);
    dwt_setdelayedtrxtime(target&~1u);
    if (dwt_starttx(DWT_START_TX_DELAYED|DWT_RESPONSE_EXPECTED)!=DWT_SUCCESS || !radio_bus_ok()) {
        av2_diag.ref_missed++;
        ready=radio_rearm(true);
        return;
    }
    tx_started=now_us();
    tx_pending=true;
}
int main(void) {
    av2_diag.magic=0x41563252u;
    av2_diag.role=AV2_REFERENCE;
    av2_diag.boot_reset_reason=NRF_POWER->RESETREAS;
    NRF_POWER->RESETREAS=av2_diag.boot_reset_reason;
    /* All CDK LEDs off; no dependency on their state for operation. */
    const uint32_t leds=(1u<<4)|(1u<<5)|(1u<<22)|(1u<<14);
    NRF_P0->OUTSET=leds; NRF_P0->DIRSET=leds;
    clocks();
    uart_init();
    uint32_t retry_at=now_us(),last_second=now_us(),uptime=0;
    for (;;) {
        const uint32_t loop_start=now_us();
        NRF_WDT->RR[0]=WDT_RR_RR_Reload;
        if (!ready && av2_until(retry_at,loop_start)<=0) {
            av2_diag.radio_restarts++;
            tx_pending=false;
            ready=radio_init();
            if (!ready) av2_diag.init_failures++;
            if (ready && AV2_REFERENCE) next_beacon=(radio_time_hi()+10u*AV2_HI_TICKS_MS)&~1u;
            retry_at=now_us()+1000000u;
        }
        if (ready) {
            /* No RX terminal event is expected during delayed TX. After TXFRS
             * the auto-enabled receiver is serviced immediately in this loop. */
            if (AV2_REFERENCE && tx_pending) poll_reference();
            if (!tx_pending && ready) poll_receive();
            if (AV2_REFERENCE && !tx_pending && ready) poll_reference();
            if (!radio_bus_ok()) ready=false;
        }
        uint32_t now=now_us();
        if (now-last_second>=1000000u) {
            uint32_t seconds=(now-last_second)/1000000u;
            uptime+=seconds;
            last_second+=seconds*1000000u;
            uart_publish(AV2_HEALTH,0,uptime,0,NULL);
            uart_diagnostics();
        }
        av2_diag.radio_ready=ready;
        uint32_t elapsed=now_us()-loop_start;
        if (elapsed>av2_diag.max_loop_us) av2_diag.max_loop_us=elapsed;
    }
}

