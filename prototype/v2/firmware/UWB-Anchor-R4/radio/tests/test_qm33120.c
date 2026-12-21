#include "r3_qm33120.h"
#include "r3_u3.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static dwt_cb_t good, timeout_cb, error_cb;
static dwt_cb_data_t event;
static uint8_t payload[125], stamp[5], tdoa[6];
static unsigned pending, event_type, reads, rearms;
static bool healthy=true, fail_read, stuck, fail_rearm;
static int sts_return, sts_status_return[2];
static uint16_t sts_status[2];
static int16_t sts_quality=100, phase=-120;
static uint32_t chip=(uint32_t)DWT_QM33120_PDOA_DEV_ID;
static int configure_result;
static bool session_ok;
static bool prepare(uint8_t channel,bool first) { (void)first; assert(channel==5 || channel==9); return session_ok; }
static r3_context_t output;
static r3_qm_t radio;

uint32_t dwt_readdevid(void) { return chip; }
int dwt_configure(dwt_config_t *config) { (void)config; return configure_result; }
void dwt_forcetrxoff(void) {}
void dwt_setinterrupt(uint32_t low,uint32_t high,dwt_INT_options_e option)
{ (void)low; (void)high; (void)option; }
void dwt_setrxantennadelay(uint16_t n) { (void)n; }
void dwt_setdblrxbuffmode(dwt_dbl_buff_state_e state,dwt_dbl_buff_mode_e mode)
{ assert(state==DBL_BUF_STATE_DIS && mode==DBL_BUF_MODE_MAN); }
void dwt_configureframefilter(uint16_t a,uint16_t b) { assert(a==0 && b==0); }
void dwt_setrxtimeout(uint32_t n) { assert(n==0); }
void dwt_setpreambledetecttimeout(uint16_t n) { assert(n==0); }
void dwt_writesysstatuslo(uint32_t n) { (void)n; }
void dwt_setcallbacks(dwt_cb_t tx,dwt_cb_t rx,dwt_cb_t to,dwt_cb_t err,
                      dwt_cb_t spi,dwt_cb_t ready,dwt_cb_t dual)
{ (void)tx; (void)spi; (void)ready; (void)dual; good=rx; timeout_cb=to; error_cb=err; }
int dwt_rxenable(int mode) { assert(mode==DWT_START_RX_IMMEDIATE); ++rearms; return fail_rearm?-1:0; }
uint8_t dwt_checkirq(void) { return (pending || stuck) ? 1 : 0; }
void dwt_isr(void)
{
    if (pending) {
        --pending;
        if (event_type==0) good(&event);
        else if (event_type==1) timeout_cb(&event);
        else error_cb(&event);
    }
}
void dwt_readrxtimestamp_ipatov(uint8_t *p) { memcpy(p,stamp,5); }
void dwt_readrxtimestamp_sts(uint8_t *p) { memcpy(p,stamp,5); }
void dwt_readtdoa(uint8_t *p) { memcpy(p,tdoa,6); }
int16_t dwt_readpdoa(void) { return phase; }
int dwt_readstsquality(int16_t *n) { *n=sts_quality; return sts_return; }
int dwt_readstsstatus(uint16_t *n,int index) { *n=sts_status[index]; return sts_status_return[index]; }
void dwt_readrxdata(uint8_t *p,uint16_t n,uint16_t offset)
{ assert(offset==0 && n<=125); memcpy(p,payload,n); ++reads; if(fail_read)healthy=false; }
static bool transport(void) { return healthy; }

static void number(uint8_t *bytes,uint64_t n,unsigned count)
{ for(unsigned i=0;i<count;++i)bytes[i]=(uint8_t)(n>>(i*8)); }
static void frame(uint8_t kind,uint32_t sequence,uint64_t timestamp)
{
    memset(payload,0,sizeof payload);
    payload[0]=0xc5; payload[1]=(uint8_t)sequence; payload[2]=0xb7;
    payload[3]=kind; number(payload+4,sequence,4); payload[8]='U'; payload[9]='2';
    number(stamp,timestamp,5);
    event=(dwt_cb_data_t){.status=DWT_INT_RXFCG_BIT_MASK,
        .rx_flags=DWT_CB_DATA_RX_FLAG_CIA,.datalength=kind==0?12:18};
    pending=1; event_type=0;
}
static r3_record_t newest(void)
{ uint32_t h=atomic_load(&output.head); assert(h); return output.records[(h-1)%R3_QUEUE_CAPACITY]; }
static void start(r3_qm_options_t options)
{
    healthy=true; fail_read=false; fail_rearm=false; stuck=false; pending=0;
    options.transport_ok=transport;
    r3_init(&output,1,123);
    assert(r3_qm_start(&radio,&output,&options));
}

int main(void)
{
    r3_qm_options_t options=r3_qm_bench_options();
    assert(options.phy.stsMode==DWT_STS_MODE_OFF && options.phy.pdoaMode==DWT_PDOA_M0);
    chip=0; assert(!r3_qm_start(&radio,&output,&options)); chip=(uint32_t)DWT_QM33120_PDOA_DEV_ID;
    configure_result=-1; assert(!r3_qm_start(&radio,&output,&options)); configure_result=0;
    options.phy.pdoaMode=DWT_PDOA_M3;
    assert(!r3_qm_start(&radio,&output,&options)); options=r3_qm_bench_options();
    start(options);
    assert(!r3_qm_start(&radio,&output,&options));
    frame(2,UINT32_MAX,R3_TIMESTAMP_MASK); assert(r3_qm_service(&radio,4));
    r3_record_t record=newest();
    assert(record.rx_timestamp==R3_TIMESTAMP_MASK && record.sequence==UINT32_MAX && record.tag_id==1);
    assert(!(record.flags&(R3_PHASE_VALID|R3_STS_VALID|R3_REFERENCE_VALID)));
    frame(3,0,0); assert(r3_qm_service(&radio,4)); record=newest();
    assert(record.rx_timestamp==0 && record.sequence==0 && record.tag_id==2);
    frame(0,123,UINT64_C(0x8123456789)); assert(r3_qm_service(&radio,4)); record=newest();
    assert((record.flags&R3_REFERENCE) && record.reference_sequence==123);
    unsigned before=reads;
    frame(2,4,5); event.datalength=65535; assert(r3_qm_service(&radio,4));
    frame(2,4,5); event.datalength=1; assert(r3_qm_service(&radio,4));
    assert(reads==before && radio.counters.bad_length==2);
    frame(2,4,5); event.rx_flags=0; assert(r3_qm_service(&radio,4));
    assert(radio.counters.bad_status==1);
    frame(2,4,5); payload[8]='X'; assert(r3_qm_service(&radio,4));
    assert(radio.counters.rejected==1);
    frame(2,4,5); event_type=1; assert(r3_qm_service(&radio,4));
    frame(2,4,5); event_type=2; event.status=DWT_INT_RXOVRR_BIT_MASK;
    assert(r3_qm_service(&radio,4));
    assert(radio.counters.rx_timeouts==1 && radio.counters.overruns==1);
    for(unsigned i=0;i<R3_QUEUE_CAPACITY+8;++i) {
        frame(2,i,i); assert(r3_qm_service(&radio,4));
    }
    assert(atomic_load(&output.queue_drops)>0);
    frame(2,6,7); fail_read=true;
    before=atomic_load(&output.accepted); assert(!r3_qm_service(&radio,4));
    assert(!radio.running && atomic_load(&output.accepted)==before);
    start(options); stuck=true; assert(!r3_qm_service(&radio,4));
    assert(radio.counters.irq_budget_exhausted==1 && !radio.running);
    start(options); frame(2,4,5); fail_rearm=true;
    assert(!r3_qm_service(&radio,4) && radio.counters.rearm_errors==1);

    options.phy.stsMode=DWT_STS_MODE_1; options.phy.stsLength=DWT_STS_LEN_128;
    options.phy.pdoaMode=DWT_PDOA_M3;
    assert(!r3_qm_start(&radio,&output,&options)); options.prepare_session=prepare;
    assert(!r3_qm_start(&radio,&output,&options)); session_ok=true;
    options.phy.chan=9; options.phy.sfdType=DWT_SFD_IEEE_4Z;
    options.minimum_sts_quality=90;
    start(options);
    frame(2,9,UINT64_C(0xf123456789)); number(tdoa,(UINT64_C(1)<<41)-100,6);
    assert(r3_qm_service(&radio,4)); record=newest();
    assert((record.flags&(R3_STS_VALID|R3_PHASE_VALID))==(R3_STS_VALID|R3_PHASE_VALID));
    assert(record.pdoa_q11==phase && record.sts_quality==100 && record.rx_timestamp==UINT64_C(0xf123456789));
    frame(2,10,11); number(tdoa,101,6); assert(r3_qm_service(&radio,4));
    assert(!(newest().flags&R3_PHASE_VALID) && radio.counters.phase_rejected==1);
    frame(2,10,11); number(tdoa,(UINT64_C(1)<<41)-101,6); assert(r3_qm_service(&radio,4));
    assert(!(newest().flags&R3_PHASE_VALID) && radio.counters.phase_rejected==2);
    frame(2,10,11); number(tdoa,0,6); sts_status[1]=1; assert(r3_qm_service(&radio,4));
    assert(!(newest().flags&R3_PHASE_VALID)); sts_status[1]=0;
    before=atomic_load(&output.accepted);
    frame(2,10,11); sts_return=-1; assert(r3_qm_service(&radio,4)); sts_return=0;
    frame(2,10,11); sts_quality=89; assert(r3_qm_service(&radio,4)); sts_quality=100;
    frame(2,10,11); sts_status_return[0]=-1; assert(r3_qm_service(&radio,4));
    assert(atomic_load(&output.accepted)==before && radio.counters.bad_sts==3);
    session_ok=false; frame(2,11,12); assert(!r3_qm_service(&radio,4) && !radio.running);
    r3_qm_stop(&radio);
    options=r3_qm_bench_options();
    start(options);
    frame(1,UINT32_MAX,R3_TIMESTAMP_MASK);
    payload[9]='3'; number(payload+10,UINT32_MAX,4);
    event.datalength=32;
    assert(r3_qm_service(&radio,4) && radio.counters.rejected==1);
    r3_qm_stop(&radio);
    options.enable_u3=true;
    start(options);
    frame(1,UINT32_MAX,R3_TIMESTAMP_MASK);
    payload[9]='3'; number(payload+10,UINT32_MAX,4); payload[14]=R3_U3_MOTION_PRESENT;
    for(unsigned i=16;i<22;++i)payload[i]=(uint8_t)(i+70);
    event.datalength=32;
    assert(r3_qm_service(&radio,4)); record=newest();
    assert(record.tag_id==UINT32_MAX && record.sequence==UINT32_MAX &&
           record.rx_timestamp==R3_TIMESTAMP_MASK && (record.flags&R3_MOTION_VALID) &&
           !(record.flags&(R3_REFERENCE|R3_BENCH|R3_REFERENCE_VALID)) &&
           memcmp(record.motion,payload+16,6)==0);
    r3_record_t metadata={.flags=R3_RX_VALID,.channel=5,.rx_timestamp=0};
    before=atomic_load(&output.accepted);
    assert(!r3_ingest_u3(&output,payload,29,&metadata));
    assert(!r3_ingest_u3(&output,payload,31,&metadata));
    payload[14]=2; assert(!r3_ingest_u3(&output,payload,30,&metadata));
    payload[14]=0; assert(!r3_ingest_u3(&output,payload,30,&metadata));
    memset(payload+16,0,6);
    for(unsigned i=22;i<30;++i) {
        payload[i]=1; assert(!r3_ingest_u3(&output,payload,30,&metadata)); payload[i]=0;
    }
    payload[15]=1; assert(!r3_ingest_u3(&output,payload,30,&metadata)); payload[15]=0;
    payload[3]=2; assert(!r3_ingest_u3(&output,payload,30,&metadata)); payload[3]=0;
    payload[14]=1; assert(!r3_ingest_u3(&output,payload,30,&metadata)); payload[14]=0;
    number(payload+10,0,4); assert(!r3_ingest_u3(&output,payload,30,&metadata));
    number(payload+10,5000,4);
    payload[1]=0; assert(!r3_ingest_u3(&output,payload,30,&metadata)); payload[1]=255;
    metadata.flags=R3_RX_VALID|R3_PHASE_VALID;
    assert(!r3_ingest_u3(&output,payload,30,&metadata)); metadata.flags=R3_RX_VALID;
    assert(atomic_load(&output.accepted)==before);
    assert(r3_ingest_u3(&output,payload,30,&metadata)); record=newest();
    assert(record.tag_id==5000 && record.sequence==UINT32_MAX &&
           record.reference_sequence==UINT32_MAX && (record.flags&R3_REFERENCE));
    assert(!(record.flags&(R3_BENCH|R3_REFERENCE_VALID|R3_MOTION_VALID)));
    r3_qm_stop(&radio);
    puts("QM33120 adapter mock tests passed");
    return 0;
}
