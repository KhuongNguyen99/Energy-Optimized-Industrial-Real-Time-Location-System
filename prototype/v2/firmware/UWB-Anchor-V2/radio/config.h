#pragma once

/* Build-time deployment settings. These never alter the existing tag image. */
#ifndef AV2_REFERENCE
#define AV2_REFERENCE 0
#endif
#ifndef AV2_DOMAIN
#define AV2_DOMAIN 0xb7
#endif
#ifndef AV2_RX_ANT_DELAY
#define AV2_RX_ANT_DELAY 16385
#endif
#ifndef AV2_TX_ANT_DELAY
#define AV2_TX_ANT_DELAY 16385
#endif
#if AV2_REFERENCE != 0 && AV2_REFERENCE != 1
#error AV2_REFERENCE must be 0 or 1
#endif
#if AV2_DOMAIN < 0 || AV2_DOMAIN > 255
#error AV2_DOMAIN must be a byte
#endif
#if AV2_RX_ANT_DELAY < 0 || AV2_RX_ANT_DELAY > 65535 || AV2_TX_ANT_DELAY < 0 || AV2_TX_ANT_DELAY > 65535
#error Antenna delays must be unsigned 16-bit values
#endif
#define AV2_CHANNEL 5
#define AV2_QUEUE_RECORDS 256u
#define AV2_QUEUE_RESERVED 8u
#define AV2_DMA_BATCH 16u
#define AV2_RECORD_BYTES 32u

