/* Bench only. Execute the tag application entirely from SRAM. */
MEMORY {
 FLASH (rx) : ORIGIN = 0x20000000, LENGTH = 0x14000
 RAM (rwx) : ORIGIN = 0x20014000, LENGTH = 0xc000
}
INCLUDE build/common.ld
