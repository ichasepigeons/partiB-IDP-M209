from machine import I2C, Pin
from utime import sleep

from libs.VL53L0X.VL53L0X import VL53L0X


class DistanceSensor:
    def __init__(self, sda_pin, scl_pin, address=0x29):
        i2c = I2C(
            0,
            sda=Pin(sda_pin),
            scl=Pin(scl_pin),
            freq=100000,
        )

        sleep(0.1)
        if address not in i2c.scan():
            raise RuntimeError(
                "VL53L0X not found at address "
                f"{hex(address)}. Check SDA=GP{sda_pin}, "
                f"SCL=GP{scl_pin}, sensor power, and common GND."
            )

        self.sensor = VL53L0X(i2c, address=address)
        self.sensor.set_Vcsel_pulse_period(
            self.sensor.vcsel_period_type[0], 18
        )
        self.sensor.set_Vcsel_pulse_period(
            self.sensor.vcsel_period_type[1], 14
        )

    def start(self):
        self.sensor.start()

    def read(self):
        return self.sensor.read()

    def stop(self):
        self.sensor.stop()
