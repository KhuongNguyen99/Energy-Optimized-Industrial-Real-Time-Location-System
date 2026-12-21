#include "app.h"
// DWM3001CDK. SPI2 in polling mode, no EasyDMA RAM restrictions.
static void speed(uint32_t f) {
    NRF_SPI2->ENABLE=0;
    NRF_SPI2->FREQUENCY=f;
    NRF_SPI2->ENABLE=1;
}
static void slow(void){speed(SPI_FREQUENCY_FREQUENCY_M4);}
static void fast(void){speed(SPI_FREQUENCY_FREQUENCY_M8);}
static uint8_t byte_io(uint8_t b) {
    NRF_SPI2->EVENTS_READY=0;
    NRF_SPI2->TXD=b;
    while (!NRF_SPI2->EVENTS_READY) {}
    return NRF_SPI2->RXD;
}
static void header(uint16_t n,const uint8_t *p) {
    NRF_P1->OUTCLR=1<<6;
    while(n--) byte_io(*p++);
}
static int rd(uint16_t n,uint8_t *h,uint16_t m,uint8_t *p){
    header(n,h);
    while(m--) *p++=byte_io(0xff);
    NRF_P1->OUTSET=1<<6;
    return 0;
}
static int wr(uint16_t n,const uint8_t *h,uint16_t m,const uint8_t *p){
    header(n,h);
    while(m--) byte_io(*p++);
    NRF_P1->OUTSET=1<<6;
    return 0;
}
static int crcwr(uint16_t n,const uint8_t *h,uint16_t m,const uint8_t *p,uint8_t c){
    header(n,h);
    while(m--) byte_io(*p++);
    byte_io(c);
    NRF_P1->OUTSET=1<<6;
    return 0;
}
void deca_usleep(unsigned long us){uint32_t start=now();while(now()-start<us){}}
void deca_sleep(unsigned ms){deca_usleep(ms*1000u);}
decaIrqStatus_t decamutexon(void){return 0;} // driver runs only from main
void decamutexoff(decaIrqStatus_t state){(void)state;}
static void wake(void){
    NRF_P1->OUTSET=1u<<19;
    deca_sleep(1);
    NRF_P1->OUTCLR=1u<<19;
}
static struct dwt_spi_s bus={.readfromspi=rd,.writetospi=wr,.writetospiwithcrc=crcwr,
    .setslowrate=slow,.setfastrate=fast};
static struct dwt_probe_s probe={.spi=&bus,.wakeup_device_with_io=wake};
static dwt_config_t cfg={5,DWT_PLEN_128,DWT_PAC8,9,9,1,DWT_BR_6M8,
    DWT_PHRMODE_STD,DWT_PHRRATE_STD,129,DWT_STS_MODE_OFF,DWT_STS_LEN_64,DWT_PDOA_M0};
static dwt_txconfig_t power={0x34,0xfdfdfdfd,0};
bool radio_init(void) {
    NRF_P1->OUTSET=1<<6;
    NRF_P1->OUTCLR=1<<19;
    NRF_P1->DIRSET=(1<<6)|(1<<19);
    NRF_P0->PIN_CNF[29]=0;
    NRF_P0->DIRSET=(1<<3)|(1<<8);
    NRF_SPI2->PSEL.SCK=3; NRF_SPI2->PSEL.MISO=29; NRF_SPI2->PSEL.MOSI=8;
    slow();
    NRF_P0->OUTCLR=1<<25;
    NRF_P0->DIRSET=1<<25;
    deca_sleep(3);
    NRF_P0->DIRCLR=1<<25;
    deca_sleep(8);
    diag[3]=1;
    if(dwt_probe(&probe)!=DWT_SUCCESS) return false;
    diag[4]=dwt_readdevid();
    diag[3]=2;
    uint32_t start=now();
    while(!dwt_checkidlerc()) if(now()-start>50000) return false;
    diag[3]=3;
    if(dwt_initialise(DWT_DW_INIT)!=DWT_SUCCESS) return false;
    fast();
    diag[3]=4;
    if(dwt_configure(&cfg)!=DWT_SUCCESS) return false;
    dwt_configuretxrf(&power);
    dwt_setrxantennadelay(16385);
    dwt_settxantennadelay(16385);
    dwt_setlnapamode(DWT_LNA_ENABLE|DWT_PA_ENABLE);
    diag[3]=5;
    return true;
}

// DW3110 single-buffer mode. Read the length, adjusted 40-bit timestamp
// and payload before re-enabling RX. DW3000 user manual, register file 00.
unsigned read_frame(uint8_t *frame,unsigned capacity,uint64_t *ts){
    uint8_t info[]={0x41,0x30}, stamp[]={0x41,0x90}, rx[]={0x24};
    uint16_t length=0;
    rd(2,info,2,(uint8_t*)&length); // RX_FINFO at 00:4c
    unsigned count=(length&1023u)-2u;
    if(count>capacity || (count!=sizeof(frame_t) && count!=sizeof(tag_frame_t)))return 0;
    rd(2,stamp,5,(uint8_t*)ts); // RX_STAMP at 00:64
    rd(1,rx,count,frame); // RX_BUFFER_0 at 12:00
    return count;
}
