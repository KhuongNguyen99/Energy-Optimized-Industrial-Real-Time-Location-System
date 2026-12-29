#include "app.h"
#include <string.h>

/* DWM3001C internal DW3110 connections, inherited from working v1 wiring.
 * SPIM2 at 8 MHz, mode 0. Staging allows driver input in flash and combines
 * short register transactions in one EasyDMA transfer. CS stays asserted for
 * larger transfers split at 256 bytes. Main context exclusively owns SPI. */
static uint8_t tx[256],rx[256];
static bool bus_failed;
static void speed(uint32_t rate) {
    NRF_SPIM2->ENABLE=0;
    NRF_SPIM2->FREQUENCY=rate;
    NRF_SPIM2->ENABLE=SPIM_ENABLE_ENABLE_Enabled;
}
static void slow(void) { speed(SPIM_FREQUENCY_FREQUENCY_M4); }
static void fast(void) { speed(SPIM_FREQUENCY_FREQUENCY_M8); }
static bool transfer(unsigned n) {
    NRF_SPIM2->EVENTS_END=0;
    NRF_SPIM2->TXD.PTR=(uint32_t)tx;
    NRF_SPIM2->RXD.PTR=(uint32_t)rx;
    NRF_SPIM2->TXD.MAXCNT=n;
    NRF_SPIM2->RXD.MAXCNT=n;
    __DMB();
    NRF_SPIM2->TASKS_START=1;
    uint32_t start=now_us();
    while (!NRF_SPIM2->EVENTS_END) {
        if (now_us()-start>2000u) {
            NRF_SPIM2->TASKS_STOP=1;
            NRF_SPIM2->ENABLE=0;
            bus_failed=true;
            av2_diag.spi_timeouts++;
            return false;
        }
    }
    __DMB();
    return true;
}
static int exchange(uint16_t hn,const uint8_t *h,uint16_t n,const uint8_t *src,uint8_t *dst,bool crc,uint8_t c) {
    if (bus_failed || hn>sizeof(tx)) return -1;
    const unsigned total=(unsigned)hn+n+(crc ? 1u:0u);
    NRF_P1->OUTCLR=1u<<6;
    for (unsigned off=0;off<total;) {
        unsigned count=total-off;
        if (count>sizeof(tx)) count=sizeof(tx);
        for (unsigned i=0;i<count;i++) {
            unsigned pos=off+i;
            tx[i]=pos<hn ? h[pos] : (pos<(unsigned)hn+n ? (src ? src[pos-hn]:0xff) : c);
        }
        if (!transfer(count)) { NRF_P1->OUTSET=1u<<6; return -1; }
        if (dst) for (unsigned i=0;i<count;i++) {
            unsigned pos=off+i;
            if (pos>=hn && pos<(unsigned)hn+n) dst[pos-hn]=rx[i];
        }
        off+=count;
    }
    NRF_P1->OUTSET=1u<<6;
    return 0;
}
static int rd(uint16_t hn,uint8_t *h,uint16_t n,uint8_t *p) {
    /* Failed reads return deterministic zeroes even if the binary driver
     * disregards its transport result. Main then performs a full reinit. */
    memset(p,0,n);
    return exchange(hn,h,n,NULL,p,false,0);
}
static int wr(uint16_t hn,const uint8_t *h,uint16_t n,const uint8_t *p) { return exchange(hn,h,n,p,NULL,false,0); }
static int crcwr(uint16_t hn,const uint8_t *h,uint16_t n,const uint8_t *p,uint8_t c) { return exchange(hn,h,n,p,NULL,true,c); }
void deca_usleep(unsigned long us) { uint32_t t=now_us(); while(now_us()-t<us) {} }
void deca_sleep(unsigned ms) { deca_usleep(ms*1000u); }
decaIrqStatus_t decamutexon(void) { return 0; }
void decamutexoff(decaIrqStatus_t state) { (void)state; }
static void wake(void) {
    NRF_P1->OUTSET=1u<<19; deca_sleep(1); NRF_P1->OUTCLR=1u<<19;
}
static struct dwt_spi_s bus={.readfromspi=rd,.writetospi=wr,.writetospiwithcrc=crcwr,.setslowrate=slow,.setfastrate=fast};
static struct dwt_probe_s probe={.spi=&bus,.wakeup_device_with_io=wake};
/* Exactly v1 channel 5 PHY: 128-symbol preamble, PAC8, codes 9/9,
 * non-standard 8-symbol SFD, 6.8 Mbps, standard PHR, no STS or PDOA. */
static dwt_config_t cfg={AV2_CHANNEL,DWT_PLEN_128,DWT_PAC8,9,9,1,DWT_BR_6M8,
    DWT_PHRMODE_STD,DWT_PHRRATE_STD,129,DWT_STS_MODE_OFF,DWT_STS_LEN_64,DWT_PDOA_M0};
static dwt_txconfig_t power={0x34,0xfdfdfdfd,0};
#define RX_CLEAR (SYS_STATUS_ALL_RX_GOOD|SYS_STATUS_ALL_RX_ERR|SYS_STATUS_ALL_RX_TO|DWT_INT_RXOVRR_BIT_MASK)
bool radio_bus_ok(void) { return !bus_failed; }
bool radio_rearm(bool recover) {
    if (recover) dwt_forcetrxoff();
    dwt_writesysstatuslo(RX_CLEAR);
    if (dwt_rxenable(DWT_START_RX_IMMEDIATE)!=DWT_SUCCESS || bus_failed) {
        av2_diag.rx_rearm_failures++;
        return false;
    }
    return true;
}
bool radio_init(void) {
    bus_failed=false;
    NRF_P1->OUTSET=1u<<6;
    NRF_P1->OUTCLR=1u<<19;
    NRF_P1->DIRSET=(1u<<6)|(1u<<19);
    NRF_P0->PIN_CNF[29]=0;
    NRF_P0->OUTCLR=(1u<<3)|(1u<<8);
    NRF_P0->DIRSET=(1u<<3)|(1u<<8);
    NRF_SPIM2->PSEL.SCK=3; NRF_SPIM2->PSEL.MISO=29; NRF_SPIM2->PSEL.MOSI=8;
    NRF_SPIM2->CONFIG=0;
    NRF_SPIM2->ORC=0xff;
    slow();
    /* DW reset is open drain: drive low, then release (never drive high). */
    NRF_P0->OUTCLR=1u<<25; NRF_P0->DIRSET=1u<<25;
    deca_sleep(3);
    NRF_P0->DIRCLR=1u<<25;
    deca_sleep(8);
    av2_diag.init_stage=1;
    if (dwt_probe(&probe)!=DWT_SUCCESS || bus_failed) return false;
    av2_diag.device_id=dwt_readdevid();
    av2_diag.init_stage=2;
    uint32_t start=now_us();
    while (!dwt_checkidlerc()) if (bus_failed || now_us()-start>50000u) return false;
    av2_diag.init_stage=3;
    if (dwt_initialise(DWT_DW_INIT)!=DWT_SUCCESS || bus_failed) return false;
    fast();
    av2_diag.init_stage=4;
    if (dwt_configure(&cfg)!=DWT_SUCCESS || bus_failed) return false;
    dwt_configuretxrf(&power);
    dwt_setrxantennadelay(AV2_RX_ANT_DELAY);
    dwt_settxantennadelay(AV2_TX_ANT_DELAY);
    dwt_setlnapamode(DWT_LNA_ENABLE|DWT_PA_ENABLE);
    dwt_setrxaftertxdelay(0);
    /* A finite frame-wait timeout ensures routine recovery during silence.
     * Driver docs specify 1.0256 us units, so 50000 is about 51.3 ms. */
    dwt_setrxtimeout(50000);
    dwt_writesysstatuslo(0xffffffffu);
    av2_diag.init_stage=5;
    return radio_rearm(false);
}
unsigned radio_read_frame(uint8_t frame[20],uint64_t *stamp) {
    uint8_t info_header[]={0x41,0x30}; /* RX_FINFO 00:4c, v1 validated address */
    uint8_t info[2];
    if (rd(2,info_header,2,info)) return 0;
    unsigned length=((unsigned)info[0]|((unsigned)info[1]<<8))&1023u;
    /* RX_FINFO includes 2-byte FCS. Bound before subtraction or payload read. */
    if (length!=12 && length!=18 && length!=22) return 0;
    *stamp=0;
    dwt_readrxtimestamp((uint8_t*)stamp); /* adjusted, hardware 40-bit timestamp */
    dwt_readrxdata(frame,(uint16_t)(length-2u),0);
    return bus_failed ? 0:length-2u;
}
uint32_t radio_time_hi(void) {
    /* SYS_TIME latch is released by an SPI write. A zero W1C write clears no bits. */
    dwt_writesysstatuslo(0);
    return dwt_readsystimestamphi32();
}

