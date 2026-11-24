from machine import I2C, Pin
from utime import sleep

from libs.VL53L0X.VL53L0X import VL53L0X


class DistanceSensor:
    def __init__(self, sda_pin, scl_pin, address=0x29, *, bus_id=0, debug=False):
        freq_hz = 100000
        i2c = I2C(
            bus_id,
            sda=Pin(sda_pin),
            scl=Pin(scl_pin),
            freq=freq_hz,
        )

        sleep(0.1)
        devices = i2c.scan()
        detected = address in devices
        if debug:
            print({
                "state": "distance_sensor_scan", "bus_id": bus_id,
                "sda_gpio": sda_pin, "scl_gpio": scl_pin, "freq_hz": freq_hz,
                "expected_address": hex(address),
                "detected_addresses": [hex(device) for device in devices],
                "detected": detected,
            })
        if not detected:
            raise RuntimeError(
                f"VL53L0X not found at address {hex(address)} on I2C{bus_id}. "
                f"Check SDA=GP{sda_pin}, SCL=GP{scl_pin}, sensor power, and common GND."
            )

        self.sensor = VL53L0X(i2c, address=address)
        for period_type, period_pclks in zip(self.sensor.vcsel_period_type, (18, 14)):
            calibrated = self.sensor.set_Vcsel_pulse_period(period_type, period_pclks)
            if debug:
                print({
                    "state": "distance_sensor_calibration", "period_type": period_type,
                    "requested_period_pclks": period_pclks, "calibrated": calibrated,
                    "interrupt_status_raw": self.sensor.last_calibration_status,
                })
            if not calibrated:
                raise RuntimeError(f"VL53L0X {period_type} calibration failed")

    def start(self):
        self.sensor.start()

    def read(self):
        return self.sensor.read()

    def stop(self):
        self.sensor.stop()
