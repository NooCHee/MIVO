# MAX30102 + ESP32-S3 / MicroPython
# Educational prototype, not a validated clinical pulse oximeter.
from machine import Pin, SoftI2C
from time import sleep_ms, ticks_ms, ticks_diff
from math import sqrt

ADDRESS = 0x57
RATE = 25
FIRST_WINDOW = RATE * 6
WINDOW = RATE * 10
UPDATE = RATE // 2
SETTLING = RATE // 2

# Demonstration limits for an adult at rest, not clinical alarm settings.
LOW_BPM = 60
HIGH_BPM = 110
LOW_SPO2 = 90  # Demonstration only, not a clinical alarm limit.
ALERT_CONFIRM = 4
i2c = None


def write(register, value):
    i2c.writeto_mem(ADDRESS, register, bytes([value]))


def read(register):
    return i2c.readfrom_mem(ADDRESS, register, 1)[0]


def start_sensor():
    global i2c
    i2c = SoftI2C(sda=Pin(8), scl=Pin(9), freq=50000)
    sleep_ms(500)
    if ADDRESS not in i2c.scan() or read(0xFF) != 0x15:
        raise OSError("MAX30102 not found")
    write(0x09, 0x80)  # Stop acquisition during setup.
    sleep_ms(100)
    write(0x02, 0)
    write(0x03, 0)
    write(0x04, 0)
    write(0x05, 0)
    write(0x06, 0)
    write(0x08, 0x40)  # 4 samples averaged per FIFO output.
    write(0x0A, 0x27)  # 100 Hz, 18 bits, 4096 nA range.
    write(0x0C, 0x24)  # Red LED.
    write(0x0D, 0x24)  # Infrared LED.
    write(0x09, 0x03)  # Red + infrared acquisition.
    if read(0x08) != 0x40 or read(0x0A) != 0x27:
        raise OSError("Sensor configuration failed")


def sample():
    data = i2c.readfrom_mem(ADDRESS, 0x07, 6)
    red = int.from_bytes(data[:3], "big") & 0x3FFFF
    ir = int.from_bytes(data[3:], "big") & 0x3FFFF
    return red, ir


def ac_signal(values):
    # Suppress high-frequency noise and slow changes in finger pressure.
    smooth = [(values[i-1] + values[i] + values[i+1]) / 3
              for i in range(1, len(values)-1)]
    half = RATE
    total = sum(smooth[:2*half+1])
    result = []
    for i in range(half, len(smooth)-half):
        result.append(smooth[i] - total / (2*half+1))
        if i + half + 1 < len(smooth):
            total += smooth[i+half+1] - smooth[i-half]
    mean = sum(result) / len(result)
    return [x-mean for x in result]


def correlation(a, b):
    ab = aa = bb = 0.0
    for x, y in zip(a, b):
        ab += x*y
        aa += x*x
        bb += y*y
    if aa == 0 or bb == 0:
        return 0.0
    return ab/sqrt(aa*bb)


def estimate(red, ir):
    dc_r = sum(red)/len(red)
    dc_i = sum(ir)/len(ir)

    if (min(ir) < 20000 or min(red) < 10000 or
            max(ir) >= 250000 or max(red) >= 250000):
        return None, None
    if (max(ir)-min(ir) > 0.08*dc_i or
            max(red)-min(red) > 0.08*dc_r):
        return None, None

    r = ac_signal(red)
    v = ac_signal(ir)
    rms_r = sqrt(sum(x*x for x in r)/len(r))
    rms_i = sqrt(sum(x*x for x in v)/len(v))

    if rms_r < max(8, dc_r*0.00008) or rms_i < max(8, dc_i*0.00008):
        return None, None
    if correlation(r, v) < 0.65:
        return None, None

    # Find a matching repetition period in the two PPG channels.
    scores = []
    for lag in range(7, 52):
        cr = correlation(r[:-lag], r[lag:])
        ci = correlation(v[:-lag], v[lag:])
        scores.append(min(cr, ci))
    peaks = [j for j in range(1, len(scores)-1)
             if scores[j] > scores[j-1] and scores[j] >= scores[j+1]]
    if not peaks:
        return None, None
    best = max(scores[j] for j in peaks)
    if best < 0.60:
        return None, None
    j = min(j for j in peaks if scores[j] >= max(0.60, best*0.88))

    # Interpolate the correlation peak for finer timing.
    y1, y2, y3 = scores[j-1], scores[j], scores[j+1]
    denom = y1-2*y2+y3
    offset = 0.5*(y1-y3)/denom if denom else 0
    bpm = round(60*RATE/(j+7+offset))

    # Generic empirical ratio-of-ratios curve. Module-specific
    # calibration is needed for accurate SpO2.
    ratio = (rms_r/dc_r)/(rms_i/dc_i)
    oxygen = -45.060*ratio*ratio + 30.354*ratio + 94.845
    spo2 = round(oxygen, 1) if 0.4 <= ratio <= 1.15 and 70 <= oxygen <= 100 else None
    return bpm, spo2


class AlertState:
    def __init__(self):
        self.reset()

    def reset(self):
        self.pending = ""
        self.count = 0
        self.active = ""

    def observe(self, bpm):
        if bpm is None:
            self.reset()
            return ""
        kind = "LOW" if bpm < LOW_BPM else ("HIGH" if bpm > HIGH_BPM else "")
        if not kind:
            self.reset()
            return ""
        if kind != self.pending:
            self.pending = kind
            self.count = 1
            self.active = ""
        else:
            self.count += 1
        if self.count >= ALERT_CONFIRM:
            self.active = kind
        return self.active


def monitor():
    red = []
    ir = []
    settling = 0
    since = 0
    state = ""
    last = ticks_ms()
    alert = AlertState()
    had_reading = False
    oxygen_count = 0

    def status(message):
        nonlocal state
        if state != message:
            print(message)
            state = message

    status("Place your finger")
    while True:
        if read(0x05):
            write(0x09, 0x80)
            write(0x04, 0)
            write(0x05, 0)
            write(0x06, 0)
            write(0x09, 0x03)
            red.clear()
            ir.clear()
            since = 0
            settling = 0
            alert.reset()
            oxygen_count = 0
            status("ALERT: SIGNAL LOST - keep still" if had_reading
                   else "Signal lost - keep still")
            had_reading = False
            last = ticks_ms()
        available = (read(0x04)-read(0x06)) & 31
        if not available:
            if ticks_diff(ticks_ms(), last) > 1500:
                raise OSError("No sensor data")
            sleep_ms(5)
            continue
        for _ in range(available):
            r, v = sample()
            last = ticks_ms()
            if v < 20000 or r < 10000 or v >= 250000 or r >= 250000:
                red.clear()
                ir.clear()
                since = 0
                settling = 0
                alert.reset()
                oxygen_count = 0
                if had_reading:
                    status("ALERT: SIGNAL LOST - place your finger")
                    had_reading = False
                elif state != "ALERT: SIGNAL LOST - place your finger":
                    status("Place your finger")
                continue

            if settling < SETTLING:
                settling += 1
                status("Measuring - keep still")
                continue

            if len(ir) == WINDOW:
                red.pop(0)
                ir.pop(0)
            red.append(r)
            ir.append(v)
            since += 1
            if len(ir) >= FIRST_WINDOW and since >= UPDATE:
                since = 0
                bpm, spo2 = estimate(red, ir)
                if bpm is None:
                    alert.reset()
                    oxygen_count = 0
                    status("ALERT: SIGNAL UNRELIABLE - keep still" if had_reading
                           else "Measuring - keep still")
                else:
                    had_reading = True
                    state = ""
                    print("Heart Rate:", bpm, "BPM",
                          "| SpO2 estimate:", str(spo2)+"%" if spo2 is not None else "Unavailable")
                    active = alert.observe(bpm)
                    if active:
                        print("ALERT:", active, "HEART RATE -", bpm, "BPM (demo)")
                    if spo2 is not None and spo2 < LOW_SPO2:
                        oxygen_count += 1
                        if oxygen_count >= ALERT_CONFIRM:
                            print("ALERT: LOW SpO2 -", spo2, "% (demo)")
                    else:
                        oxygen_count = 0
        sleep_ms(5)


def main():
    print("HEART MONITOR - CONTINUOUS MODE")
    try:
        while True:
            try:
                start_sensor()
                monitor()
            except OSError as error:
                print("Sensor connection error:", error)
                sleep_ms(1000)
    finally:
        try:
            if i2c is not None:
                write(0x09, 0x80)
        except OSError:
            pass


if __name__ == "__main__":
    main()
