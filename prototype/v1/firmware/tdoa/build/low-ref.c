#include "app.h"
volatile report_t captured[364];
volatile motion_report_t readings[364];
void publish_motion(const motion_report_t *r){
    if(r->epoch<364)readings[r->epoch]=*r;
}
void ble_init(void){}
void ble_poll(void){if(now()>182000000u) NVIC_SystemReset();}
void publish(report_t *r){
    if(r->epoch<364)captured[r->epoch]= *r;
    diag[9]++;
}
