/* PC tests: the real safety.c, protocol.c and sensors.c against simulated time and I2C devices */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "safety.h"
#include "protocol.h"
#include "sensors.h"
#include "board.h"
static int checks, bad;
#define OK(c) do { checks++; if (!(c)) { bad++; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)

static uint32_t T; static uint8_t ctr; static safety_t s;
static void run(int ms, bool l1, bool l2) { while (ms--) safety_tick(&s, ++T, l1, l2); }
static void drive(int ms, int duty, bool l1, bool l2) { while (ms--) { if (T % 20 == 0) safety_command(&s, T, duty, ++ctr); safety_tick(&s, ++T, l1, l2); } }
static void fresh(void) { safety_init(&s, T, true); run(20, 0, 0); OK(safety_arm(&s, T)); safety_command(&s, T, 0, ++ctr); }

static void t_safety(void) {
    T = 0xFFFFFF00u;                                                  /* the ms counter wraps during these tests */
    safety_init(&s, T, true); OK(!safety_arm(&s, T)); run(5, 0, 0); OK(!safety_arm(&s, T));
    safety_command(&s, T, 500, ++ctr); run(50, 0, 0); OK(s.duty == 0 && s.out == OUT_COAST);          /* disarmed: no drive */
    fresh(); drive(300, 600, 0, 0); OK(s.duty == 600 && s.out == OUT_DRIVE);
    run(1, 1, 0); OK(s.duty == 0 && s.out == OUT_BRAKE && s.state == ST_ARMED);                       /* limit: same tick */
    drive(100, 600, 1, 0); OK(s.duty == 0);
    drive(400, 600, 0, 0); OK(s.duty == 0);                                                          /* released: must not restart itself */
    drive(300, -400, 0, 0); OK(s.duty == -400);
    fresh(); drive(300, 600, 1, 0); OK(s.duty == 0); drive(400, -300, 1, 0); OK(s.duty == -300);      /* may leave the limit */
    run(1, 0, 1); OK(s.duty == 0);
    fresh(); drive(300, 700, 0, 0); run(CMD_TIMEOUT_MS + 1, 0, 0); OK(s.duty == 0 && s.state == ST_DISARMED && s.faults == F_TIMEOUT);
    OK(!safety_arm(&s, T)); drive(100, 700, 0, 0); OK(s.duty == 0); OK(safety_clear(&s)); OK(safety_arm(&s, T)); OK(s.target == 0);
    fresh(); drive(100, 500, 0, 0); for (int i = 0; i < 150; i++) { safety_command(&s, T, 500, ctr); run(1, 0, 0); }
    OK(s.faults == F_TIMEOUT);                                                                       /* repeated counter: host looks dead */
    fresh(); drive(300, 500, 0, 0); run(1, 1, 1); OK(s.faults == F_BOTH_LIMITS && s.duty == 0); OK(!safety_clear(&s));
    fresh(); drive(MAX_RUN_MS + 50, 500, 0, 0); OK(s.faults & F_RUNTIME); OK(s.duty == 0);
    fresh(); for (int i = 0; i < 12; i++) { drive(1000, 500, 0, 0); drive(60, 0, 0, 0); } OK(s.faults & F_RUNTIME);  /* short pauses do not reset it */
    fresh(); for (int i = 0; i < 12; i++) { drive(1000, 500, 0, 0); drive(600, 0, 0, 0); } OK(!s.faults);
    fresh(); drive(300, 500, 0, 0); safety_temperature(&s, 7000); run(1, 0, 0); OK(s.faults == F_OVERTEMP && s.duty == 0); OK(!safety_clear(&s));
    safety_temperature(&s, 6500); OK(!safety_clear(&s)); safety_temperature(&s, 5900); OK(safety_clear(&s));
    fresh(); drive(300, 800, 0, 0); drive(25, -800, 0, 0); OK(s.duty == 0 && s.out == OUT_BRAKE); drive(500, -800, 0, 0); OK(s.duty == -800);
    fresh(); OK(!safety_command(&s, T, 1001, ++ctr)); OK(!safety_command(&s, T, -32768, ++ctr));
    fresh(); drive(300, 800, 0, 0); safety_disarm(&s, T); OK(s.duty == 0 && s.out == OUT_BRAKE); run(BRAKE_MS + 1, 0, 0); OK(s.out == OUT_COAST);
    safety_init(&s, T, false); run(20, 0, 0); OK(!safety_arm(&s, T)); OK(!safety_clear(&s)); OK(s.faults == F_CLOCK);

    /* random abuse: these must hold on every millisecond */
    srand(1); safety_init(&s, T, true); int16_t prev = 0; uint32_t last_ok = T; bool l1 = 0, l2 = 0; long drove = 0;
    for (long i = 0; i < 3000000; i++) {
        int r = rand() % 1000;
        if (r < 60) { if (safety_command(&s, T, rand() % 2401 - 1200, rand() % 8 ? ++ctr : ctr)) last_ok = T; }
        else if (r < 80) { if (s.state == ST_DISARMED && safety_arm(&s, T)) last_ok = T; }
        else if (r < 100) safety_clear(&s);
        else if (r == 100) safety_disarm(&s, T);
        else if (r == 101) safety_temperature(&s, rand() % 9000);
        else if (r < 104) l1 = !l1;
        else if (r < 106) l2 = rand() % 4 == 0;
        safety_tick(&s, ++T, l1, l2);
        bool good = s.duty >= -1000 && s.duty <= 1000 && !(s.duty && (s.state != ST_ARMED || s.faults || s.out != OUT_DRIVE))
            && !(s.duty > 0 && l1) && !(s.duty < 0 && l2) && !(l1 && l2 && s.duty) && !(s.duty && T - last_ok > CMD_TIMEOUT_MS) && !(s.hot && s.duty)
            && !((prev > 0 && s.duty < 0) || (prev < 0 && s.duty > 0)) && abs(s.duty) - abs(prev) <= RAMP_PER_MS && !(s.out == OUT_DRIVE && !s.duty);
        checks++; if (!good) { if (bad++ < 5) printf("FAIL random step %ld duty %d\n", i, s.duty); }
        prev = s.duty; drove += s.duty != 0;
    }
    OK(drove > 50000);                                                /* the random test really did run the motor */
    printf("random: motor on in %ld of 3000000 ms\n", drove);
}
static void t_protocol(void) {
    uint8_t d[8] = {0x2C, 0x01, 7}; int16_t du; uint8_t c; d[3] = crc8(ID_MOTOR, d, 3);
    OK(parse_motor(d, 4, &du, &c) && du == 300 && c == 7); OK(!parse_motor(d, 3, &du, &c)); OK(!parse_motor(d, 8, &du, &c));
    for (int b = 0; b < 32; b++) { d[b / 8] ^= 1 << b % 8; OK(!parse_motor(d, 4, &du, &c)); d[b / 8] ^= 1 << b % 8; }
    put16(d, -1000); d[3] = crc8(ID_MOTOR, d, 3); OK(parse_motor(d, 4, &du, &c) && du == -1000); OK(!parse_control(d, 4, &c));
    uint8_t e[4] = {CTL_ARM, (uint8_t)~CTL_ARM, 1}; e[3] = crc8(ID_CONTROL, e, 3); OK(parse_control(e, 4, &c) && c == CTL_ARM);
    printf("VEC %02X %02X\n", d[3], e[3]);
}
/* ---- simulated devices ---- */
static uint32_t ms; static uint8_t reg[128][256]; static bool present[128]; static int nw;
static uint8_t up[8192]; static int upn;
uint32_t now_ms(void) { return ms; }
void delay_ms(uint32_t n) { ms += n; }
void watchdog_feed(void) {}
void tof_enable(bool on) { (void)on; }
bool i2c_write(uint8_t a, const uint8_t *b, int n) {
    if (!present[a]) return false;
    nw++;
    if (a == 0x68 && n == 33 && b[0] == 0x5E) { int at = 2 * (reg[a][0x5B] | reg[a][0x5C] << 4); if (at + 32 <= 8192) memcpy(up + at, b + 1, 32); upn += 32; return true; }
    for (int i = 1; i < n; i++) reg[a][(uint8_t)(b[0] + i - 1)] = b[i];
    if (a == 0x2A && b[0] == 0 && n > 1 && (b[1] & 2)) reg[a][0] |= 0x28;      /* powered up, data ready */
    if (a == 0x2A && b[0] == 2) reg[a][2] &= ~4;                              /* calibration done */
    if (a == 0x29 && b[0] == 0x83 && b[1] == 0) reg[a][0x83] = 0x10;
    if (a == 0x68 && b[0] == 0x59 && b[1] == 1) reg[a][0x21] = 1;
    return true;
}
bool i2c_read(uint8_t a, uint8_t r, uint8_t *b, int n) { if (!present[a]) return false; for (int i = 0; i < n; i++) b[i] = reg[a][(uint8_t)(r + i)]; return true; }
static void t_sensors(void) {
    sensors_t x; uint32_t t0 = ms;
    sensors_init(&x); OK(!x.force_ok && !x.range_ok && !x.temp_ok && !x.imu_ok && !x.mem_ok); OK(ms - t0 < 3000);   /* empty bus */
    for (int i = 0; i < 500; i++) { sensors_poll(&x); ms += 10; }
    memset(present, 0, sizeof present); present[0x2A] = present[0x29] = present[0x48] = present[0x58] = present[0x68] = present[0x52] = true;
    reg[0x29][0xC0] = 0xEE; reg[0x29][0x13] = 4; reg[0x29][0x92] = 0x85; memset(&reg[0x29][0xB0], 0xFF, 6);
    reg[0x48][0x0F] = 0x01; reg[0x48][0x10] = 0x17; reg[0x68][0] = 0x24; for (int i = 0; i < 16; i++) reg[0x58][0x80 + i] = i + 1;
    sensors_init(&x); OK(x.force_ok && x.range_ok && x.temp_ok && x.mem_ok); OK(x.tool_addr == 0x52); OK(x.serial[0] == 1 && x.serial[15] == 16);
    OK(x.imu_nocfg == (bmi270_config_len == 0)); OK(x.imu_ok == (bmi270_config_len != 0));
    if (bmi270_config_len) { OK(bmi270_config_len == 8192 && upn == 8192 && !memcmp(up, bmi270_config_file, 8192)); }
    OK(reg[0x2A][0] & 0x10); OK(reg[0x2A][1] == 0x2F && reg[0x2A][0x1C] == 0x80 && reg[0x2A][0x15] == 0x30);
    OK(reg[0x29][0xB0] == 0 && reg[0x29][0xB1] == 0xF0 && reg[0x29][0xB2] == 0x01 && reg[0x29][0xB3] == 0);   /* aperture, 5 SPADs from 12 */
    reg[0x2A][0x12] = 0xFF; reg[0x2A][0x13] = 0xFF; reg[0x2A][0x14] = 0xFE; reg[0x48][0] = 0x0C; reg[0x48][1] = 0x80;
    reg[0x29][0x14] = 11 << 3; reg[0x29][0x1E] = 1; reg[0x29][0x1F] = 0x2C; reg[0x68][0x0C] = 0; reg[0x68][0x0D] = 0x80;
    reg[0x29][0x13] = 4; sensors_poll(&x); OK(x.temp_ok && x.temp_cc == 2500);      /* first poll: real temperature, no wait */
    reg[0x29][0x13] = 4; ms += 250; sensors_poll(&x);
    OK(x.force_raw == -2); OK(x.temp_cc == 2500); OK(x.range_mm == 300 && x.range_status == 11);
    if (bmi270_config_len) OK(x.acc[0] == -32768);
    reg[0x48][0] = 0xFF; reg[0x48][1] = 0x80; ms += 250; sensors_poll(&x); OK(x.temp_cc == -100);
    reg[0x48][0] = 0x80; reg[0x48][1] = 0; ms += 250; sensors_poll(&x); OK(!x.temp_ok);          /* no conversion yet */
    present[0x2A] = false; sensors_poll(&x); OK(!x.force_ok); present[0x2A] = true; ms += 2100; sensors_poll(&x); OK(x.force_ok);  /* comes back */
    reg[0x2A][0] &= ~0x20; ms += 600; sensors_poll(&x); OK(!x.force_ok);                          /* frozen converter is noticed */
}
int main(void) { t_safety(); t_protocol(); t_sensors(); printf("%d checks, %d failed\n", checks, bad); return bad != 0; }
