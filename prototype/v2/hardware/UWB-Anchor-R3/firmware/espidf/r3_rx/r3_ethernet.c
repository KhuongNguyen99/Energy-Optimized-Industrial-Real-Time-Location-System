#include "r3_ethernet.h"
#include <assert.h>
#include <sys/time.h>
#include "driver/gpio.h"
#include "esp_eth.h"
#include "esp_eth_mac_esp.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lwip/inet.h"
#include "lwip/sockets.h"

static r3_context_t *receiver;
static struct sockaddr_in destination;
static atomic_bool ip_ready;

static void event(void *arg, esp_event_base_t base, int32_t id, void *data) {
    (void)arg; (void)data;
    if(base==IP_EVENT && id==IP_EVENT_ETH_GOT_IP) atomic_store(&ip_ready,true);
    if((base==ETH_EVENT && (id==ETHERNET_EVENT_DISCONNECTED || id==ETHERNET_EVENT_STOP)) ||
       (base==IP_EVENT && id==IP_EVENT_ETH_LOST_IP)) atomic_store(&ip_ready,false);
}
/* MAC low-level init has configured the RMII clock before this callback. */
static esp_err_t release_phy(esp_eth_handle_t handle) {
    (void)handle;
    vTaskDelay(pdMS_TO_TICKS(10)+1);
    esp_err_t result=gpio_set_level(GPIO_NUM_12,1);
    vTaskDelay(pdMS_TO_TICKS(10)+1);
    return result;
}
static void sender(void *arg) {
    (void)arg;
    uint8_t packet[R3_PACKET_BYTES];
    int fd=-1;
    for(;;) {
        if(!atomic_load(&ip_ready)) {
            if(fd>=0) { close(fd); fd=-1; }
            vTaskDelay(pdMS_TO_TICKS(10)+1); continue;
        }
        if(fd<0) {
            fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
            if(fd>=0) {
                struct timeval timeout={.tv_sec=0,.tv_usec=20000};
                if(setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&timeout,sizeof(timeout))!=0) {
                    close(fd); fd=-1;
                }
            }
        }
        /* Bound work per wake to preserve scheduler fairness during recovery. */
        for(unsigned batch=0;batch<8;batch++) {
            size_t bytes=r3_build_packet(receiver,packet,sizeof(packet));
            if(!bytes) break;
            int sent=fd<0 ? -1 : sendto(fd,packet,bytes,0,
                                     (struct sockaddr *)&destination,sizeof(destination));
            bool ok=sent==(int)bytes;
            r3_note_send(receiver,ok);
            if(!ok) {
                if(fd>=0) close(fd);
                fd=-1; break;
            }
        }
        vTaskDelay(pdMS_TO_TICKS(10)+1);
    }
}
void r3_ethernet_start(r3_context_t *ctx, const char *ipv4, uint16_t port) {
    assert(ctx && !receiver && ipv4 && port);
    destination.sin_family=AF_INET; destination.sin_port=htons(port);
    int parsed=inet_pton(AF_INET,ipv4,&destination.sin_addr);
    ESP_ERROR_CHECK(parsed==1 ? ESP_OK : ESP_ERR_INVALID_ARG);
    receiver=ctx; atomic_init(&ip_ready,false);
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(esp_event_handler_register(ETH_EVENT,ESP_EVENT_ANY_ID,event,NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT,IP_EVENT_ETH_GOT_IP,event,NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT,IP_EVENT_ETH_LOST_IP,event,NULL));
    /* WROOM PHY power enable. Keep low until the MAC supplies GPIO17 clock. */
    ESP_ERROR_CHECK(gpio_set_level(GPIO_NUM_12,0));
    ESP_ERROR_CHECK(gpio_set_direction(GPIO_NUM_12,GPIO_MODE_OUTPUT));
    eth_mac_config_t mac_config=ETH_MAC_DEFAULT_CONFIG();
    eth_esp32_emac_config_t emac_config=ETH_ESP32_EMAC_DEFAULT_CONFIG();
    emac_config.smi_gpio.mdc_num=23; emac_config.smi_gpio.mdio_num=18;
    emac_config.clock_config.rmii.clock_mode=EMAC_CLK_OUT;
    emac_config.clock_config.rmii.clock_gpio=EMAC_CLK_OUT_180_GPIO;
    eth_phy_config_t phy_config=ETH_PHY_DEFAULT_CONFIG();
    phy_config.phy_addr=0; phy_config.reset_gpio_num=-1;
    esp_eth_mac_t *mac=esp_eth_mac_new_esp32(&emac_config,&mac_config);
    esp_eth_phy_t *phy=esp_eth_phy_new_lan87xx(&phy_config);
    assert(mac && phy);
    esp_eth_config_t config=ETH_DEFAULT_CONFIG(mac,phy);
    config.on_lowlevel_init_done=release_phy;
    esp_eth_handle_t handle=NULL;
    ESP_ERROR_CHECK(esp_eth_driver_install(&config,&handle));
    esp_netif_config_t net_config=ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *netif=esp_netif_new(&net_config);
    assert(netif);
    esp_eth_netif_glue_handle_t glue=esp_eth_new_netif_glue(handle);
    assert(glue);
    ESP_ERROR_CHECK(esp_netif_attach(netif,glue));
    ESP_ERROR_CHECK(esp_eth_start(handle));
    BaseType_t created=xTaskCreate(sender,"r3_udp",4096,NULL,5,NULL);
    ESP_ERROR_CHECK(created==pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
}
