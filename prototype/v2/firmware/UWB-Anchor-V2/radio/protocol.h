#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "../common/wire.h"

/* Mobile tags keep the facility byte as they cross clock domains. */
#define AV2_FACILITY 0xb7u

typedef struct {
    uint8_t kind;
    uint32_t source, sequence;
    uint8_t motion[6];
} av2_frame_t;

/* Byte-oriented parsing deliberately avoids packed structs/unaligned loads. */
bool av2_parse_frame(const uint8_t *bytes, size_t size, uint8_t domain, av2_frame_t *out);
void av2_make_beacon(uint8_t bytes[10], uint8_t domain, uint32_t sequence);

