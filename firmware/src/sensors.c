/* The VL53L0X register sequence is derived from Pololu's VL53L0X library and STMicroelectronics' VL53L0X API;
   see THIRD_PARTY.md for their notices. */
#include "sensors.h"
#include "board.h"
enum { NAU = 0x2A, TOF = 0x29, IMU = 0x68, TMP = 0x48, MEM_SERIAL = 0x58 };
static bool w8(uint8_t a, uint8_t r, uint8_t v) { uint8_t b[2] = {r, v}; return i2c_write(a, b, 2); }
static bool r8(uint8_t a, uint8_t r, uint8_t *v) { return i2c_read(a, r, v, 1); }
static bool wait_mask(uint8_t a, uint8_t r, uint8_t mask, bool set, uint32_t ms) {
    uint8_t v; uint32_t t = now_ms();
    do { if (!r8(a, r, &v)) return false; if (!!(v & mask) == set) return true; delay_ms(1); } while (now_ms() - t < ms);
    return false;
}
static bool force_init(void) {
    uint8_t v;
    if (!w8(NAU, 0, 0x01)) return false;
    delay_ms(1);
    if (!w8(NAU, 0, 0x02) || !wait_mask(NAU, 0, 0x08, true, 20)) return false;
    /* internal LDO 3.0 V feeds the load cell, gain 128, 80 samples/s, output capacitor on */
    if (!w8(NAU, 0, 0x86) || !w8(NAU, 1, 0x2F) || !w8(NAU, 0x15, 0x30) || !w8(NAU, 0x1C, 0x80) || !w8(NAU, 2, 0x30)) return false;
    delay_ms(100);
    if (!w8(NAU, 2, 0x34) || !wait_mask(NAU, 2, 0x04, false, 1000)) return false;
    if (!r8(NAU, 2, &v) || (v & 0x08)) return false;
    return w8(NAU, 0, 0x96);
}
static const uint8_t tof_tuning[80][2] = {
    {0xFF,0x01},{0x00,0x00},{0xFF,0x00},{0x09,0x00},{0x10,0x00},{0x11,0x00},{0x24,0x01},{0x25,0xFF},{0x75,0x00},{0xFF,0x01},
    {0x4E,0x2C},{0x48,0x00},{0x30,0x20},{0xFF,0x00},{0x30,0x09},{0x54,0x00},{0x31,0x04},{0x32,0x03},{0x40,0x83},{0x46,0x25},
    {0x60,0x00},{0x27,0x00},{0x50,0x06},{0x51,0x00},{0x52,0x96},{0x56,0x08},{0x57,0x30},{0x61,0x00},{0x62,0x00},{0x64,0x00},
    {0x65,0x00},{0x66,0xA0},{0xFF,0x01},{0x22,0x32},{0x47,0x14},{0x49,0xFF},{0x4A,0x00},{0xFF,0x00},{0x7A,0x0A},{0x7B,0x00},
    {0x78,0x21},{0xFF,0x01},{0x23,0x34},{0x42,0x00},{0x44,0xFF},{0x45,0x26},{0x46,0x05},{0x40,0x40},{0x0E,0x06},{0x20,0x1A},
    {0x43,0x40},{0xFF,0x00},{0x34,0x03},{0x35,0x44},{0xFF,0x01},{0x31,0x04},{0x4B,0x09},{0x4C,0x05},{0x4D,0x04},{0xFF,0x00},
    {0x44,0x00},{0x45,0x20},{0x47,0x08},{0x48,0x28},{0x67,0x00},{0x70,0x04},{0x71,0x01},{0x72,0xFE},{0x76,0x00},{0x77,0x00},
    {0xFF,0x01},{0x0D,0x01},{0xFF,0x00},{0x80,0x01},{0x01,0xF8},{0xFF,0x01},{0x8E,0x01},{0x00,0x01},{0xFF,0x00},{0x80,0x00}};
static bool tof_ok;
static void t(uint8_t r, uint8_t v) { if (tof_ok) tof_ok = w8(TOF, r, v); }
static uint8_t tr(uint8_t r) { uint8_t v = 0; if (tof_ok) tof_ok = r8(TOF, r, &v); return v; }
static void tof_refcal(uint8_t seq, uint8_t b) {
    t(0x01, seq); t(0x00, 0x01 | b); if (tof_ok) tof_ok = wait_mask(TOF, 0x13, 7, true, 200); t(0x0B, 1); t(0x00, 0);
}
static bool tof_init(void) {
    tof_enable(false); delay_ms(2); tof_enable(true); delay_ms(3);
    tof_ok = true;
    if (tr(0xC0) != 0xEE) return false;
    t(0x89, tr(0x89) | 1); t(0x88, 0);
    t(0x80, 1); t(0xFF, 1); t(0x00, 0); uint8_t stop = tr(0x91); t(0x00, 1); t(0xFF, 0); t(0x80, 0);
    t(0x60, tr(0x60) | 0x12); t(0x44, 0x00); t(0x45, 0x20); t(0x01, 0xFF);
    /* reference SPAD count and map */
    t(0x80, 1); t(0xFF, 1); t(0x00, 0); t(0xFF, 6); t(0x83, tr(0x83) | 4); t(0xFF, 7); t(0x81, 1); t(0x80, 1); t(0x94, 0x6B); t(0x83, 0);
    if (tof_ok) tof_ok = wait_mask(TOF, 0x83, 0xFF, true, 200);
    t(0x83, 1); uint8_t info = tr(0x92);
    t(0x81, 0); t(0xFF, 6); t(0x83, tr(0x83) & ~4); t(0xFF, 1); t(0x00, 1); t(0xFF, 0); t(0x80, 0);
    uint8_t m[7] = {0xB0};
    if (!tof_ok || !i2c_read(TOF, 0xB0, m + 1, 6)) return false;
    t(0xFF, 1); t(0x4F, 0); t(0x4E, 0x2C); t(0xFF, 0); t(0xB6, 0xB4);
    int first = info & 0x80 ? 12 : 0, on = 0;
    for (int i = 0; i < 48; i++) {
        uint8_t bit = 1u << (i % 8);
        if (i < first || on == (info & 0x7F)) m[1 + i / 8] &= ~bit; else if (m[1 + i / 8] & bit) on++;
    }
    if (!tof_ok || !i2c_write(TOF, m, 7)) return false;
    for (int i = 0; i < 80; i++) t(tof_tuning[i][0], tof_tuning[i][1]);
    t(0x0A, 4); t(0x84, tr(0x84) & ~0x10); t(0x0B, 1);
    tof_refcal(0x01, 0x40); tof_refcal(0x02, 0x00); t(0x01, 0xE8);
    t(0x80, 1); t(0xFF, 1); t(0x00, 0); t(0x91, stop); t(0x00, 1); t(0xFF, 0); t(0x80, 0); t(0x00, 2);
    return tof_ok;
}
static bool imu_init(sensors_t *s) {
    uint8_t v, c[33] = {0x5E};
    s->imu_nocfg = false;
    if (!r8(IMU, 0, &v) || v != 0x24) return false;
    if (bmi270_config_len == 0) { s->imu_nocfg = true; return false; }     /* no measurements without Bosch's file */
    w8(IMU, 0x7E, 0xB6); delay_ms(5);
    if (!w8(IMU, 0x7C, 0)) return false;
    delay_ms(1);
    if (!w8(IMU, 0x59, 0)) return false;
    for (uint32_t i = 0; i < bmi270_config_len; i += 32) {
        uint8_t a[3] = {0x5B, (uint8_t)(i / 2 & 15), (uint8_t)(i / 2 >> 4)};
        for (int k = 0; k < 32; k++) c[1 + k] = bmi270_config_file[i + k];
        if (!i2c_write(IMU, a, 3) || !i2c_write(IMU, c, 33)) return false;
        watchdog_feed();
    }
    if (!w8(IMU, 0x59, 1)) return false;
    delay_ms(25);
    if (!r8(IMU, 0x21, &v) || (v & 15) != 1) return false;
    return w8(IMU, 0x40, 0xA8) && w8(IMU, 0x41, 1) && w8(IMU, 0x42, 0xA9) && w8(IMU, 0x43, 0) && w8(IMU, 0x7D, 0x0E) && w8(IMU, 0x7C, 2);
}
static uint32_t t_force, t_range, t_retry, t_slow, t_imu;
void sensors_init(sensors_t *s) {
    uint8_t b[2];
    *s = (sensors_t){0};
    s->mem_ok = i2c_read(MEM_SERIAL, 0x80, s->serial, 16);
    for (uint8_t a = 0x51; a < 0x58 && !s->tool_addr; a++) if (i2c_write(a, 0, 0)) s->tool_addr = a;
    s->temp_ok = i2c_read(TMP, 0x0F, b, 2) && (b[0] & 0x0F) == 0x01 && b[1] == 0x17;
    s->force_ok = force_init(); s->range_ok = tof_init(); s->imu_ok = imu_init(s);
    t_force = t_range = t_retry = t_slow = t_imu = now_ms();
    t_slow -= 200;                               /* read the temperature on the first poll: until then temp_cc is 0, not a measurement */
}
void sensors_poll(sensors_t *s) {
    uint32_t n = now_ms(); uint8_t b[12];
    if (s->force_ok) {
        if (!r8(NAU, 0, b)) s->force_ok = false;
        else if (b[0] & 0x20) {
            if (i2c_read(NAU, 0x12, b, 3)) {
                s->force_raw = (int32_t)((uint32_t)b[0] << 24 | (uint32_t)b[1] << 16 | (uint32_t)b[2] << 8) >> 8;
                s->force_seq++; t_force = n;
            } else s->force_ok = false;
        } else if (n - t_force > 500) s->force_ok = false;
    }
    if (s->range_ok) {
        if (!r8(TOF, 0x13, b)) s->range_ok = false;
        else if (b[0] & 7) {
            if (i2c_read(TOF, 0x14, b, 12) && w8(TOF, 0x0B, 1)) {
                s->range_status = b[0] >> 3 & 15; s->range_mm = (uint16_t)(b[10] << 8 | b[11]); t_range = n;
            } else s->range_ok = false;
        } else if (n - t_range > 500) s->range_ok = false;
    }
    if (s->imu_ok && n - t_imu >= 10) {
        t_imu = n;
        if (i2c_read(IMU, 0x0C, b, 12)) for (int i = 0; i < 3; i++) {
            s->acc[i] = (int16_t)(b[2 * i] | b[2 * i + 1] << 8); s->gyr[i] = (int16_t)(b[6 + 2 * i] | b[7 + 2 * i] << 8);
        } else s->imu_ok = false;
    }
    if (n - t_slow >= 200) {
        t_slow = n; s->temp_ok = false;
        if (i2c_read(TMP, 0, b, 2)) {
            int16_t raw = (int16_t)(b[0] << 8 | b[1]);
            if (raw != INT16_MIN) { s->temp_cc = (int16_t)((int32_t)raw * 25 / 32); s->temp_ok = true; }
        }
    }
    if (n - t_retry >= 2000) {                   /* one lost sensor per round */
        if (!s->force_ok) { s->force_ok = force_init(); t_force = now_ms(); }
        else if (!s->range_ok) { s->range_ok = tof_init(); t_range = now_ms(); }
        else if (!s->imu_ok && !s->imu_nocfg) s->imu_ok = imu_init(s);
        t_retry = now_ms();
    }
}
