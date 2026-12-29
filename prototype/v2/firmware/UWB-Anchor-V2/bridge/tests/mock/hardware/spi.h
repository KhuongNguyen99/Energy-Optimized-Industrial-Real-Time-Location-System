#ifndef MOCK_SPI_H
#define MOCK_SPI_H
#include <stddef.h>
#include <stdint.h>
#define spi0 0
#define SPI_CPOL_0 0
#define SPI_CPHA_0 0
#define SPI_MSB_FIRST 0
static inline void spi_init(unsigned p, unsigned hz) {(void)p; (void)hz;}
static inline void spi_set_format(unsigned p, unsigned b, unsigned c, unsigned h, unsigned m) {
    (void)p; (void)b; (void)c; (void)h; (void)m;
}
static inline void spi_write_blocking(unsigned p, const uint8_t *b, size_t n) {
    (void)p; (void)b; (void)n;
}
static inline void spi_read_blocking(unsigned p, uint8_t f, uint8_t *b, size_t n) {
    (void)p; (void)f; (void)b; (void)n;
}
#endif
