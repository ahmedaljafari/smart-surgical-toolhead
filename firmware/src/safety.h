/* Motor safety logic. No hardware access, so the same file is compiled for the board and for the PC tests. */
#ifndef SAFETY_H
#define SAFETY_H
#include <stdint.h>
#include <stdbool.h>

#define DUTY_MAX          1000   /* permille */
#define RAMP_PER_MS       5      /* permille per ms: 0 to 100 % in 200 ms */
#define CMD_TIMEOUT_MS    100    /* no fresh command for this long: stop and disarm */
#define MAX_RUN_MS        10000  /* longest continuous run */
#define RUN_RESET_MS      500    /* rest needed before the run timer restarts */
#define BRAKE_MS          200    /* short the motor this long after a stop, then coast */
#define LIMIT_RELEASE_MS  10     /* a limit trips at once, but must be quiet this long to release */
#define TEMP_TRIP_CC      7000   /* board temperature trip, 0.01 C */
#define TEMP_CLEAR_CC     6000

enum { F_TIMEOUT = 1, F_BOTH_LIMITS = 2, F_RUNTIME = 4, F_OVERTEMP = 8, F_CLOCK = 16 };
enum { ST_DISARMED = 0, ST_ARMED = 1 };
typedef enum { OUT_COAST, OUT_BRAKE, OUT_DRIVE } outmode_t;

typedef struct {
    uint8_t state, faults, last_ctr; bool ctr_valid;
    bool lim[2], blocked[2]; uint32_t lim_quiet[2];          /* [0] stops positive duty, [1] stops negative duty */
    /* blocked: a limit stopped this direction; the host must command zero or the other way first */
    int16_t target, duty; outmode_t out;
    uint32_t t_cmd, t_run, t_rest, t_brake; bool running;
    bool hot;
} safety_t;

void safety_init(safety_t *s, uint32_t now, bool clock_ok);
bool safety_arm(safety_t *s, uint32_t now);
void safety_disarm(safety_t *s, uint32_t now);
bool safety_clear(safety_t *s);
bool safety_command(safety_t *s, uint32_t now, int16_t duty, uint8_t ctr);
void safety_temperature(safety_t *s, int16_t centi_c);
/* call every 1 ms; lim1/lim2 true = switch hit, or its wire broken */
void safety_tick(safety_t *s, uint32_t now, bool lim1, bool lim2);
#endif
