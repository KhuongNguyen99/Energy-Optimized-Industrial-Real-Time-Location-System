#include "app.h"

// Anchor-only clock synchronization. Tags have no receive windows. A1 uses
// its own hardware TX timestamp in the same way A2-A4 use their RX timestamps.
#define HI_MS 249600u
#define BEACON_STEP (100u*HI_MS)
#define RX_EVENTS (DWT_INT_RXFCG_BIT_MASK|SYS_STATUS_ALL_RX_ERR|SYS_STATUS_ALL_RX_TO)
volatile uint32_t diag[16];
static uplink_t batch;
static uint32_t last_mark, last_batch;
static bool ready;

static void service(void){
    ble_poll();
    led(4,(now()/500000)&1);
}

static void listen(void){
    dwt_writesysstatuslo(RX_EVENTS);
    dwt_rxenable(DWT_START_RX_IMMEDIATE);
}

static void publish_batch(void){
    report_t beat=uplink_heartbeat(&batch,ROLE,ready);
    publish(&beat);
    for(unsigned i=0;i<batch.count;i++)publish_blink(&batch.records[i]);
    batch.pending=batch.count=0;
    last_batch=now();
}

static void mark(uint32_t index,uint64_t stamp){
    uplink_mark(&batch,index,stamp);
    last_mark=now();
    // Every tenth beacon closes the previous second, including the last
    // bracket. If its boundary was lost, flush on the next available mark.
    if(index%10u==0 || last_mark-last_batch>1050000u)publish_batch();
}

static bool transmit_mark(uint32_t index,uint32_t target,uint64_t *stamp){
    frame_t f={0xc5,(uint8_t)index,0xb7,BEACON,index,{'U','2'}};
    dwt_forcetrxoff();
    dwt_writesysstatuslo(RX_EVENTS|DWT_INT_TXFRS_BIT_MASK);
    dwt_writetxdata(sizeof(f),(uint8_t*)&f,0);
    dwt_writetxfctrl(sizeof(f)+2,0,1);
    dwt_setdelayedtrxtime(target&~1u);
    if(dwt_starttx(DWT_START_TX_DELAYED)!=DWT_SUCCESS)return false;
    uint32_t t=now();
    while(!(dwt_readsysstatuslo()&DWT_INT_TXFRS_BIT_MASK)){
        if(now()-t>10000u){dwt_forcetrxoff();return false;}
        service();
    }
    *stamp=0;
    dwt_readtxtimestamp((uint8_t*)stamp);
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    diag[5]++;
    return true;
}

static void receive(void){
    uint32_t status=dwt_readsysstatuslo();
    if(!(status&RX_EVENTS))return;
    tag_frame_t frame={0};
    uint64_t stamp=0;
    unsigned size=0;
    if(status&DWT_INT_RXFCG_BIT_MASK)
        size=read_frame((uint8_t*)&frame,sizeof(frame),&stamp);
    // Minimize the blind interval between asynchronous packets.
    listen();
    if(!uplink_frame_valid(&frame,size))return;
    const frame_t *f=&frame.header;
    if(f->kind==BEACON){
        if(ROLE!=1)mark(f->epoch,stamp);
        return;
    }
    diag[6]++;
    diag[14]=f->epoch;
    diag[15]=(f->kind<<24)|(stamp>>16);
    if(!uplink_blink(&batch,ROLE,&frame,stamp))diag[7]++;
}

int main(void){
    diag[0]=0x414e4300u|ROLE;
    for(unsigned i=0;i<4;i++){
        unsigned pin=((uint8_t[]){4,5,22,14})[i];
        led(pin,false);NRF_P0->DIRSET=1<<pin;
    }
    NRF_TIMER2->BITMODE=3;NRF_TIMER2->PRESCALER=4;NRF_TIMER2->TASKS_START=1;
    ble_init();
    ready=radio_init();led(14,!ready);
    uint32_t index=0,next=0;
    if(ready){
        if(ROLE==1)next=(dwt_readsystimestamphi32()+10*HI_MS)&~1u;
        listen();
    }
    last_batch=now();
    for(;;){
        service();
        if(ready)receive();
        if(ready && ROLE==1){
            // SYS_TIME latches until an SPI write. Writing zero clears no bits.
            dwt_writesysstatuslo(0);
            int32_t left=(int32_t)(next-dwt_readsystimestamphi32());
            if(left<=(int32_t)(2*HI_MS)){
                uint64_t stamp;
                bool sent=left>0 && transmit_mark(index,next,&stamp);
                if(left>0)listen();
                if(sent)mark(index,stamp);
                else {diag[7]++;uplink_lost(&batch);}
                next+=BEACON_STEP;
                index++;
            }
        }
        if(batch.have_mark && now()-last_mark>150000u)uplink_lost(&batch);
        // Continue forwarding motion while A1 is absent. Never supply stale
        // timestamps to the position solver or wait indefinitely for sync.
        if(!batch.have_mark && now()-last_batch>=1000000u)publish_batch();
    }
}
