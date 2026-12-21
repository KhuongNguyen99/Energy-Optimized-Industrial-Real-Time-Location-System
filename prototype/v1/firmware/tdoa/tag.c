// T1 and T2 transmit independently. The nRF RTC and LIS2DH12 run while
// the DW3110 is in DEEPSLEEP; only anchors measure time of arrival.
#include "app.h"
#include "motion.h"
#include "tag_schedule.h"

#define HZ TAG_RTC_HZ
#define MS(n) (((n)*HZ+999u)/1000u)
#define RTC_MASK 0xffffffu
#define PORT_IRQ GPIOTE_INTENSET_PORT_Msk
#define MOTION_PIN (1u<<MOTION_INT_PIN)
#define COMPARE RTC_INTENSET_COMPARE0_Msk
extern uint32_t __isr_vector;
volatile uint32_t diag[16];
static volatile bool movement;
static bool sensor, ready;
static uint32_t tick32, sequence;
static tag_schedule_t schedule;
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
    __DSB();
}
static bool pending_motion(void){
    return sensor && (movement || (NRF_P0->IN&MOTION_PIN));
}
// WFI with masked interrupts closes the check-to-sleep race. A pending
// enabled IRQ wakes the core and is served when interrupts are unmasked.
enum { TIME_ONLY, CHECK_MOTION };
static void rest(uint32_t deadline,unsigned reason){
    NRF_RTC1->INTENCLR=COMPARE;
    NRF_RTC1->CC[0]=deadline&RTC_MASK;
    NRF_RTC1->EVENTS_COMPARE[0]=0;
    NVIC_ClearPendingIRQ(RTC1_IRQn);
    NRF_RTC1->INTENSET=COMPARE;
    for(;;){
        __disable_irq();
        int32_t left=until(deadline,tick());
        bool done=(left<=0) || (reason==CHECK_MOTION && pending_motion());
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
    bool crystal=(NRF_CLOCK->LFCLKSTAT&CLOCK_LFCLKSTAT_SRC_Msk)==CLOCK_LFCLKSTAT_SRC_Xtal;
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
    diag[0]=0x54414700u|(ROLE-4);
    diag[1]=NRF_CLOCK->LFCLKSTAT;
}
static uint32_t boot_seed(void){
    uint32_t seed=now()^(tick()<<8)^((uint32_t)ROLE*0x9e3779b9u);
    NRF_RNG->TASKS_START=1;
    for(unsigned i=0;i<4;i++){
        NRF_RNG->EVENTS_VALRDY=0;
        uint32_t start=now();
        while(!NRF_RNG->EVENTS_VALRDY && now()-start<5000u){}
        if(NRF_RNG->EVENTS_VALRDY)seed=(seed<<8)^(seed>>24)^NRF_RNG->VALUE;
        else seed^=now();
    }
    NRF_RNG->TASKS_STOP=1;
    return seed ? seed : 0x6d2b79f5u;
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
    if(motion_take()){
        tag_motion(&schedule,tick());
        diag[7]++;
    }
    diag[2]=motion_status();
    NRF_GPIOTE->EVENTS_PORT=0;
    if(!(NRF_P0->IN&MOTION_PIN))NRF_GPIOTE->INTENSET=PORT_IRQ;
}
static void start_timer(void){NRF_TIMER2->TASKS_START=1;}
static void stop_timer(void){NRF_TIMER2->TASKS_STOP=1;}
static void radio_down(void){
    if(ready){
        dwt_forcetrxoff();
        dwt_configuresleep(DWT_CONFIG|DWT_PGFCAL,DWT_WAKE_CSN|DWT_SLP_EN);
        dwt_entersleep(DWT_DW_IDLE);
        diag[8]++;
    }
    NRF_SPI2->ENABLE=0;
    NRF_P0->PIN_CNF[29]=2; // disconnect MISO input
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
static bool send_tag(uint32_t epoch,bool *stationary_frame){
    if(sensor)motion_collect();
    sample_motion();
    tag_frame_t f={.header={0xc5,(uint8_t)epoch,0xb7,ROLE-3,epoch,{'U','2'}},
                   .sample=sensor ? motion_snapshot() : (motion_record_t){0}};
    if(sensor && tag_moving(&schedule,tick()))f.sample.flags|=1;
    *stationary_frame=sensor && !(f.sample.flags&1u);
    if(!radio_up())return false;
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    dwt_writetxdata(sizeof(f),(uint8_t*)&f,0);
    dwt_writetxfctrl(sizeof(f)+2,0,1);
    if(dwt_starttx(DWT_START_TX_IMMEDIATE)!=DWT_SUCCESS)return false;
    uint32_t start=now();
    while(!(dwt_readsysstatuslo()&DWT_INT_TXFRS_BIT_MASK)){
        if(now()-start>2500u)return false;
    }
    dwt_writesysstatuslo(DWT_INT_TXFRS_BIT_MASK);
    diag[5]++;diag[11]=epoch;
    return true;
}
static void broadcast(void){
    uint32_t epoch=sequence++;
    bool stationary_frame=false;
    bool sent=send_tag(epoch,&stationary_frame);
    radio_down();
    tag_attempt(&schedule,tick(),sent,stationary_frame,!sensor);
    if(sent)motion_sent();
    else diag[14]++;
}
static void wait_cycle(void){
    for(;;){
        sample_motion();
        uint32_t t=tick(), target=tag_target(&schedule);
        diag[12]=schedule.moving;
        diag[13]=target;
        if(until(target,t)<=0)return;
        // The 25 Hz, 32-sample FIFO must be drained before it wraps.
        uint32_t chunk=until(target,t)>(int32_t)MS(900) ? t+MS(900) : target;
        bool wake=sensor && !tag_fast(&schedule,t) && !pending_motion();
        rest(chunk,wake ? CHECK_MOTION : TIME_ONLY);
        if(sensor)motion_collect();
    }
}
int main(void){
    static const uint8_t pins[]={4,5,22,14};
    for(unsigned i=0;i<sizeof(pins);i++){led(pins[i],false);NRF_P0->DIRSET=1u<<pins[i];}
    clocks();
    uint32_t seed=boot_seed();
    stop_timer();
    sensor=motion_init();
    diag[2]=motion_status();
    if(sensor)NRF_GPIOTE->INTENSET=PORT_IRQ;
    if(sensor)rest(tick()+MS(100),TIME_ONLY);
    tag_init(&schedule,tick(),seed^0x9e3779b9u);
    sequence=tag_random(&schedule)^seed;
#ifdef TAG_BENCH
    rest(tick()+MS(400),TIME_ONLY);
    sample_motion();
    motion_test_set(true);
    rest(tick()+MS(350),CHECK_MOTION);
    sample_motion();
    motion_test_set(false);
#endif
    for(;;){
        wait_cycle();
        broadcast();
    }
}
