#include "board.h"
#include "protocol.h"
#include "sensors.h"
volatile uint32_t g_ms;
static safety_t safety; static sensors_t sens;
static volatile bool ready;
static volatile uint32_t rejected;

static void on_frame(uint16_t id, const uint8_t *d, int n) {
    int16_t duty; uint8_t x; bool ok = false;
    if (id == ID_MOTOR && parse_motor(d, n, &duty, &x)) ok = safety_command(&safety, g_ms, duty, x);
    else if (id == ID_CONTROL && parse_control(d, n, &x)) {
        if (x == CTL_DISARM) { safety_disarm(&safety, g_ms); ok = true; }
        else if (x == CTL_ARM) ok = ready && safety_arm(&safety, g_ms);
        else if (x == CTL_CLEAR) ok = safety_clear(&safety);
    }
    if (!ok) rejected++;
}
/* The whole motor path lives here, so a slow or stuck sensor cannot delay a stop. */
void SysTick_Handler(void) {
    uint16_t id; uint8_t d[8]; int n;
    g_ms++;
    for (int i = 0; i < 3 && can_recv(&id, d, &n); i++) on_frame(id, d, n);
    safety_tick(&safety, g_ms, limit_hit(0), limit_hit(1));
    motor_write(safety.out, safety.duty);
}
int main(void) {
    static uint32_t t_stat, t_force, t_range, t_imu, t_info, t_fed; uint8_t d[8], seq = 0;
    bool clk = board_clock(), wdg = board_was_watchdog_reset();
    safety_init(&safety, 0, clk);
    board_init(clk);
    watchdog_start();
    sensors_init(&sens);
    ready = true;
    for (;;) {
        uint32_t now = now_ms();
        if (now != t_fed) { t_fed = now; watchdog_feed(); }      /* stops feeding if the 1 ms tick dies */
        sensors_poll(&sens);
        if (sens.temp_ok) safety_temperature(&safety, sens.temp_cc);
        leds(safety.state == ST_ARMED || (now / 500 & 1), safety.faults != 0);
        if (!clk) continue;
        if (now - t_stat >= 20) {
            t_stat = now;
            d[0] = safety.state | (uint8_t)(safety.out << 4); d[1] = safety.faults; d[2] = safety.lim[0] | safety.lim[1] << 1;
            put16(d + 3, safety.duty);
            d[5] = (sens.force_ok ? S_FORCE : 0) | (sens.range_ok ? S_RANGE : 0) | (sens.temp_ok ? S_TEMP : 0) | (sens.imu_ok ? S_IMU : 0)
                 | (sens.mem_ok ? S_MEM : 0) | (wdg ? S_WDG_RESET : 0) | (sens.imu_nocfg ? S_IMU_NOCFG : 0);
            d[6] = seq++; d[7] = crc8(ID_STATUS, d, 7);
            can_send(ID_STATUS, d, 8);
        } else if (now - t_force >= 20) {
            t_force = now; put32(d, sens.force_raw); d[4] = sens.force_seq; d[5] = sens.force_ok; d[6] = 0; d[7] = crc8(ID_FORCE, d, 7);
            can_send(ID_FORCE, d, 8);
        } else if (now - t_range >= 50) {
            t_range = now; put16(d, (int16_t)sens.range_mm); d[2] = sens.range_status; d[3] = sens.range_ok;
            put16(d + 4, sens.temp_cc); d[6] = sens.temp_ok; d[7] = crc8(ID_RANGE, d, 7);
            can_send(ID_RANGE, d, 8);
        } else if (sens.imu_ok && now - t_imu >= 20) {
            t_imu = now;
            for (int i = 0; i < 3; i++) put16(d + 2 * i, sens.acc[i]);
            can_send(ID_ACCEL, d, 6);
            for (int i = 0; i < 3; i++) put16(d + 2 * i, sens.gyr[i]);
            can_send(ID_GYRO, d, 6);
        } else if (now - t_info >= 1000) {
            t_info = now; d[0] = FW_VERSION; d[1] = sens.tool_addr; put16(d + 2, (int16_t)rejected);
            for (int i = 0; i < 4; i++) d[4 + i] = sens.serial[12 + i];
            can_send(ID_INFO, d, 8);
        }
    }
}
