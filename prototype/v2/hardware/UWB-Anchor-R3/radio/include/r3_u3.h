#ifndef R3_U3_H
#define R3_U3_H
#include "r3_rx.h"
#define R3_U3_APPLICATION_BYTES 30u
#define R3_U3_MOTION_PRESENT 1u
/* Prospective, explicitly opt-in wire format. No current tag emits this format. */
bool r3_ingest_u3(r3_context_t *output, const uint8_t *psdu, size_t length,
                  const r3_record_t *hardware_metadata);
#endif
