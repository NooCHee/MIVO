
import time
from hid_services import Mouse

print("Starting AAC AirMouse...")

mouse = Mouse("AAC AirMouse")

mouse.start()
print("BLE HID started")

mouse.start_advertising()
print("Waiting for Windows connection...")

while True:
    if mouse.is_connected():
        print("Laptop connected!")
    else:
        print("Waiting for connection...")

    time.sleep(5)
