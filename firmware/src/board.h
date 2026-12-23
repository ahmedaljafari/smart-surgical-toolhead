/* Hardware layer: STM32F413CHU6 on Smart Surgical Toolhead rev B, 48 MHz from the 8 MHz crystal */
#ifndef BOARD_H
#define BOARD_H
#include <stdint.h>
#include <stdbool.h>
#include "safety.h"
bool board_clock(void);                 /* false: crystal did not start */
void board_init(bool clock_ok);
bool board_was_watchdog_reset(void);
void watchdog_start(void);
void watchdog_feed(void);
uint32_t now_ms(void);
void delay_ms(uint32_t ms);
void motor_write(outmode_t out, int16_t duty);
bool limit_hit(int i);
void leds(bool green, bool red);
void tof_enable(bool on);
bool can_send(uint16_t id, const uint8_t *d, int n);     /* false: no free mailbox, frame dropped */
bool can_recv(uint16_t *id, uint8_t *d, int *n);
bool i2c_write(uint8_t addr, const uint8_t *buf, int n); /* n = 0 probes the address */
bool i2c_read(uint8_t addr, uint8_t reg, uint8_t *buf, int n);
#endif
