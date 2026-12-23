#include <stdint.h>
extern uint32_t _sidata, _sdata, _edata, _sbss, _ebss, _estack;
int main(void); void SysTick_Handler(void); void motor_force_off(void);
/* any CPU fault, clock failure or unexpected interrupt: motor pins low, then reset */
void Fault_Handler(void) {
    __asm volatile("cpsid i");
    motor_force_off();
    __asm volatile("dsb"); *(volatile uint32_t *)0xE000ED0C = 0x05FA0004; __asm volatile("dsb");
    for (;;) {}
}
__attribute__((noreturn)) void Reset_Handler(void) {
    uint32_t *s = &_sidata, *d = &_sdata; while (d < &_edata) *d++ = *s++;
    for (d = &_sbss; d < &_ebss;) *d++ = 0;
    *(volatile uint32_t *)0xE000ED08 = 0x08000000;
    main(); for (;;) {}
}
typedef void (*vec)(void);
__attribute__((section(".vectors"), used)) const vec vectors[16 + 102] = {
    (vec)&_estack, Reset_Handler, [2 ... 14] = Fault_Handler, SysTick_Handler, [16 ... 117] = Fault_Handler};
