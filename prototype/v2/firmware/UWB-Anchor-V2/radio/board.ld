/* Standalone nRF52833 image, no SoftDevice or bootloader required. */
MEMORY {
 FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 0x80000
 RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 0x20000
}
INCLUDE build/common.ld

