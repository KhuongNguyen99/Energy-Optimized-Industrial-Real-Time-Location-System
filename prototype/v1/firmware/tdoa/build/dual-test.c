#include "app.h"
volatile report_t captured[12];
void ble_init(void){}
void ble_poll(void){if(now()>14000000u) NVIC_SystemReset();}
void publish(report_t *r){
    if(diag[9]<12)captured[diag[9]]= *r;
    diag[9]++;
}
