"""Bench tool for the Smart Surgical Toolhead over CAN, 500 kbit/s. Needs: pip install python-can
  python toolhead.py monitor
  python toolhead.py run --duty 10 --seconds 1      (duty in percent, negative = other direction)
Options: --interface pcan --channel PCAN_USBBUS1  (any adapter python-can supports)"""
import argparse, struct, sys, time
MOTOR, CONTROL, STATUS, FORCE, RANGE, ACCEL, GYRO, INFO = 0x120, 0x121, 0x180, 0x181, 0x182, 0x183, 0x184, 0x185
DISARM, ARM, CLEAR = 1, 2, 3
FAULTS = ["command timeout", "both limits hit or unplugged", "ran longer than 10 s", "over temperature", "crystal failed"]
def crc8(can_id, data):
    c = 0xFF
    for b in bytes([can_id >> 8, can_id & 0xFF]) + bytes(data):
        c ^= b
        for _ in range(8): c = ((c << 1) ^ 0x1D) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c
def frame(can_id, body): return bytes(body) + bytes([crc8(can_id, body)])
def motor(permille, ctr): return frame(MOTOR, struct.pack("<hB", permille, ctr & 255))
def control(cmd, ctr): return frame(CONTROL, bytes([cmd, cmd ^ 255, ctr & 255]))
def decode(i, d):
    if i in (STATUS, FORCE, RANGE) and (len(d) != 8 or crc8(i, d[:7]) != d[7]): return "bad CRC"
    if i == STATUS:
        names = ["force", "range", "temp", "imu", "memory"]
        return dict(armed=bool(d[0] & 1), motor=("coast", "brake", "drive")[d[0] >> 4], limits=(d[2] & 1, d[2] >> 1 & 1), duty=struct.unpack_from("<h", d, 3)[0] / 10,
                    sensors=[n for k, n in enumerate(names) if d[5] >> k & 1], faults=[n for k, n in enumerate(FAULTS) if d[1] >> k & 1],
                    watchdog_reset=bool(d[5] & 32), imu_needs_config=bool(d[5] & 64))
    if i == FORCE: return dict(counts=struct.unpack_from("<i", d)[0], ok=bool(d[5]))
    if i == RANGE: return dict(mm=struct.unpack_from("<H", d)[0], valid=bool(d[3] and d[2] == 11), temp_c=struct.unpack_from("<h", d, 4)[0] / 100 if d[6] else None)
    if i == ACCEL: return dict(g=[round(v / 8192, 3) for v in struct.unpack("<3h", d)])
    if i == GYRO: return dict(dps=[round(v / 16.384, 1) for v in struct.unpack("<3h", d)])
    if i == INFO: return dict(version=d[0], tool_address=hex(d[1]), rejected=struct.unpack_from("<H", d, 2)[0], serial_end=bytes(d[4:]).hex())
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["monitor", "run"]); p.add_argument("--duty", type=float, default=10); p.add_argument("--seconds", type=float, default=1)
    p.add_argument("--interface", default="pcan"); p.add_argument("--channel", default="PCAN_USBBUS1"); a = p.parse_args()
    if not -100 <= a.duty <= 100: p.error("duty must be -100..100")
    import can
    with can.Bus(interface=a.interface, channel=a.channel, bitrate=500000) as bus:
        last, n = {}, 0
        def send(i, d): bus.send(can.Message(arbitration_id=i, data=d, is_extended_id=False))
        def listen(t):
            end = time.monotonic() + t
            while (left := end - time.monotonic()) > 0:
                m = bus.recv(left)
                if m and not m.is_extended_id and STATUS <= m.arbitration_id <= INFO: last[m.arbitration_id] = decode(m.arbitration_id, bytes(m.data))
        if a.action == "monitor":
            while True: listen(.5); print(*[last[k] for k in sorted(last)], sep="\n", end="\n\n")
        try:
            send(CONTROL, control(CLEAR, 1)); time.sleep(.02); send(CONTROL, control(ARM, 2)); t0 = time.monotonic()
            while time.monotonic() - t0 < a.seconds: n += 1; send(MOTOR, motor(round(a.duty * 10), n)); listen(.02)
            print(last.get(STATUS, "no answer from the board"))
        finally: send(CONTROL, control(DISARM, 3))
if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: sys.exit(0)
