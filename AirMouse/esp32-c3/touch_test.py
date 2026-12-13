
from machine import Pin
import time

touch = Pin(4, Pin.IN)

print("Touch sensor test started")

while True:
    print(touch.value())
    time.sleep(0.3)
