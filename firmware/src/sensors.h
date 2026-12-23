#ifndef SENSORS_H
#define SENSORS_H
#include <stdint.h>
#include <stdbool.h>
typedef struct {
    bool force_ok, range_ok, temp_ok, imu_ok, mem_ok, imu_nocfg;
    int32_t force_raw; uint8_t force_seq;        /* signed 24-bit counts, gain 128, not calibrated in newtons */
    uint16_t range_mm; uint8_t range_status;     /* status 11 = valid range */
    int16_t temp_cc;                             /* board temperature, 0.01 C */
    int16_t acc[3], gyr[3];                      /* +-4 g and +-2000 dps full scale */
    uint8_t serial[16], tool_addr;               /* tool_addr 0 = none found at 0x51..0x57 */
} sensors_t;
void sensors_init(sensors_t *s);
void sensors_poll(sensors_t *s);                 /* call often; reads whatever is due and retries lost sensors */
extern const uint8_t bmi270_config_file[]; extern const uint32_t bmi270_config_len;   /* length 0 = not supplied */
#endif
