#include "app.h"
#include "ble.h"
#include "nrf_sdm.h"
#include "nrf_soc.h"

static uint16_t conn=BLE_CONN_HANDLE_INVALID;
static uint8_t adv=BLE_GAP_ADV_SET_HANDLE_NOT_SET;
static ble_gatts_char_handles_t handles;
static bool subscribed;
// The default SoftDevice notification queue may only hold one record.
// Keep two complete one-second batches until TX_COMPLETE makes room.
#define QUEUE_CAPACITY (2u*(2u*BURST_CAPACITY+1u))
static uint8_t pending[QUEUE_CAPACITY][20];
static unsigned head,waiting;
static uint32_t notify(const void *data){
    uint16_t size=20;
    ble_gatts_hvx_params_t hvx={.handle=handles.value_handle,.type=BLE_GATT_HVX_NOTIFICATION,
        .p_len=&size,.p_data=(uint8_t*)data};
    return sd_ble_gatts_hvx(conn,&hvx);
}
static void flush_reports(void){
    while(waiting && subscribed){
        diag[13]=notify(pending[head]);
        if(diag[13]==NRF_ERROR_RESOURCES)return;
        head=(head+1)%QUEUE_CAPACITY;
        waiting--;
    }
}
static void enqueue(const void *record){
    if(!subscribed)return;
    if(waiting==QUEUE_CAPACITY){diag[13]=NRF_ERROR_RESOURCES;return;}
    memcpy(pending[(head+waiting)%QUEUE_CAPACITY],record,20);
    waiting++;
    flush_reports();
}
void publish_blink(const blink_t *blink){
    if(!subscribed)return;
    if(waiting+2>QUEUE_CAPACITY){diag[13]=NRF_ERROR_RESOURCES;diag[7]++;return;}
    enqueue(&blink->time);
    enqueue(&blink->motion);
}
static uint8_t name[]="UWB-A0";
static uint8_t packet[]={2,1,6, 7,9,'U','W','B','-','A','0',
  17,7,0x01,0x94,0xbb,0x15,0xa5,0x52,0x8e,0x9b,0x11,0x4a,0x1c,0x73,0x01,0x00,0xb1,0x9b};
static void failure(uint32_t id,uint32_t pc,uint32_t extra){
    diag[0]=id;diag[1]=pc;diag[2]=extra;
    led(14,true);for(;;){}
}
#define CHECK(call) do{uint32_t e=(call);if(e)failure(e,__LINE__,0);}while(0)
static void advertise(void){
    waiting=0;
    subscribed=false;conn=BLE_CONN_HANDLE_INVALID;led(5,false);
    CHECK(sd_ble_gap_adv_start(adv,BLE_CONN_CFG_TAG_DEFAULT));
}
void ble_init(void){
    nrf_clock_lf_cfg_t clk={NRF_CLOCK_LF_SRC_RC,16,2,NRF_CLOCK_LF_ACCURACY_500_PPM};
    CHECK(sd_softdevice_enable(&clk,failure));
    uint32_t ram=0x20006000;
    ble_cfg_t cfg={0};
    cfg.common_cfg.vs_uuid_cfg.vs_uuid_count=1;
    CHECK(sd_ble_cfg_set(BLE_COMMON_CFG_VS_UUID,&cfg,ram));
    CHECK(sd_ble_enable(&ram));
    ble_gap_conn_sec_mode_t open;
    BLE_GAP_CONN_SEC_MODE_SET_OPEN(&open);
    name[5]=packet[10]='0'+ROLE;
    CHECK(sd_ble_gap_device_name_set(&open,name,sizeof(name)-1));
    ble_uuid128_t base;
    memcpy(base.uuid128,packet+13,16);
    base.uuid128[12]=0;
    ble_uuid_t uuid={.uuid=1};
    // base bytes 12..13 hold the 16-bit service/characteristic UUID
    CHECK(sd_ble_uuid_vs_add(&base,&uuid.type));
    uint16_t service;
    CHECK(sd_ble_gatts_service_add(BLE_GATTS_SRVC_TYPE_PRIMARY,&uuid,&service));
    uuid.uuid=2;
    ble_gatts_attr_md_t cccd={.read_perm=open,.write_perm=open,.vloc=BLE_GATTS_VLOC_STACK};
    ble_gatts_char_md_t cm={.p_cccd_md=&cccd};
    cm.char_props.notify=1;
    ble_gatts_attr_md_t am={.vloc=BLE_GATTS_VLOC_STACK};
    ble_gatts_attr_t attr={.p_uuid=&uuid,.p_attr_md=&am,.init_len=20,.max_len=20};
    CHECK(sd_ble_gatts_characteristic_add(service,&cm,&attr,&handles));
    ble_gap_adv_params_t params={0};
    params.properties.type=BLE_GAP_ADV_TYPE_CONNECTABLE_SCANNABLE_UNDIRECTED;
    params.interval=160;params.primary_phy=BLE_GAP_PHY_1MBPS;
    ble_gap_adv_data_t data={.adv_data={.p_data=packet,.len=sizeof(packet)}};
    CHECK(sd_ble_gap_adv_set_configure(&adv,&data,&params));
    advertise();
}
void ble_poll(void){
    static uint32_t buf[128];
    ble_evt_t *evt=(void*)buf;
    uint16_t len=sizeof(buf);
    while(sd_ble_evt_get((uint8_t*)buf,&len)==NRF_SUCCESS){
        diag[8]=evt->header.evt_id;
        switch(evt->header.evt_id){
        case BLE_GAP_EVT_CONNECTED:
            conn=evt->evt.gap_evt.conn_handle;led(5,true);break;
        case BLE_GAP_EVT_DISCONNECTED: advertise();break;
        case BLE_GATTS_EVT_HVN_TX_COMPLETE: flush_reports();break;
        case BLE_GATTS_EVT_SYS_ATTR_MISSING:
            sd_ble_gatts_sys_attr_set(conn,NULL,0,0);break;
        case BLE_GAP_EVT_SEC_PARAMS_REQUEST:
            sd_ble_gap_sec_params_reply(conn,BLE_GAP_SEC_STATUS_PAIRING_NOT_SUPP,NULL,NULL);break;
        case BLE_GATTS_EVT_EXCHANGE_MTU_REQUEST:
            sd_ble_gatts_exchange_mtu_reply(conn,BLE_GATT_ATT_MTU_DEFAULT);break;
        case BLE_GAP_EVT_PHY_UPDATE_REQUEST:{
            ble_gap_phys_t phy={BLE_GAP_PHY_AUTO,BLE_GAP_PHY_AUTO};
            sd_ble_gap_phy_update(conn,&phy);break;}
        case BLE_GAP_EVT_DATA_LENGTH_UPDATE_REQUEST:
            sd_ble_gap_data_length_update(conn,NULL,NULL);break;
        case BLE_GATTS_EVT_WRITE:{
            ble_gatts_evt_write_t *w=&evt->evt.gatts_evt.params.write;
            if(w->handle==handles.cccd_handle && w->len==2) subscribed=w->data[0]&1;
            if(!subscribed)waiting=0;
            break;}
        default:break;
        }
        len=sizeof(buf);
    }
    uint32_t event;
    while(sd_evt_get(&event)==NRF_SUCCESS){}
}
void publish(report_t *r){
    diag[9]++;diag[10]=r->flags;diag[11]=r->beacon;diag[12]=r->span;
    led(22,r->flags&1);
    enqueue(r);
}
