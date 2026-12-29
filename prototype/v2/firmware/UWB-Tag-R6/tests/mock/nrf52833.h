#ifndef MOCK_NRF52833_H
#define MOCK_NRF52833_H
#include <stdint.h>
typedef struct {
    uint32_t OUTSET;
    uint32_t OUTCLR;
    uint32_t IN;
    uint32_t PIN_CNF[32];
} NRF_GPIO_Type;
extern NRF_GPIO_Type mock_p0, mock_p1;
#define NRF_P0 (&mock_p0)
#define NRF_P1 (&mock_p1)
#define GPIO_PIN_CNF_DIR_Pos 0
#define GPIO_PIN_CNF_DIR_Input 0
#define GPIO_PIN_CNF_DIR_Output 1
#define GPIO_PIN_CNF_INPUT_Pos 1
#define GPIO_PIN_CNF_INPUT_Connect 0
#define GPIO_PIN_CNF_INPUT_Disconnect 1
#define GPIO_PIN_CNF_PULL_Pos 2
#define GPIO_PIN_CNF_PULL_Disabled 0
#define GPIO_PIN_CNF_DRIVE_Pos 8
#define GPIO_PIN_CNF_DRIVE_S0S1 0
#define GPIO_PIN_CNF_SENSE_Pos 16
#define GPIO_PIN_CNF_SENSE_Disabled 0
#endif
