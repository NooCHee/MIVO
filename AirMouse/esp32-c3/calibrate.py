
from machine import Pin, I2C
import time
import struct

i2c = I2C(0, scl=Pin(7), sda=Pin(6), freq=100000)

i2c.writeto_mem(0x68, 0x6B, b'\x00')

print("MPU6050 calibration test")
print("Move the sensor gently and observe the readings.")

while True:
    data = i2c.readfrom_mem(0x68, 0x3B, 6)
    ax, ay, az = struct.unpack(">hhh", data)

    print("X:", ax, "Y:", ay, "Z:", az)

    time.sleep(0.3)
