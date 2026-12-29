#ifndef AV2_WIRE_H
#define AV2_WIRE_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

/* Fixed record, little endian. CRC-16/CCITT-FALSE over bytes 0..29.
 * Serial numbers include unqueued records. No compiler packing assumptions. */
enum { AV2_SIZE = 32, AV2_U2 = 1, AV2_U3 = 2, AV2_REF_RX = 3,
       AV2_REF_TX = 4, AV2_HEALTH = 5 };

static inline uint16_t av2_crc(const uint8_t *p, unsigned len) {
    uint16_t v = 0xffffu;
    while (len--) {
        v ^= (uint16_t)(*p++ << 8);
        for (int b=0; b<8; ++b)
            v = (uint16_t)((v << 1) ^ ((v & 0x8000u) ? 0x1021u : 0u));
    }
    return v;
}
static inline void av2_wire_put32(uint8_t *p, uint32_t x) {
    for (int i=0; i<4; ++i) p[i]=(uint8_t)(x >> (8*i));
}
static inline uint32_t av2_wire_get32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static inline void av2_encode(uint8_t *rec, uint8_t kind, uint8_t channel,
                              uint32_t serial, uint32_t source, uint32_t seq,
                              uint64_t stamp, const uint8_t *motion, uint16_t drops, uint8_t domain) {
    rec[0]='A'; rec[1]='2'; rec[2]=kind; rec[3]=channel;
    av2_wire_put32(rec+4,serial);
    av2_wire_put32(rec+8,source);
    av2_wire_put32(rec+12,seq);
    av2_wire_put32(rec+16,(uint32_t)stamp);
    rec[20]=(uint8_t)(stamp >> 32);
    if (motion) memcpy(rec+21,motion,6);
    else memset(rec+21,0,6);
    rec[27]=(uint8_t)drops; rec[28]=(uint8_t)(drops>>8); rec[29]=domain;
    uint16_t crc=av2_crc(rec,30);
    rec[30]=(uint8_t)crc; rec[31]=(uint8_t)(crc>>8);
}
static inline bool av2_valid(const uint8_t *rec) {
    if (rec[0]!='A' || rec[1]!='2' || (rec[3]!=5 && rec[3]!=9) ||
        av2_crc(rec,30) != (rec[30] | rec[31]<<8)) return false;
    const uint32_t id=av2_wire_get32(rec+8);
    switch (rec[2]) {
    case AV2_U2: return id>=1 && id<=2;
    case AV2_U3: return id>=1 && id<=5000;
    case AV2_REF_RX: case AV2_REF_TX: return id==0;
    case AV2_HEALTH: return id==0 && !av2_wire_get32(rec+16) && !rec[20];
    default: return false;
    }
}
#endif
