
import time
from hid_services import Mouse

print("Starting mouse test...")

mouse = Mouse("AAC AirMouse")
mouse.start()
mouse.start_advertising()

print("Waiting for laptop...")

while not mouse.is_connected():
    time.sleep(1)

print("Connected! Testing movement...")

# Move right
mouse.set_axes(25, 0)
mouse.notify_hid_report()
time.sleep(0.3)

# Reset movement
mouse.set_axes(0, 0)
mouse.notify_hid_report()
time.sleep(0.3)

# Move down
mouse.set_axes(0, 25)
mouse.notify_hid_report()
time.sleep(0.3)

# Reset movement
mouse.set_axes(0, 0)
mouse.notify_hid_report()

print("Movement test completed!")

while True:
    time.sleep(1)
