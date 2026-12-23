#!/bin/bash
# builds build/toolhead.elf/.bin/.hex with the ARM compiler that comes with the Arduino IDE (or one in GCC_DIR)
set -e; cd "$(dirname "$0")"; mkdir -p build
G="${GCC_DIR:-$LOCALAPPDATA/Arduino15/packages/arduino/tools/arm-none-eabi-gcc/7-2017q4/bin}"; P="$G/arm-none-eabi-"
IMU=src/bmi270_none.c; [ -f vendor/bmi270_config.c ] && IMU=vendor/bmi270_config.c
"${P}gcc" -mcpu=cortex-m4 -mthumb -Os -g -std=gnu11 -Wall -Wextra -Werror -ffreestanding -ffunction-sections -fdata-sections -Isrc \
  -nostartfiles -specs=nano.specs -Wl,--gc-sections -Wl,-Map=build/toolhead.map -T link.ld \
  src/startup.c src/main.c src/board.c src/safety.c src/protocol.c src/sensors.c $IMU -o build/toolhead.elf
"${P}objcopy" -O binary build/toolhead.elf build/toolhead.bin
"${P}objcopy" -O ihex build/toolhead.elf build/toolhead.hex
"${P}size" build/toolhead.elf; echo "IMU config: $IMU"
