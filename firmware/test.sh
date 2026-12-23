#!/bin/bash
# PC tests; HOST_GCC_DIR may point to any gcc for Windows
set -e; cd "$(dirname "$0")"; mkdir -p build
D="${HOST_GCC_DIR:-/c/Program Files/Webots/msys64/mingw64/bin}"; export PATH="$D:$PATH"
IMU=src/bmi270_none.c; [ -f vendor/bmi270_config.c ] && IMU=vendor/bmi270_config.c
gcc -O2 -std=gnu11 -Wall -Wextra -Isrc test/test.c src/safety.c src/protocol.c src/sensors.c $IMU -o build/test.exe
build/test.exe | tee build/test.txt; [ "${PIPESTATUS[0]}" = 0 ]
python - <<'P'
import sys; sys.path.insert(0, "tools"); sys.dont_write_bytecode = True
import toolhead as t
v = [l for l in open("build/test.txt") if l.startswith("VEC")][0].split()[1:]
got = ["%02X" % t.motor(-1000, 7)[3], "%02X" % t.control(t.ARM, 1)[3]]
print("Python and C checksums match" if v == got else f"MISMATCH {v} {got}"); sys.exit(v != got)
P
