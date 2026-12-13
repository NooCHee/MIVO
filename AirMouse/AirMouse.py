
import struct
import time
import json
from machine import I2C, Pin
from hid_services import Mouse

MPU_ADDR = 0x68
CALIBRATION_FILE = "calibration.json"

# Hardware setup
i2c = I2C(0, scl=Pin(7), sda=Pin(6), freq=100000)
i2c.writeto_mem(MPU_ADDR, 0x6B, b"\x00")

touch = Pin(4, Pin.IN)

# Load saved calibration
def load_calibration():
    try:
        with open(CALIBRATION_FILE, "r") as file:
            data = json.load(file)
            print("Saved calibration loaded!")
            return data["base_x"], data["base_y"]
    except:
        return None

# Calibrate and save baseline
def calibrate():
    print("Hold still. Calibrating for 1.5 seconds...")
    time.sleep(1.5)

    samples = 30
    sum_x = 0
    sum_y = 0

    for _ in range(samples):
        data = i2c.readfrom_mem(MPU_ADDR, 0x3B, 6)
        ax, ay, _ = struct.unpack(">hhh", data)
        sum_x += ax
        sum_y += ay
        time.sleep_ms(20)

    base_x = sum_x / samples
    base_y = sum_y / samples

    try:
        with open(CALIBRATION_FILE, "w") as file:
            json.dump({"base_x": base_x, "base_y": base_y}, file)
        print("Calibration saved!")
    except:
        print("Could not save calibration.")

    return base_x, base_y


# Bluetooth Mouse
mouse = Mouse("AAC AirMouse")
mouse.start()

base = load_calibration()

mouse.start_advertising()
print("Waiting for laptop connection...")

while not mouse.is_connected():
    time.sleep(0.2)

print("Laptop connected!")

if base is None:
    base_x, base_y = calibrate()
else:
    base_x, base_y = base
    print("Using saved calibration!")

# Cursor tuning
DEADZONE = 90
SENSITIVITY = 1750
MAX_STEP = 12

smooth_x = 0.0
smooth_y = 0.0
ALPHA = 0.25

# Touch and scrolling
last_touch = 0
touch_start_ms = None
scroll_mode = False

HOLD_MS = 350
SCROLL_THRESHOLD = 500
SCROLL_INTERVAL = 100
last_scroll_ms = 0

while True:

    if not mouse.is_connected():
        if not mouse.is_advertising():
            mouse.start_advertising()

        mouse.set_axes(0, 0)
        mouse.set_wheel(0)
        mouse.notify_hid_report()
        time.sleep(0.2)
        continue

    data = i2c.readfrom_mem(MPU_ADDR, 0x3B, 6)
    ax, ay, _ = struct.unpack(">hhh", data)

    diff_x = ax - base_x
    diff_y = ay - base_y

    if abs(diff_x) < DEADZONE:
        diff_x = 0
    else:
        diff_x -= DEADZONE if diff_x > 0 else -DEADZONE

    if abs(diff_y) < DEADZONE:
        diff_y = 0
    else:
        diff_y -= DEADZONE if diff_y > 0 else -DEADZONE

    smooth_x = ALPHA * diff_x + (1 - ALPHA) * smooth_x
    smooth_y = ALPHA * diff_y + (1 - ALPHA) * smooth_y

    dx = int(smooth_x / SENSITIVITY)
    dy = int(smooth_y / SENSITIVITY)

    dx = max(-MAX_STEP, min(MAX_STEP, dx))
    dy = max(-MAX_STEP, min(MAX_STEP, dy))

    t_val = touch.value()
    now = time.ticks_ms()

    if t_val == 1 and last_touch == 0:
        touch_start_ms = now
        scroll_mode = False

    if t_val == 1 and touch_start_ms is not None:
        if time.ticks_diff(now, touch_start_ms) >= HOLD_MS:
            scroll_mode = True

    if scroll_mode and t_val == 1:
        mouse.set_axes(0, 0)

        if abs(smooth_y) > SCROLL_THRESHOLD:
            if time.ticks_diff(now, last_scroll_ms) >= SCROLL_INTERVAL:
                wheel = -1 if smooth_y > 0 else 1
                mouse.set_wheel(wheel)
                last_scroll_ms = now
            else:
                mouse.set_wheel(0)
        else:
            mouse.set_wheel(0)

    else:
        mouse.set_axes(dx, dy)
        mouse.set_wheel(0)

    if t_val == 0 and last_touch == 1:

        if touch_start_ms is not None and not scroll_mode:
            mouse.set_buttons(1)
            mouse.notify_hid_report()
            time.sleep_ms(60)
            mouse.set_buttons(0)

        touch_start_ms = None
        scroll_mode = False

    last_touch = t_val

    mouse.notify_hid_report()
    time.sleep_ms(20)
