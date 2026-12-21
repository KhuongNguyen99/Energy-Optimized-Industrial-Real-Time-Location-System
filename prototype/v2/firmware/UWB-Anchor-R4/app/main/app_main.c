#include <inttypes.h>
#include "sdkconfig.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/inet.h"
#include "lwip/sockets.h"
#include "r3_ethernet.h"
#include "r3_esp_radio.h"

#if !CONFIG_IDF_TARGET_ESP32
#error R3 requires the ESP32 WROOM target
#endif
#if CONFIG_R3_ANCHOR_ID == 0
#error Configure a unique nonzero R3 anchor ID in menuconfig
#endif
_Static_assert(sizeof(CONFIG_R3_DESTINATION_IPV4)>1,
               "Configure the R3 receiver IPv4 address in menuconfig");

#ifdef CONFIG_R3_DIRECTIONAL
#if CONFIG_R3_STS_QUALITY <= 0
#error Configure the validated nonzero STS threshold before enabling directional operation
#endif
extern bool r3_session_prepare(uint8_t channel, bool first);
#endif
static const char *TAG="r3_app";
static r3_context_t receiver;
static r3_qm_t radio;

/* Executed only by the owner of the non-atomic radio diagnostics. */
static void diagnostics(bool halted) {
    r3_counters_t q;
    r3_counters(&receiver,&q);
    ESP_LOGI(TAG,"halted=%u accepted=%"PRIu32" invalid=%"PRIu32
        " queue_drops=%"PRIu32" high_water=%"PRIu32" sent=%"PRIu32
        " network_errors=%"PRIu32" network_records_lost=%"PRIu32,
        (unsigned)halted,q.accepted,q.invalid,q.queue_drops,q.queue_high_water,
        q.packets_sent,q.network_errors,q.network_records_lost);
    ESP_LOGI(TAG,"radio_rx=%"PRIu32" rejected=%"PRIu32" overrun=%"PRIu32
        " rx_error=%"PRIu32" timeout=%"PRIu32" transport_error=%"PRIu32
        " rearm_error=%"PRIu32" budget_exhausted=%"PRIu32,
        radio.counters.received,radio.counters.rejected,radio.counters.overruns,
        radio.counters.rx_errors,radio.counters.rx_timeouts,radio.counters.transport_errors,
        radio.counters.rearm_errors,radio.counters.irq_budget_exhausted);
}
static void radio_task(void *arg) {
    (void)arg;
#if defined(CONFIG_R3_SPI_VALIDATED)
    esp_err_t opened=r3_esp_radio_open(CONFIG_R3_FAST_MHZ*1000000u,true);
#else
    esp_err_t opened=r3_esp_radio_open(1000000,false);
#endif
    if(opened!=ESP_OK) ESP_LOGE(TAG,"Radio open failed with %s",esp_err_to_name(opened));
    else {
        r3_qm_options_t options=r3_qm_bench_options();
        options.rx_antenna_delay=CONFIG_R3_RX_ANTENNA_DELAY;
#ifdef CONFIG_R3_ACCEPT_U3
        options.enable_u3=true;
#endif
#ifdef CONFIG_R3_CHANNEL_9
        options.phy.chan=9;
#endif
#ifdef CONFIG_R3_DIRECTIONAL
        options.phy.sfdType=DWT_SFD_IEEE_4Z;
        options.phy.stsMode=DWT_STS_MODE_1;
        options.phy.stsLength=DWT_STS_LEN_128;
        options.phy.pdoaMode=DWT_PDOA_M3;
        options.minimum_sts_quality=CONFIG_R3_STS_QUALITY;
        options.prepare_session=r3_session_prepare;
#endif
        if(!r3_esp_radio_start(&radio,&receiver,&options))
            ESP_LOGE(TAG,"Radio start failed");
        else {
            int64_t next_report=esp_timer_get_time()+5000000;
            while(radio.running) {
                r3_esp_radio_wait(pdMS_TO_TICKS(10)+1);
                if(!r3_qm_service(&radio,32)) {
                    ESP_LOGE(TAG,"Radio service stopped after a transport, rearm or IRQ budget failure");
                    break;
                }
                int64_t now=esp_timer_get_time();
                if(now>=next_report) { diagnostics(false); next_report=now+5000000; }
            }
        }
        r3_esp_radio_close(&radio);
    }
    /* Keep status visible while Ethernet drains existing records. No retry loop. */
    for(;;) { diagnostics(true); vTaskDelay(pdMS_TO_TICKS(5000)); }
}
void app_main(void) {
    struct in_addr address;
    int parsed=inet_pton(AF_INET,CONFIG_R3_DESTINATION_IPV4,&address);
    ESP_ERROR_CHECK(parsed==1 ? ESP_OK : ESP_ERR_INVALID_ARG);
    uint32_t ip=ntohl(address.s_addr);
    ESP_ERROR_CHECK(ip && ip!=UINT32_MAX && (ip>>24)<224 && (ip>>24)!=127
                    ? ESP_OK : ESP_ERR_INVALID_ARG);
    uint32_t session=esp_random();
    if(!session) session=1;
    r3_init(&receiver,CONFIG_R3_ANCHOR_ID,session);
    ESP_LOGI(TAG,"Anchor %u session %"PRIu32" receiver %s port %u",
        (unsigned)CONFIG_R3_ANCHOR_ID,session,CONFIG_R3_DESTINATION_IPV4,
        (unsigned)CONFIG_R3_DESTINATION_PORT);
    if(CONFIG_R3_RX_ANTENNA_DELAY==0) ESP_LOGW(TAG,"RX antenna delay is uncalibrated");
    r3_ethernet_start(&receiver,CONFIG_R3_DESTINATION_IPV4,CONFIG_R3_DESTINATION_PORT);
    BaseType_t created=xTaskCreate(radio_task,"r3_radio",6144,NULL,12,NULL);
    ESP_ERROR_CHECK(created==pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}
