#include "board.h"
#define R(a) (*(volatile uint32_t *)(a))
#define RCC(o)   R(0x40023800u + (o))
#define PA(o)    R(0x40020000u + (o))
#define PB(o)    R(0x40020400u + (o))
#define TIM5(o)  R(0x40000C00u + (o))
#define I2C(o)   R(0x40005400u + (o))
#define CAN(o)   R(0x40006400u + (o))
#define IWDG(o)  R(0x40003000u + (o))
#define FLASH_ACR R(0x40023C00u)
#define STK(o)   R(0xE000E010u + (o))
enum { MODER = 0, OTYPER = 4, PUPDR = 0x0C, IDR = 0x10, BSRR = 0x18, AFRL = 0x20, AFRH = 0x24 };
#define PWM_TOP 2400u                    /* 48 MHz / 2400 = 20 kHz */
extern volatile uint32_t g_ms;

static inline uint32_t irq_off(void) { uint32_t p; __asm volatile("mrs %0, primask\n cpsid i" : "=r"(p)::"memory"); return p; }
static inline void irq_restore(uint32_t p) { __asm volatile("msr primask, %0" :: "r"(p) : "memory"); }

bool board_clock(void) {
    RCC(0x00) |= 1u << 16;                                   /* HSEON */
    for (uint32_t i = 0; !(RCC(0) & (1u << 17)); i++) if (i > 400000) return false;
    FLASH_ACR = 0x702;                                       /* caches, prefetch, 2 wait states */
    /* 8 MHz / 4 * 96 / 4 = 48 MHz; Q = 4, R = 2, source HSE */
    RCC(0x04) = 4u | 96u << 6 | 1u << 16 | 1u << 22 | 4u << 24 | 2u << 28;
    RCC(0x00) |= 1u << 24;
    for (uint32_t i = 0; !(RCC(0) & (1u << 25)); i++) if (i > 400000) return false;
    RCC(0x08) = (RCC(0x08) & ~3u) | 2u;
    for (uint32_t i = 0; (RCC(0x08) & 0xC) != 8; i++) if (i > 400000) return false;
    RCC(0x00) |= 1u << 19;                                   /* clock security: crystal failure raises NMI */
    return true;
}
bool board_was_watchdog_reset(void) { bool w = RCC(0x74) & (1u << 29); RCC(0x74) |= 1u << 24; return w; }
void watchdog_start(void) {                                  /* 32 kHz / 32, 1000 counts: about 1 s */
    IWDG(0) = 0xCCCC; IWDG(0) = 0x5555; IWDG(4) = 3; IWDG(8) = 1000;
    for (uint32_t i = 0; IWDG(0x0C) && i < 400000; i++) {}
    IWDG(0) = 0xAAAA;
}
void watchdog_feed(void) { IWDG(0) = 0xAAAA; }
uint32_t now_ms(void) { return g_ms; }
void delay_ms(uint32_t ms) { for (uint32_t t = g_ms; g_ms - t <= ms;) if (g_ms != t) watchdog_feed(); }

static void pin_mode(volatile uint32_t *moder, int pin, uint32_t m) { *moder = (*moder & ~(3u << 2 * pin)) | m << 2 * pin; }
static void i2c_setup(void) {
    I2C(0) = 0x8000; I2C(0) = 0;
    I2C(4) = 48; I2C(0x1C) = 240; I2C(0x20) = 49; I2C(0) = 1;   /* 100 kHz from 48 MHz */
}
void board_init(bool clock_ok) {
    RCC(0x30) |= 3; RCC(0x40) |= 1u << 3 | 1u << 21 | 1u << 25; (void)RCC(0x40);
    /* PA0/PA1 motor on TIM5 (AF2), PA3 load cell ready, PA4 IMU int, PA6 distance sensor XSHUT */
    TIM5(0x28) = 0; TIM5(0x2C) = PWM_TOP - 1; TIM5(0x34) = 0; TIM5(0x38) = 0;
    TIM5(0x18) = 0x6868; TIM5(0x20) = 0x11; TIM5(0x14) = 1; TIM5(0) = 0x81;
    PA(AFRL) = (PA(AFRL) & ~0xFFu) | 0x22; pin_mode(&PA(MODER), 0, 2); pin_mode(&PA(MODER), 1, 2);
    PA(BSRR) = 1u << 22; pin_mode(&PA(MODER), 6, 1);
    PA(OTYPER) |= 1u << 6;                                   /* open drain: the board has a pull-up */
    /* PB0/PB1 LEDs, PB12/PB13 limits (external pull-ups), PB6/PB7 I2C (AF4), PB8/PB9 CAN (AF8) */
    pin_mode(&PB(MODER), 0, 1); pin_mode(&PB(MODER), 1, 1);
    PB(PUPDR) = (PB(PUPDR) & ~(0xFu << 24)) | 5u << 24;      /* pull up: an open input reads as "hit" */
    PB(OTYPER) |= 3u << 6;
    PB(AFRL) = (PB(AFRL) & ~0xFF000000u) | 0x44000000u; PB(AFRH) = (PB(AFRH) & ~0xFFu) | 0x88;
    for (int p = 6; p < 10; p++) pin_mode(&PB(MODER), p, 2);
    i2c_setup();
    if (clock_ok) {                                          /* CAN needs crystal accuracy */
        CAN(0) = 1; for (uint32_t i = 0; !(CAN(4) & 1) && i < 400000; i++) {}
        CAN(0) = 1u << 6 | 1;                                /* recover from bus-off automatically */
        CAN(0x1C) = 1u << 24 | 1u << 20 | 12u << 16 | 5;     /* 48 MHz / 6 / 16 tq = 500 kbit/s, sample 87.5 % */
        CAN(0x200) |= 1; CAN(0x21C) &= ~1u; CAN(0x204) &= ~1u; CAN(0x20C) |= 1; CAN(0x214) &= ~1u;
        CAN(0x240) = 0x120u << 21; CAN(0x244) = 0x7FEu << 21 | 6; CAN(0x21C) |= 1; CAN(0x200) &= ~1u;
        CAN(0) = 1u << 6;
    }
    STK(4) = (clock_ok ? 48000u : 16000u) - 1; STK(8) = 0; STK(0) = 7;
}
/* IN1/IN2 drive-brake PWM: one input stays high, the other is low for the drive part of each period */
void motor_write(outmode_t out, int16_t duty) {
    uint32_t a = 0, b = 0;
    if (out == OUT_BRAKE) a = b = PWM_TOP;
    else if (out == OUT_DRIVE) {
        uint32_t on = PWM_TOP * (uint32_t)(duty < 0 ? -duty : duty) / 1000u;
        a = b = PWM_TOP; if (duty > 0) b -= on; else a -= on;
    }
    TIM5(0x34) = a; TIM5(0x38) = b;
}
void motor_force_off(void) {                                 /* fault path: pins become plain outputs, low */
    RCC(0x30) |= 1; PA(BSRR) = 3u << 16; pin_mode(&PA(MODER), 0, 1); pin_mode(&PA(MODER), 1, 1);
}
bool limit_hit(int i) { return PB(IDR) >> (12 + i) & 1; }
void leds(bool g, bool r) { PB(BSRR) = (g ? 1u : 1u << 16) | (r ? 2u : 2u << 16); }
void tof_enable(bool on) { PA(BSRR) = on ? 1u << 6 : 1u << 22; }

bool can_send(uint16_t id, const uint8_t *d, int n) {
    uint32_t tsr = CAN(8); int m = tsr >> 26 & 1 ? 0 : tsr >> 27 & 1 ? 1 : tsr >> 28 & 1 ? 2 : -1;
    if (m < 0) return false;
    uint32_t w[2] = {0, 0}; for (int i = 0; i < n; i++) w[i / 4] |= (uint32_t)d[i] << 8 * (i % 4);
    uint32_t b = 0x180u + 0x10u * m;
    CAN(b + 4) = n; CAN(b + 8) = w[0]; CAN(b + 12) = w[1]; CAN(b) = (uint32_t)id << 21 | 1;
    return true;
}
bool can_recv(uint16_t *id, uint8_t *d, int *n) {
    if (!(CAN(0x0C) & 3)) return false;
    *id = CAN(0x1B0) >> 21; *n = CAN(0x1B4) & 15; if (*n > 8) *n = 8;
    uint32_t w[2] = {CAN(0x1B8), CAN(0x1BC)}; for (int i = 0; i < 8; i++) d[i] = (uint8_t)(w[i / 4] >> 8 * (i % 4));
    CAN(0x0C) = 1u << 5;
    for (int i = 0; CAN(0x0C) >> 5 & 1 && i < 1000; i++) {}
    return true;
}

/* ---- I2C1, polled, every wait bounded ---- */
static bool wait1(uint32_t bit) {
    for (uint32_t t = g_ms; g_ms - t < 5;) {
        uint32_t s = I2C(0x14); if (s & 0x0700) return false;     /* bus error, lost arbitration, no ACK */
        if (s & bit) return true;
    }
    return false;
}
static bool fail(void) {                                     /* free a stuck bus: 9 clocks and a STOP by hand */
    I2C(0) |= 1u << 9; I2C(0x14) = 0;
    for (uint32_t t = g_ms; g_ms - t < 2 && I2C(0x18) & 2;) {}
    if (I2C(0x18) & 2) {
        PB(BSRR) = 3u << 6; pin_mode(&PB(MODER), 6, 1); pin_mode(&PB(MODER), 7, 1);
        #define HALF for (volatile int k = 0; k < 60; k++) {}
        for (int i = 0; i < 9; i++) { PB(BSRR) = 1u << 22; HALF PB(BSRR) = 1u << 6; HALF }
        PB(BSRR) = 1u << 22; HALF PB(BSRR) = 1u << 23; HALF PB(BSRR) = 1u << 6; HALF PB(BSRR) = 1u << 7; HALF
        pin_mode(&PB(MODER), 6, 2); pin_mode(&PB(MODER), 7, 2); i2c_setup();
    }
    return false;
}
static bool start(uint8_t a) {
    I2C(0x14) = 0; I2C(0) |= 1u << 8; if (!wait1(1)) return false;
    I2C(0x10) = a; return wait1(2);
}
static bool idle(void) { for (uint32_t t = g_ms; I2C(0x18) & 2;) if (g_ms - t > 2) return false; return true; }
bool i2c_write(uint8_t addr, const uint8_t *buf, int n) {
    if (!idle()) return fail();
    if (!start(addr << 1)) return fail();
    (void)I2C(0x18);
    for (int i = 0; i < n; i++) { if (!wait1(0x80)) return fail(); I2C(0x10) = buf[i]; }
    if (n && !wait1(4)) return fail();
    I2C(0) |= 1u << 9; return true;
}
bool i2c_read(uint8_t addr, uint8_t reg, uint8_t *b, int n) {
    if (n < 1 || !idle()) return n < 1 ? false : fail();
    if (!start(addr << 1)) return fail();
    (void)I2C(0x18); I2C(0x10) = reg; if (!wait1(4)) return fail();
    I2C(0) = (I2C(0) & ~(1u << 11)) | 1u << 10 | (n == 2 ? 1u << 11 : 0);   /* ACK, POS */
    if (!start(addr << 1 | 1)) return fail();
    uint32_t p = irq_off();
    if (n == 1) {
        I2C(0) &= ~(1u << 10); (void)I2C(0x18); I2C(0) |= 1u << 9; irq_restore(p);
        if (!wait1(0x40)) return fail();
        b[0] = I2C(0x10); return true;
    }
    (void)I2C(0x18); if (n == 2) I2C(0) &= ~(1u << 10); irq_restore(p);
    int i = 0;
    for (; n - i > 3; i++) { if (!wait1(0x40)) return fail(); b[i] = I2C(0x10); }
    if (n - i == 3) { if (!wait1(4)) return fail(); I2C(0) &= ~(1u << 10); b[i++] = I2C(0x10); }
    if (!wait1(4)) return fail();
    p = irq_off(); I2C(0) |= 1u << 9; b[i++] = I2C(0x10); irq_restore(p); b[i] = I2C(0x10);
    I2C(0) &= ~(1u << 11); return true;
}
