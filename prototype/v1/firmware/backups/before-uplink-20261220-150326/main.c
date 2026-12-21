#include "app.h"
// Anchor firmware. Tag firmware is in tag.c.
// A1 sends sync marks at 0 and 100 ms. T1/T2 use 20/50 and 520/550 ms.
// Times use DW hardware timestamps. No BLE or MCU arrival time enters TDoA.
volatile uint32_t diag[16];
#define TICKS_MS 63897600ULL
#define HI_MS 249600u
#define MASK40 ((1ULL<<40)-1)
#define RX_EVENTS (DWT_INT_RXFCG_BIT_MASK|SYS_STATUS_ALL_RX_ERR|SYS_STATUS_ALL_RX_TO)
enum {OPEN=0,CLOSE=1,TAG1=2,TAG2=3};
static motion_report_t motion[2];
static report_t reports[2];
static uint64_t start_ts;
static uint32_t last_report,opened_at,cycle;
static bool active,closed;
static void service(void) {
    if(ROLE<=4) ble_poll();
    led(4,(now()/500000)&1);
}
static void listen(void){
    dwt_writesysstatuslo(RX_EVENTS);
    dwt_rxenable(DWT_START_RX_IMMEDIATE);
}
static bool transmit(unsigned kind,uint32_t epoch,uint32_t at,uint64_t *ts) {
    frame_t f={0xc5,(uint8_t)epoch,0xb7,kind,epoch,{'U','1'}};
    dwt_forcetrxoff();
    dwt_writesysstatuslo(RX_EVENTS|DWT_INT_TXFRS_BIT_MASK);
    dwt_writetxdata(sizeof(f),(uint8_t*)&f,0);
    dwt_writetxfctrl(sizeof(f)+2,0,1);
    dwt_setdelayedtrxtime(at&~1u);
    if(dwt_starttx(DWT_START_TX_DELAYED)!=DWT_SUCCESS) return false;
    uint32_t t=now();
    while(!(dwt_readsysstatuslo()&DWT_INT_TXFRS_BIT_MASK)){
        if(now()-t>80000){dwt_forcetrxoff();return false;}
        service();
    }
    *ts=0;
    dwt_readtxtimestamp((uint8_t*)ts);
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    diag[5]++;
    return true;
}
static void begin(uint32_t epoch,uint64_t ts){
    for(unsigned i=0;i<2;i++){
        uint32_t sample=epoch*2+i;
        reports[i]=(report_t){{'U','1'},ROLE,8|(i<<4),sample,0,{0,0}};
        motion[i]=(motion_report_t){.prefix={'M','1'},.id=ROLE,.epoch=sample};
    }
    cycle=epoch;opened_at=now();
    start_ts=ts;active=true;closed=false;
}
static void finish(uint64_t ts){
    uint64_t span=(ts-start_ts)&MASK40;
    for(unsigned i=0;i<2;i++){
        reports[i].span=(uint32_t)span;
        if(span>99*TICKS_MS && span<101*TICKS_MS)reports[i].flags|=1;
    }
    closed=true;
}
static void publish_cycle(void){
    for(unsigned i=0;i<2;i++){
        if(i && !(reports[i].flags&6))continue;
        publish(&reports[i]);
        if(motion[i].present)publish_motion(&motion[i]);
    }
    last_report=now();active=false;
}
static tag_frame_t rx_frame __attribute__((aligned(4)));
static unsigned rx_size;
static uint64_t rx_time;
static __attribute__((noinline)) bool fetch(void){
    uint32_t s=dwt_readsysstatuslo();
    if(!(s&RX_EVENTS))return false;
    memset(&rx_frame,0,sizeof(rx_frame));
    rx_time=0;
    rx_size=0;
    if(s&DWT_INT_RXFCG_BIT_MASK)
        rx_size=read_frame((uint8_t*)&rx_frame,sizeof(rx_frame),&rx_time);
    listen();
    frame_t f=rx_frame.header;
    if(!rx_size || (f.kind<=CLOSE && rx_size!=sizeof(frame_t)))return false;
    if(f.marker!=0xc5 || f.net!=0xb7 || f.seq!=(uint8_t)f.epoch ||
        f.signature[0]!='U' || f.signature[1]!='1')return false;

    return true;
}
static void receive(void){
    if(!fetch())return;
    frame_t f=rx_frame.header;
    uint64_t ts=rx_time;
    diag[14]=f.epoch;diag[15]=(f.kind<<24)|(ts>>16);
    diag[6]++;
    if(f.kind==OPEN && ROLE!=1)begin(f.epoch,ts);
    if(!active || f.epoch!=cycle)return;
    if(f.kind==CLOSE && ROLE!=1 && !closed)finish(ts);
    if(f.kind==TAG1 || f.kind==TAG2){
        uint64_t dt=(ts-start_ts)&MASK40;
        unsigned half=dt>500*TICKS_MS;
        // Send the residual in 32 bits. PC restores the nominal 500 ms
        // before scaling the full interval by this anchor's clock rate.
        if(half)dt-=500*TICKS_MS;
        unsigned slot=f.kind==TAG1?20:50;
        if(dt>(slot-2)*TICKS_MS && dt<(slot+2)*TICKS_MS){
            unsigned index=f.kind-TAG1;
            report_t *r=&reports[half];
            if(r->flags&(1u<<(index+1)))return;
            r->tag[index]=(uint32_t)dt;
            r->flags|=1u<<(f.kind-1);
            if(rx_size==sizeof(tag_frame_t)){
                motion[half].tag[index]=rx_frame.sample;
                motion[half].present|=1u<<index;
            }
        }
    }
}
int main(void){
    for(unsigned i=0;i<4;i++){
        unsigned pin=((uint8_t[]){4,5,22,14})[i];
        led(pin,false);NRF_P0->DIRSET=1<<pin;
    }
    NRF_TIMER2->BITMODE=3;NRF_TIMER2->PRESCALER=4;NRF_TIMER2->TASKS_START=1;
    if(ROLE<=4)ble_init();
    bool ok=radio_init();led(14,!ok);
    uint32_t epoch=0,next=0;
    if(ok){
        if(ROLE==1)next=(dwt_readsystimestamphi32()+10*HI_MS)&~1u;
        else listen();
    }
    last_report=now();
    for(;;){
        service();
        if(active && now()-opened_at>=580000u)publish_cycle();
        if(ok && ROLE==1){
            uint64_t stamp;
            bool closing=active && !closed;
            uint32_t target=next+(closing?100*HI_MS:0);
            // DW3110 latches SYS_TIME until an SPI write. Zero clears no status bits.
            dwt_writesysstatuslo(0);
            int32_t left=(int32_t)(target-dwt_readsystimestamphi32());
            if(left<=(int32_t)(6*HI_MS)){
                if(left<=0 || !transmit(closing?CLOSE:OPEN,epoch,target,&stamp)){
                    diag[7]++;active=false;
                }else if(closing){finish(stamp);listen();}
                else {begin(epoch,stamp);listen();}
                if(!active || closing){epoch++;next+=1000*HI_MS;}
            }else if(active)receive();
        }else if(ok)receive();
        if(!active && now()-last_report>1050000u){
            report_t lost={{'U','1'},ROLE,ok?8:0,cycle*2,0,{0,0}};
            publish(&lost);last_report+=1000000u;
        }
    }
}
