#ifndef R3_QM33120_H
#define R3_QM33120_H
#include "deca_device_api.h"
#include "r3_rx.h"

typedef struct {
    dwt_config_t phy;
    uint16_t rx_antenna_delay;
    int16_t minimum_sts_quality;
    /* Vendor session integration. Called after PHY setup and before every STS arm. */
    bool (*prepare_session)(uint8_t channel, bool first);
    bool enable_u3;
    /* Sticky transport health, checked after all reads and before publishing. */
    bool (*transport_ok)(void);
} r3_qm_options_t;

typedef struct {
    uint32_t received, rejected, bad_length, bad_status, bad_sts;
    uint32_t phase_rejected, rx_errors, rx_timeouts, overruns;
    uint32_t transport_errors, rearm_errors, irq_budget_exhausted;
} r3_qm_counters_t;

typedef struct {
    r3_context_t *output;
    r3_qm_options_t options;
    r3_qm_counters_t counters;
    bool running, rearm;
} r3_qm_t;

/* All functions and all Qorvo calls belong to one radio task. One device only. */
r3_qm_options_t r3_qm_bench_options(void);
/* Caller has probed and initialized the licensed QM33120W driver first. */
bool r3_qm_start(r3_qm_t *radio, r3_context_t *output,
                 const r3_qm_options_t *options);
void r3_qm_stop(r3_qm_t *radio);
/* Call on notification and periodically to recover missed IRQ edges.
 * Returns false on fatal transport/rearm failure or exhausted service budget. */
bool r3_qm_service(r3_qm_t *radio, unsigned interrupt_budget);
#endif
