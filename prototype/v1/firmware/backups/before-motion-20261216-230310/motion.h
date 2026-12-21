#pragma once

#include <stdbool.h>
#include <stdint.h>

/* DWM3001CDK LIS2DH12 INT1, active high. GPIOTE PORT ISR belongs to caller. */
#define MOTION_INT_PIN 16u /* P0.16 */

/* motion_status(): WHO_AM_I in bits 7:0 (0x33 expected), errors in
 * bits 15:8, ready in bit 16, event count in bits 31:17. */
#define MOTION_ERR_BUS    (1u << 8)
#define MOTION_ERR_NACK   (1u << 9)
#define MOTION_ERR_ID     (1u << 10)
#define MOTION_ERR_CONFIG (1u << 11)
#define MOTION_READY      (1u << 16)

bool motion_init(void);
bool motion_take(void);
uint32_t motion_status(void);

/* Debug aid: enable on a stationary board, allow at least 80 ms for an
 * acceleration sample, then disable. The self-test step should raise INT1. */
bool motion_test_set(bool enable);
