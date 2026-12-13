
import time
from machine import Pin
from hid_services import Mouse

touch = Pin(4, Pin.IN)

mouse = Mouse("AAC AirMouse")
mouse.start()
mouse.start_advertising()

print("Waiting for laptop...")

while not mouse.is_connected():
    time.sleep(0.2)

print("Connected! Touch sensor to click.")

previous_state = 0

while True:
    current_state = touch.value()

    if current_state == 1 and previous_state == 0:
        mouse.set_buttons(b1=1)
        mouse.notify_hid_report()
        time.sleep(0.1)

        mouse.set_buttons(b1=0)
        mouse.notify_hid_report()

        print("Left click!")

    previous_state = current_state
    time.sleep(0.03)
