#include "protocol.h"
static uint8_t step(uint8_t c, uint8_t b) { c ^= b; for (int i = 0; i < 8; i++) c = (c & 0x80) ? (uint8_t)((c << 1) ^ 0x1D) : (uint8_t)(c << 1); return c; }
uint8_t crc8(uint16_t id, const uint8_t *d, int n) {
    uint8_t c = step(step(0xFF, id >> 8), id & 0xFF);
    while (n-- > 0) c = step(c, *d++);
    return c;
}
bool parse_motor(const uint8_t *d, int dlc, int16_t *duty, uint8_t *ctr) {
    if (dlc != 4 || crc8(ID_MOTOR, d, 3) != d[3]) return false;
    *duty = (int16_t)(d[0] | d[1] << 8); *ctr = d[2]; return true;
}
bool parse_control(const uint8_t *d, int dlc, uint8_t *cmd) {
    if (dlc != 4 || crc8(ID_CONTROL, d, 3) != d[3] || (d[0] ^ d[1]) != 0xFF) return false;
    *cmd = d[0]; return true;
}
void put16(uint8_t *p, int16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)((uint16_t)v >> 8); }
void put32(uint8_t *p, int32_t v) { for (int i = 0; i < 4; i++) p[i] = (uint8_t)((uint32_t)v >> (8 * i)); }
