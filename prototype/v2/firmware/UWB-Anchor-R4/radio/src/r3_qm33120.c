#include "r3_qm33120.h"
#include "r3_u3.h"
#include <string.h>

/* Qorvo's callback registration and device selection are process global. */
static r3_qm_t *active;
#define RX_MASK ((uint32_t)(DWT_INT_RXFCG_BIT_MASK | SYS_STATUS_ALL_RX_ERR | \
    SYS_STATUS_ALL_RX_TO | DWT_INT_RXOVRR_BIT_MASK))

static uint64_t little(const uint8_t *p, unsigned n)
{
    uint64_t value = 0;
    for (unsigned i = 0; i < n; ++i) value |= (uint64_t)p[i] << (i * 8u);
    return value;
}

static bool transport_good(r3_qm_t *r)
{
    if (!r->options.transport_ok || r->options.transport_ok()) return true;
    ++r->counters.transport_errors;
    r->running = false;
    return false;
}

static bool arm_rx(r3_qm_t *r, bool first)
{
    if (r->options.phy.stsMode != DWT_STS_MODE_OFF &&
        !r->options.prepare_session(r->options.phy.chan,first)) return false;
    return transport_good(r) && dwt_rxenable(DWT_START_RX_IMMEDIATE)==DWT_SUCCESS && transport_good(r);
}

static void rx_ok(const dwt_cb_data_t *event)
{
    r3_qm_t *r = active;
    if (!r || !r->running) return;
    r->rearm = true;
    if (event && (event->status & DWT_INT_RXOVRR_BIT_MASK)) ++r->counters.overruns;
    if (!event || !(event->status & DWT_INT_RXFCG_BIT_MASK) ||
        (event->status & (SYS_STATUS_ALL_RX_ERR | DWT_INT_RXOVRR_BIT_MASK)) ||
        (event->rx_flags & (DWT_CB_DATA_RX_FLAG_ND | DWT_CB_DATA_RX_FLAG_CER |
                            DWT_CB_DATA_RX_FLAG_CPER)) ||
        !(event->rx_flags & DWT_CB_DATA_RX_FLAG_CIA)) {
        ++r->counters.bad_status;
        return;
    }
    /* Standard PHY, reported length includes FCS. Never copy unchecked length. */
    if (event->datalength < 2 || event->datalength > 127) {
        ++r->counters.bad_length;
        return;
    }
    uint8_t psdu[125], timestamp[5];
    size_t length = event->datalength - 2u;
    r3_record_t record = {.status = event->status, .flags = R3_RX_VALID,
                          .channel = r->options.phy.chan};
    const bool sts = r->options.phy.stsMode != DWT_STS_MODE_OFF;
    if (sts) {
        uint16_t status = 0;
        int quality = dwt_readstsquality(&record.sts_quality);
        int first = dwt_readstsstatus(&status, 0);
        if (quality < 0 || first != 0 || status != 0 ||
            record.sts_quality < r->options.minimum_sts_quality) {
            ++r->counters.bad_sts;
            return;
        }
        record.flags |= R3_STS_VALID;
        dwt_readrxtimestamp_sts(timestamp);
    } else {
        dwt_readrxtimestamp_ipatov(timestamp);
    }
    record.rx_timestamp = little(timestamp, sizeof timestamp);
    if (r->options.phy.pdoaMode != DWT_PDOA_M0) {
        bool valid = true;
        if (r->options.phy.pdoaMode == DWT_PDOA_M3) {
            uint16_t status = 0;
            int result = dwt_readstsstatus(&status, 1);
            valid = result == 0 && status == 0;
        }
        uint8_t bytes[6];
        dwt_readtdoa(bytes);
        uint64_t raw = little(bytes, sizeof bytes) & ((UINT64_C(1) << 41) - 1);
        /* Explicit sign extension avoids implementation-defined unsigned casts. */
        int64_t delta = (raw & (UINT64_C(1) << 40)) ?
            -(int64_t)((UINT64_C(1) << 41) - raw) : (int64_t)raw;
        valid = valid && delta >= -DWT_VALID_TDOA_LIMIT && delta <= DWT_VALID_TDOA_LIMIT;
        if (valid) {
            record.pdoa_q11 = dwt_readpdoa();
            record.flags |= R3_PHASE_VALID;
        } else {
            ++r->counters.phase_rejected;
        }
    }
    dwt_readrxdata(psdu, (uint16_t)length, 0);
    if (!transport_good(r)) return;
    /* The parser supplies source ID and sequence. Reference observations are
     * separate records. Host clock fitting owns any reference validity claim. */
    bool accepted;
    if (r->options.enable_u3 && length >= 10 && psdu[8] == 'U' && psdu[9] == '3')
        accepted = r3_ingest_u3(r->output, psdu, length, &record);
    else accepted = r3_ingest_bench(r->output, psdu, length, &record);
    if (accepted) ++r->counters.received;
    else ++r->counters.rejected;
}

static void rx_timeout(const dwt_cb_data_t *event)
{
    (void)event;
    if (active) { ++active->counters.rx_timeouts; active->rearm = true; }
}

static void rx_error(const dwt_cb_data_t *event)
{
    if (!active) return;
    ++active->counters.rx_errors;
    if (event && (event->status & DWT_INT_RXOVRR_BIT_MASK)) ++active->counters.overruns;
    active->rearm = true;
}

r3_qm_options_t r3_qm_bench_options(void)
{
    /* Matches current tdoa/radio.c. No antenna delay is invented. Calibrate it. */
    r3_qm_options_t o = {0};
    o.phy = (dwt_config_t){5, DWT_PLEN_128, DWT_PAC8, 9, 9, 1,
        DWT_BR_6M8, DWT_PHRMODE_STD, DWT_PHRRATE_STD, 129,
        DWT_STS_MODE_OFF, DWT_STS_LEN_64, DWT_PDOA_M0};
    return o;
}

bool r3_qm_start(r3_qm_t *r, r3_context_t *out, const r3_qm_options_t *o)
{
    if (!r || !out || !o || active ||
        (o->phy.chan != 5 && o->phy.chan != 9) ||
        o->phy.phrMode != DWT_PHRMODE_STD || o->minimum_sts_quality < 0 ||
        o->phy.stsLength < DWT_STS_LEN_32 || o->phy.stsLength > DWT_STS_LEN_2048 ||
        (o->phy.stsMode != DWT_STS_MODE_OFF && o->phy.stsMode != DWT_STS_MODE_1 &&
         o->phy.stsMode != DWT_STS_MODE_2) ||
        (o->phy.stsMode != DWT_STS_MODE_OFF && !o->prepare_session) ||
        (o->phy.pdoaMode != DWT_PDOA_M0 && o->phy.pdoaMode != DWT_PDOA_M1 &&
         o->phy.pdoaMode != DWT_PDOA_M3) ||
        (o->phy.pdoaMode != DWT_PDOA_M0 && o->phy.stsMode == DWT_STS_MODE_OFF) ||
        (o->phy.pdoaMode == DWT_PDOA_M3 && o->phy.stsLength < DWT_STS_LEN_128)) return false;
    memset(r, 0, sizeof *r);
    r->output = out;
    r->options = *o;
    if (!transport_good(r) || dwt_readdevid() != (uint32_t)DWT_QM33120_PDOA_DEV_ID ||
        !transport_good(r)) return false;
    dwt_forcetrxoff();
    dwt_setinterrupt(UINT32_MAX, UINT32_MAX, DWT_DISABLE_INT);
    if (dwt_configure(&r->options.phy) != DWT_SUCCESS) return false;
    dwt_setrxantennadelay(o->rx_antenna_delay);
    dwt_setdblrxbuffmode(DBL_BUF_STATE_DIS, DBL_BUF_MODE_MAN);
    dwt_configureframefilter(DWT_FF_DISABLE, 0);
    dwt_setrxtimeout(0);
    dwt_setpreambledetecttimeout(0);
    dwt_writesysstatuslo(RX_MASK);
    active = r;
    dwt_setcallbacks(NULL, rx_ok, rx_timeout, rx_error, rx_error, NULL, NULL);
    dwt_setinterrupt(RX_MASK, 0, DWT_ENABLE_INT_ONLY);
    r->running = true;
    if (!arm_rx(r,true)) {
        ++r->counters.rearm_errors;
        r3_qm_stop(r);
        return false;
    }
    return true;
}

void r3_qm_stop(r3_qm_t *r)
{
    if (!r || active != r) return;
    r->running = false;
    dwt_setinterrupt(UINT32_MAX, UINT32_MAX, DWT_DISABLE_INT);
    dwt_forcetrxoff();
    dwt_setcallbacks(NULL, NULL, NULL, NULL, NULL, NULL, NULL);
    active = NULL;
}

bool r3_qm_service(r3_qm_t *r, unsigned budget)
{
    if (!r || active != r || !r->running || !budget) return false;
    for (unsigned i = 0; i < budget; ++i) {
        uint8_t pending = dwt_checkirq();
        if (!transport_good(r)) { r3_qm_stop(r); return false; }
        if (!pending) return true;
        r->rearm = false;
        dwt_isr(); /* Vendor ISR clears events and calls back in this task. */
        if (!transport_good(r) || !r->running) { r3_qm_stop(r); return false; }
        if (r->rearm) {
            dwt_forcetrxoff();
            dwt_writesysstatuslo(RX_MASK);
            if (!arm_rx(r,false)) {
                ++r->counters.rearm_errors;
                r3_qm_stop(r);
                return false;
            }
        }
    }
    uint8_t pending = dwt_checkirq();
    if (!transport_good(r)) { r3_qm_stop(r); return false; }
    if (!pending) return true;
    ++r->counters.irq_budget_exhausted;
    /* A stuck IRQ must not monopolize the CPU or spin forever. Fail closed. */
    r3_qm_stop(r);
    return false;
}
