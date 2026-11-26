from machine import I2C, Pin, ADC
from utime import sleep, sleep_ms

from libs.VL53L0X.VL53L0X import VL53L0X

HALL_PIN = 26

VREF = 3.3
THRESHOLD_ON = 0.2
THRESHOLD_OFF = 0.2

SAMPLES = 9
SAMPLE_DELAY_MS = 3
LOOP_DELAY_MS = 10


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



class HallSensor:
    def __init__(
        self,
        pin=HALL_PIN,
        *,
        vref=VREF,
        threshold_on=THRESHOLD_ON,
        threshold_off=THRESHOLD_OFF,
        samples=SAMPLES,
        sample_delay_ms=SAMPLE_DELAY_MS,
    ):
        self.adc = ADC(Pin(pin))
        self.vref = vref
        self.on_counts = int(threshold_on / vref * 65535)
        self.off_counts = int(threshold_off / vref * 65535)
        self.samples = samples
        self.sample_delay_ms = sample_delay_ms
        self.baseline = None
        self.state = 0

    def read_filtered(self):
        values = []
        for _ in range(self.samples):
            values.append(self.adc.read_u16())
            sleep_ms(self.sample_delay_ms)

        values.sort()
        return values[len(values) // 2]

    def calibrate(self):
        print("Remove magnets from sensor.")
        sleep_ms(2000)

        readings = [self.read_filtered() for _ in range(30)]
        self.baseline = sum(readings) / len(readings)
        self.state = 0

        print("Baseline ADC:", self.baseline)
        print("Calibration complete.")
        return self.baseline

    def _classify(self, delta):
        if self.state == 1 and delta > self.off_counts:
            return 1
        if self.state == -1 and delta < -self.off_counts:
            return -1
        if delta > self.on_counts:
            return 1
        if delta < -self.on_counts:
            return -1
        return 0

    def read(self):
        if self.baseline is None:
            raise RuntimeError("calibrate() must be called before read()")

        raw = self.read_filtered()
        delta = raw - self.baseline
        self.state = self._classify(delta)
        return self.state
