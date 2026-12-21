#include "app.h"
// Roles 1..4 are anchors. Roles 5,6 are tags. One frame per tag per epoch.
// A1 sends sync marks at 0 and 100 ms. T1 and T2 reply at 20 and 50 ms.
// Times use DW hardware timestamps. No BLE or MCU arrival time enters TDoA.
volatile uint32_t diag[16];
#define TICKS_MS 63897600ULL
#define HI_MS 249600u
#define MASK40 ((1ULL<<40)-1)
#define RX_EVENTS (DWT_INT_RXFCG_BIT_MASK|SYS_STATUS_ALL_RX_ERR|SYS_STATUS_ALL_RX_TO)
enum {OPEN=0,CLOSE=1,TAG1=2,TAG2=3};
typedef struct {uint8_t marker,seq,net,kind;uint32_t epoch;uint8_t signature[2];}
    __attribute__((packed)) frame_t;
static report_t r={{'U','1'},ROLE,0,0,0,{0,0}};
static uint64_t start_ts;
static uint32_t last_report;
static bool active;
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
    r=(report_t){{'U','1'},ROLE,8,epoch,0,{0,0}};
    start_ts=ts;active=true;
}
static void finish(uint64_t ts){
    uint64_t span=(ts-start_ts)&MASK40;
    r.span=(uint32_t)span;
    if(span>99*TICKS_MS && span<101*TICKS_MS) r.flags|=1;
    publish(&r);last_report=now();active=false;
}
static frame_t rx_frame __attribute__((aligned(4)));
static uint64_t rx_time;
static __attribute__((noinline)) bool fetch(void){
    uint32_t s=dwt_readsysstatuslo();
    if(!(s&RX_EVENTS))return false;
    memset(&rx_frame,0,sizeof(rx_frame));
    rx_time=0;
    if(s&DWT_INT_RXFCG_BIT_MASK)
        read_frame((uint8_t*)&rx_frame,sizeof(rx_frame),&rx_time);
    listen();
    frame_t f=rx_frame;
    if(f.marker!=0xc5 || f.net!=0xb7 || f.seq!=(uint8_t)f.epoch ||
        f.signature[0]!='U' || f.signature[1]!='1')return false;

    return true;
}
static void receive(void){
    if(!fetch())return;
    frame_t f=rx_frame;
    uint64_t ts=rx_time;
    diag[14]=f.epoch;diag[15]=(f.kind<<24)|(ts>>16);
    diag[6]++;
    if(ROLE>=5){
        if(f.kind==OPEN && (!active || f.epoch!=r.epoch)){
            uint64_t sent;
            active=true;r.epoch=f.epoch;
            bool ok=transmit(ROLE-3,f.epoch,(ts>>8)+(ROLE==5?20:50)*HI_MS,&sent);
            led(22,ok);listen();
        }
        return;
    }
    if(f.kind==OPEN && ROLE!=1)begin(f.epoch,ts);
    if(!active || f.epoch!=r.epoch)return;
    if(f.kind==CLOSE && ROLE!=1)finish(ts);
    if(f.kind==TAG1 || f.kind==TAG2){
        uint64_t dt=(ts-start_ts)&MASK40;
        unsigned slot=f.kind==TAG1?20:50;
        if(dt>(slot-2)*TICKS_MS && dt<(slot+2)*TICKS_MS){
            r.tag[f.kind-TAG1]=(uint32_t)dt;
            r.flags|=1u<<(f.kind-1);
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
        if(ok && ROLE==1){
            uint64_t stamp;
            uint32_t target=next+(active?100*HI_MS:0);
            // DW3110 latches SYS_TIME until an SPI write. Zero clears no status bits.
            dwt_writesysstatuslo(0);
            int32_t left=(int32_t)(target-dwt_readsystimestamphi32());
            if(left<=(int32_t)(6*HI_MS)){
                if(left<=0 || !transmit(active?CLOSE:OPEN,epoch,target,&stamp)){
                    diag[7]++;active=false;
                }else if(active)finish(stamp);
                else {begin(epoch,stamp);listen();}
                if(!active){epoch++;next+=1000*HI_MS;}
            }else if(active)receive();
        }else if(ok)receive();
        if(ROLE<=4 && now()-last_report>1050000u){
            report_t lost={{'U','1'},ROLE,ok?8:0,r.epoch,0,{0,0}};
            publish(&lost);last_report+=1000000u;
        }
    }
}
