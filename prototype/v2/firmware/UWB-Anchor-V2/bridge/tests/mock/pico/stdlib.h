#ifndef MOCK_STDLIB_H
#define MOCK_STDLIB_H
#include <stdint.h>
#define GPIO_FUNC_SPI 1
#define GPIO_OUT 1
#define GPIO_IN 0
static inline void gpio_put(unsigned p, unsigned v) {(void)p; (void)v;}
static inline void gpio_init(unsigned p) {(void)p;}
static inline void gpio_set_dir(unsigned p, unsigned d) {(void)p; (void)d;}
static inline void gpio_set_function(unsigned p, unsigned f) {(void)p; (void)f;}
#endif
