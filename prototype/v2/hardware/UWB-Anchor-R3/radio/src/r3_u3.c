#include "r3_u3.h"
#include <string.h>

static uint32_t little32(const uint8_t *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 |
           (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static bool invalid(r3_context_t *output)
{
    if (output) atomic_fetch_add_explicit(&output->invalid, 1u, memory_order_relaxed);
    return false;
}
bool r3_ingest_u3(r3_context_t *output, const uint8_t *p, size_t length,
                  const r3_record_t *metadata)
{
    if (!output || !p || !metadata || length != R3_U3_APPLICATION_BYTES)
        return invalid(output);
    uint32_t sequence = little32(p+4), source = little32(p+10);
    if (p[0] != 0xc5 || p[1] != (uint8_t)sequence || p[2] != 0xb7 ||
        p[3] > 1 || p[8] != 'U' || p[9] != '3' || !source ||
        (p[14] & ~R3_U3_MOTION_PRESENT) || p[15] != 0 ||
        (p[3] == 0 && p[14] != 0) ||
        (metadata->flags & ~(R3_RX_VALID|R3_STS_VALID|R3_PHASE_VALID)))
        return invalid(output);
    for (unsigned i=22; i<30; ++i) if (p[i]) return invalid(output);
    if (!(p[14] & R3_U3_MOTION_PRESENT))
        for (unsigned i=16; i<22; ++i) if (p[i]) return invalid(output);
    r3_record_t record = *metadata;
    record.tag_id = source;
    record.sequence = sequence;
    record.reference_sequence = 0;
    memset(record.motion, 0, sizeof record.motion);
    if (p[3] == 0) {
        record.flags |= R3_REFERENCE;
        record.reference_sequence = sequence;
    } else if (p[14] & R3_U3_MOTION_PRESENT) {
        record.flags |= R3_MOTION_VALID;
        memcpy(record.motion, p+16, sizeof record.motion);
    }
    return r3_submit(output, &record);
}
