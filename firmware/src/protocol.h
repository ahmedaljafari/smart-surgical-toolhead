#ifndef PROTOCOL_H
#define PROTOCOL_H
#include <stdint.h>
#include <stdbool.h>
#define FW_VERSION 1
enum { ID_MOTOR = 0x120, ID_CONTROL = 0x121,                                   /* host -> toolhead */
       ID_STATUS = 0x180, ID_FORCE = 0x181, ID_RANGE = 0x182, ID_ACCEL = 0x183, ID_GYRO = 0x184, ID_INFO = 0x185 };
enum { CTL_DISARM = 1, CTL_ARM = 2, CTL_CLEAR = 3 };
enum { S_FORCE = 1, S_RANGE = 2, S_TEMP = 4, S_IMU = 8, S_MEM = 16, S_WDG_RESET = 32, S_IMU_NOCFG = 64 };
uint8_t crc8(uint16_t id, const uint8_t *d, int n);                            /* poly 0x1D, init 0xFF, ID first */
bool parse_motor(const uint8_t *d, int dlc, int16_t *duty, uint8_t *ctr);      /* duty_lo duty_hi ctr crc */
bool parse_control(const uint8_t *d, int dlc, uint8_t *cmd);                   /* cmd ~cmd ctr crc */
void put16(uint8_t *p, int16_t v);
void put32(uint8_t *p, int32_t v);
#endif
