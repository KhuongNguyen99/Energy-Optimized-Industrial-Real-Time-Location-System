// T1 and T2 use the nRF RTC and LIS2DH12 while the DW3110 is in DEEPSLEEP.
// The DW timestamp counter restarts on wake. Only anchors measure time of arrival.
#include "app.h"
#include "motion.h"
#include "tag_schedule.h"

#define HZ TAG_RTC_HZ
#define MS(n) (((n)*HZ+999u)/1000u)
#define RTC_MASK 0xffffffu
#define SLOT MS((ROLE==5 ? 20 : 50))
#define RX_DONE (DWT_INT_RXFCG_BIT_MASK|SYS_STATUS_ALL_RX_ERR|SYS_STATUS_ALL_RX_TO)
#define PORT_IRQ GPIOTE_INTENSET_PORT_Msk
#define MOTION_PIN (1u<<16)
#define RADIO_PIN (1u<<2)
#define COMPARE RTC_INTENSET_COMPARE0_Msk
extern uint32_t __isr_vector;
volatile uint32_t diag[16];
static volatile bool movement, radio_event;
static bool crystal, sensor, ready;
static uint32_t phase, last_tx, tick32, rx_mark, target_open;
static tag_schedule_t schedule;
static uint8_t misses;
static bool locked, last_half;
static inline int32_t until(uint32_t target,uint32_t t){return (int32_t)(target-t);}
static uint32_t tick(void){
    // Sampled at least once a minute, well inside the 512 s RTC wrap.
    tick32+=(NRF_RTC1->COUNTER-tick32)&RTC_MASK;
    return tick32;
}
void RTC1_IRQHandler(void){
    NRF_RTC1->EVENTS_COMPARE[0]=0;
    NRF_RTC1->INTENCLR=COMPARE;
    __DSB();
}
void GPIOTE_IRQHandler(void){
    if(NRF_GPIOTE->EVENTS_PORT){
        NRF_GPIOTE->INTENCLR=PORT_IRQ;
        NRF_GPIOTE->EVENTS_PORT=0;
        movement=true;
    }
    if(NRF_GPIOTE->EVENTS_IN[0]){
        NRF_GPIOTE->EVENTS_IN[0]=0;
        radio_event=true;
    }
    __DSB();
}
static bool pending_motion(void){
    return sensor && (movement || (NRF_P0->IN&MOTION_PIN));
}
// WFI with masked interrupts closes the check-to-sleep race. A pending
// enabled IRQ wakes the core and is served when interrupts are unmasked.
enum { TIME_ONLY, CHECK_MOTION, CHECK_RADIO };
static void rest(uint32_t deadline,unsigned reason){
    NRF_RTC1->INTENCLR=COMPARE;
    NRF_RTC1->CC[0]=deadline&RTC_MASK;
    NRF_RTC1->EVENTS_COMPARE[0]=0;
    NVIC_ClearPendingIRQ(RTC1_IRQn);
    NRF_RTC1->INTENSET=COMPARE;
    for(;;){
        __disable_irq();
        int32_t left=until(deadline,tick());
        bool done=(left<=0) || (reason==CHECK_MOTION && pending_motion()) ||
                  (reason==CHECK_RADIO && (radio_event || (NRF_P1->IN&RADIO_PIN)));
        if(!done && left>3){__DSB();__WFI();}
        __enable_irq();
        if(done)break;
    }
    NRF_RTC1->INTENCLR=COMPARE;
}
static void clocks(void){
    SCB->VTOR=(uint32_t)&__isr_vector;
    __DSB();__ISB();
    NRF_TIMER2->BITMODE=3;NRF_TIMER2->PRESCALER=4;NRF_TIMER2->TASKS_START=1;
    NRF_CLOCK->LFCLKSRC=CLOCK_LFCLKSRC_SRC_Xtal;
    NRF_CLOCK->EVENTS_LFCLKSTARTED=0;
    NRF_CLOCK->TASKS_LFCLKSTART=1;
    while(!NRF_CLOCK->EVENTS_LFCLKSTARTED && now()<900000u){}
    crystal=(NRF_CLOCK->LFCLKSTAT&CLOCK_LFCLKSTAT_SRC_Msk)==CLOCK_LFCLKSTAT_SRC_Xtal;
    if(!crystal){
        NRF_CLOCK->TASKS_LFCLKSTOP=1;
        deca_usleep(200);
        NRF_CLOCK->LFCLKSRC=0;NRF_CLOCK->TASKS_LFCLKSTART=1;
    }
    NRF_RTC1->PRESCALER=0;
    NRF_RTC1->TASKS_START=1;
    NVIC_SetPriority(RTC1_IRQn,3);NVIC_EnableIRQ(RTC1_IRQn);
    NVIC_SetPriority(GPIOTE_IRQn,2);NVIC_EnableIRQ(GPIOTE_IRQn);
    NRF_POWER->TASKS_LOWPWR=1;
    diag[0]=0x54414700u| (ROLE-4);
    diag[1]=NRF_CLOCK->LFCLKSTAT;
}
static void sample_motion(void){
    if(!sensor)return;
    if(motion_status() & 0xff00u){
        sensor=false;NRF_GPIOTE->INTENCLR=PORT_IRQ;
        return;
    }
    if(!pending_motion()){
        NRF_GPIOTE->INTENSET=PORT_IRQ;
        return;
    }
    NRF_GPIOTE->INTENCLR=PORT_IRQ;
    movement=false;
    bool moved=motion_take();
    if(moved){
        tag_motion(&schedule,tick());
        diag[7]++;
    }
    diag[2]=motion_status();
    // In active mode we read the latch once per blink. Re-arm the
    // low-power GPIO wake when the sensor output has deasserted.
    NRF_GPIOTE->EVENTS_PORT=0;
    if(!(NRF_P0->IN&MOTION_PIN))NRF_GPIOTE->INTENSET=PORT_IRQ;
}
static bool fast_reports(void){
    return !sensor || tag_fast(&schedule,tick(),locked);
}
static void start_timer(void){
    NRF_TIMER2->TASKS_START=1;
}
static void stop_timer(void){
    NRF_TIMER2->TASKS_STOP=1;
}
static void radio_down(void){
    if(ready){
        dwt_forcetrxoff();
        dwt_configuresleep(DWT_CONFIG|DWT_PGFCAL,DWT_WAKE_CSN|DWT_SLP_EN);
        dwt_entersleep(DWT_DW_IDLE);
        diag[8]++;
    }
    NRF_SPI2->ENABLE=0;
    NRF_P0->PIN_CNF[29]=2; // disconnect MISO input
    NRF_P1->PIN_CNF[2]=2;
    stop_timer();
}
static bool radio_up(void){
    start_timer();
    if(ready){
        // Wake via CS. Keep the CPU asleep through crystal startup.
        NRF_P1->OUTCLR=1<<6;
        stop_timer();
        rest(tick()+MS(2),TIME_ONLY);
        NRF_P1->OUTSET=1<<6;
        rest(tick()+MS(1),TIME_ONLY);
        start_timer();
        NRF_P0->PIN_CNF[29]=0;
        NRF_SPI2->ENABLE=1;
        uint32_t start=now();
        while(now()-start<2500u){
            if(dwt_readdevid()==diag[4] && dwt_checkidlerc()){
                dwt_restoreconfig();
                diag[9]++;
                return true;
            }
        }
        diag[10]++;
    }
    ready=radio_init();
    return ready;
}
static void listen(void){
    dwt_writesysstatuslo(RX_DONE);
    radio_event=false;
    dwt_rxenable(DWT_START_RX_IMMEDIATE);
}
static bool sync_open(uint32_t end,uint32_t *epoch){
    NRF_P1->PIN_CNF[2]=0;
    NRF_GPIOTE->CONFIG[0]=GPIOTE_CONFIG_MODE_Event | (2u<<GPIOTE_CONFIG_PSEL_Pos) |
        GPIOTE_CONFIG_PORT_Msk | (GPIOTE_CONFIG_POLARITY_LoToHi<<GPIOTE_CONFIG_POLARITY_Pos);
    NRF_GPIOTE->EVENTS_IN[0]=0;
    NRF_GPIOTE->INTENSET=1;
    dwt_setinterrupt(RX_DONE,0,DWT_ENABLE_INT_ONLY);
    listen();
    bool got=false;
    while(until(end,tick())>0){
        stop_timer();
        rest(end,CHECK_RADIO);
        start_timer();
        uint32_t mark=tick();
        uint32_t s=dwt_readsysstatuslo();
        if(s&DWT_INT_RXFCG_BIT_MASK){
            frame_t f={0};
            uint64_t ts=0;
            read_frame((uint8_t*)&f,sizeof(f),&ts);
            if(f.marker==0xc5 && f.net==0xb7 && f.kind==0 && f.seq==(uint8_t)f.epoch &&
               f.signature[0]=='U' && f.signature[1]=='1'){
                *epoch=f.epoch;rx_mark=mark;got=true;diag[6]++;break;
            }
        }
        if(s&RX_DONE)listen();
        else radio_event=false;
    }
    dwt_setinterrupt(0,0,DWT_ENABLE_INT_ONLY);
    NRF_GPIOTE->INTENCLR=1;
    NRF_GPIOTE->CONFIG[0]=0;
    return got;
}
static bool send_tag(uint32_t epoch,bool half){
    // Wake a second time for TX. The anchor accepts a +/-2 ms window.
    // Actual arrival times are measured in hardware by all four anchors.
    uint32_t slot=rx_mark+SLOT+(half ? HZ/2 : 0);
    if(half)rest(slot-MS(19),TIME_ONLY);
    motion_collect();
    sample_motion();
    tag_frame_t f={.header={0xc5,(uint8_t)epoch,0xb7,ROLE-3,epoch,{'U','1'}},
                   .sample=motion_snapshot()};
    if(!sensor)f.sample=(motion_record_t){0};
    else if(tag_moving(&schedule,tick()))f.sample.flags|=1;
    rest(slot-MS(4),TIME_ONLY);
    if(!radio_up())return false;
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    dwt_writetxdata(sizeof(f),(uint8_t*)&f,0);
    dwt_writetxfctrl(sizeof(f)+2,0,1);
    stop_timer();
    rest(slot,TIME_ONLY);
    start_timer();
    if(until(tick(),slot)>(int32_t)MS(1))return false;
    if(dwt_starttx(DWT_START_TX_IMMEDIATE)!=DWT_SUCCESS)return false;
    uint32_t start=now();
    while(!(dwt_readsysstatuslo()&DWT_INT_TXFRS_BIT_MASK)){
        if(now()-start>2500u)return false;
    }
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    diag[5]++;diag[11]=epoch;
    return true;
}
static void broadcast(uint32_t epoch,bool half){
    bool sent=send_tag(epoch,half);
    radio_down();
    if(sent){
        if(sensor)tag_tx_complete(&schedule);
        last_half=half;
        motion_sent();
        led(4,true);
        rest(tick()+MS(20),TIME_ONLY);
        led(4,false);
    }else diag[14]++;
}
// Drain the 32-sample FIFO before it wraps at 25 Hz. The radio stays
// asleep, and the final short batch fits between sync and the tag slot.
static bool drain_before(uint32_t deadline, bool active){
    uint32_t t=tick();
    if(!sensor || until(deadline,t)<(int32_t)MS(940))return false;
    rest(t+MS(900),active?TIME_ONLY:CHECK_MOTION);
    motion_collect();
    return true;
}
static void wait_cycle(void){
    for(;;){
        sample_motion();
        bool active=fast_reports();
        diag[12]=schedule.moving;
        uint32_t t=tick(), target;
        if(locked){
            uint32_t elapsed=t-phase;
            unsigned seconds=active ? elapsed/HZ+1 : 60;
            if(seconds>60)seconds=60;
            target=phase+seconds*HZ;
            // Allow startup, beacon jitter and drift since last measurement.
            uint32_t guard=MS(crystal ? 9 : 12+seconds);
            uint32_t deadline=target-guard;
            // The quiet threshold changes the motion bit, not the slot rate.
            // Only a completed transmission can finish the burst while locked.
            if(drain_before(deadline,active))continue;
            if(until(deadline,t)>0)rest(deadline,active?TIME_ONLY:CHECK_MOTION);
            if(!active && pending_motion())continue;
            diag[13]=target_open=target;
            return;
        }
        // No reference present: do not leave the receiver on indefinitely.
        unsigned retry=misses<=2 ? 2 : (active ? 4 : 60);
        target=last_tx+retry*HZ;
        if(drain_before(target,active)){
            if(!active && pending_motion()){sample_motion();if(fast_reports())return;}
            continue;
        }
        if(until(target,t)>0)rest(target,active?TIME_ONLY:CHECK_MOTION);
        if(!active && pending_motion()){sample_motion();if(fast_reports())return;continue;}
        return;
    }
}
int main(void){
    static const uint8_t pins[]={4,5,22,14};
    for(unsigned i=0;i<sizeof(pins);i++){led(pins[i],false);NRF_P0->DIRSET=1u<<pins[i];}
    clocks();
    sensor=motion_init();
    diag[2]=motion_status();
    if(sensor)NRF_GPIOTE->INTENSET=PORT_IRQ;
    if(sensor)rest(tick()+MS(100),TIME_ONLY);
#ifdef TAG_BENCH
    // Bench only. Exercise the sensor wake path without moving the board.
    rest(tick()+MS(400),TIME_ONLY);
    sample_motion();
    motion_test_set(true);
    rest(tick()+MS(350),CHECK_MOTION);
    sample_motion();
    motion_test_set(false);
#endif
    for(;;){
        bool scheduled=locked;
        uint32_t epoch=0;
        if(!scheduled && sensor)motion_collect();
        bool up=radio_up();
        uint32_t end=scheduled ? target_open+MS(crystal?7:75) : tick()+MS(1020);
        bool got=up && sync_open(end,&epoch);
        radio_down();
        if(got){
            locked=true;phase=rx_mark;misses=0;
            sample_motion();
            // Preserve the half-second offset for a full 60 s of quiet.
            // Moving and final stationary reports use both slots. Recheck
            // after slot one so report ten never causes an eleventh blink.
            if(last_half && !fast_reports()){
                motion_collect();
                broadcast(epoch,true);
            }else{
                broadcast(epoch,false);
                sample_motion();
                if(fast_reports())broadcast(epoch,true);
            }
        }else{
            diag[15]++;
            if(misses<255)misses++;
            locked=false;
        }
        last_tx=tick();
        wait_cycle();
    }
}
