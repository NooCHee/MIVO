
print("ESP32 is running i2c_scan.py!")

from machine import Pin, I2C

print("Starting I2C scan...")

i2c = I2C(0, scl=Pin(7), sda=Pin(6), freq=100000)

devices = i2c.scan()

print("Devices found:", devices)

for device in devices:
    print(hex(device))
