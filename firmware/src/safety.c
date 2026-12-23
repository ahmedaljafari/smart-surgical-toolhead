#include "safety.h"

static void stop(safety_t *s, uint32_t now) {
    if (s->duty != 0) { s->out = OUT_BRAKE; s->t_brake = now; }
    s->duty = 0;
}
static void trip(safety_t *s, uint32_t now, uint8_t f) {
    s->faults |= f; s->state = ST_DISARMED; s->target = 0; stop(s, now);
}
void safety_init(safety_t *s, uint32_t now, bool clock_ok) {
    *s = (safety_t){0};
    s->lim[0] = s->lim[1] = true;                /* assume hit until the inputs prove otherwise */
    s->lim_quiet[0] = s->lim_quiet[1] = now;
    s->out = OUT_COAST;
    if (!clock_ok) s->faults = F_CLOCK;
}
bool safety_arm(safety_t *s, uint32_t now) {
    if (s->state == ST_ARMED) return true;
    if (s->faults || s->hot || (s->lim[0] && s->lim[1])) return false;
    s->state = ST_ARMED; s->target = 0; s->t_cmd = now;
    return true;
}
void safety_disarm(safety_t *s, uint32_t now) { s->state = ST_DISARMED; s->target = 0; stop(s, now); }
bool safety_clear(safety_t *s) {
    if (s->state == ST_ARMED || s->hot || (s->lim[0] && s->lim[1])) return false;
    s->faults &= F_CLOCK;                        /* a dead crystal needs a repair and a reset */
    return s->faults == 0;
}
bool safety_command(safety_t *s, uint32_t now, int16_t duty, uint8_t ctr) {
    if (duty > DUTY_MAX || duty < -DUTY_MAX) return false;
    if (s->ctr_valid && ctr == s->last_ctr) return false;    /* a repeated frame is not proof the host is alive */
    s->last_ctr = ctr; s->ctr_valid = true;
    if (s->state != ST_ARMED) return false;
    s->t_cmd = now; s->target = duty;
    if (duty <= 0) s->blocked[0] = false;
    if (duty >= 0) s->blocked[1] = false;
    return true;
}
void safety_temperature(safety_t *s, int16_t cc) {
    if (cc >= TEMP_TRIP_CC) s->hot = true; else if (cc <= TEMP_CLEAR_CC) s->hot = false;
}
void safety_tick(safety_t *s, uint32_t now, bool lim1, bool lim2) {
    const bool raw[2] = {lim1, lim2};
    for (int i = 0; i < 2; i++) {
        if (raw[i]) { s->lim[i] = true; s->lim_quiet[i] = now; }
        else if (now - s->lim_quiet[i] >= LIMIT_RELEASE_MS) s->lim[i] = false;
    }
    if (s->state == ST_ARMED) {
        if (now - s->t_cmd >= CMD_TIMEOUT_MS) trip(s, now, F_TIMEOUT);
        else if (s->lim[0] && s->lim[1]) trip(s, now, F_BOTH_LIMITS);
        else if (s->hot) trip(s, now, F_OVERTEMP);
    }
    int16_t want = s->state == ST_ARMED ? s->target : 0;
    if (want > 0 && s->lim[0]) s->blocked[0] = true;
    if (want < 0 && s->lim[1]) s->blocked[1] = true;
    if ((want > 0 && s->blocked[0]) || (want < 0 && s->blocked[1])) want = 0;

    /* run timer: only a real rest restarts it, so brief zero commands cannot defeat it */
    if (want != 0) {
        if (!s->running) { s->running = true; s->t_run = now; }
        s->t_rest = now;
        if (now - s->t_run >= MAX_RUN_MS) { trip(s, now, F_RUNTIME); want = 0; }
    } else if (s->running && now - s->t_rest >= RUN_RESET_MS) s->running = false;

    if (want == 0) stop(s, now);
    else if ((want > 0 && s->duty < 0) || (want < 0 && s->duty > 0)) stop(s, now);   /* reversal: brake first */
    else if (!(s->out == OUT_BRAKE && now - s->t_brake < BRAKE_MS)) {
        int16_t d = s->duty;
        if (want > 0) d = (want - d > RAMP_PER_MS) ? d + RAMP_PER_MS : want;
        else          d = (d - want > RAMP_PER_MS) ? d - RAMP_PER_MS : want;
        s->duty = d; s->out = OUT_DRIVE;
    }
    if (s->out == OUT_BRAKE && now - s->t_brake >= BRAKE_MS) s->out = OUT_COAST;
}
