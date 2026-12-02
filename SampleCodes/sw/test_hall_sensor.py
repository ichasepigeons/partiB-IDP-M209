from machine import ADC, Pin, Timer
from time import sleep_ms

# Example only. Verify ADC pin on PicoBot.
SENSOR_PIN = 26

VREF = 3.3
THRESHOLD_ON = 0.2
THRESHOLD_OFF = 0.2

SAMPLES = 9
SAMPLE_DELAY_MS = 3
LOOP_DELAY_MS = 10

LED_PINS = {
    "POSITIVE": 28,
    "NEGATIVE": 27,
    "NO_MAGNET": 22,
}
BLINK_FREQ_HZ = 2


# Calibrate with no magnet, then read() returns (raw ADC, change, state).
# The state is a string: POSITIVE, NEGATIVE or NO_MAGNET.
class HallSensor:
    def __init__(
        self,
        pin=SENSOR_PIN,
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
        self.state = "NO_MAGNET"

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
        self.state = "NO_MAGNET"

        print("Baseline ADC:", self.baseline)
        print("Calibration complete.")
        return self.baseline

    def _classify(self, delta):
        if self.state == "POSITIVE" and delta > self.off_counts:
            return "POSITIVE"
        if self.state == "NEGATIVE" and delta < -self.off_counts:
            return "NEGATIVE"
        if delta > self.on_counts:
            return "POSITIVE"
        if delta < -self.on_counts:
            return "NEGATIVE"
        return "NO_MAGNET"

    def read(self):
        if self.baseline is None:
            raise RuntimeError("calibrate() must be called before read()")

        raw = self.read_filtered()
        delta = raw - self.baseline
        self.state = self._classify(delta)
        return raw, delta, self.state


def main():
    sensor = HallSensor()
    sensor.calibrate()

    leds = {state: Pin(pin, Pin.OUT) for state, pin in LED_PINS.items()}
    previous_state = sensor.state

    def blink_active_led(timer):
        active_led = leds[sensor.state]
        for led in leds.values():
            if led is not active_led:
                led.value(0)
        active_led.value(not active_led.value())

    blink_timer = Timer()
    blink_timer.init(
        freq=BLINK_FREQ_HZ,
        mode=Timer.PERIODIC,
        callback=blink_active_led,
    )

    try:
        while True:
            raw, delta, state = sensor.read()
            voltage = raw / 65535 * sensor.vref
            delta_voltage = delta / 65535 * sensor.vref

            if state != previous_state:
                print("STATE CHANGED:", state)
                previous_state = state

            print(
                "Voltage:", round(voltage, 3),
                "Delta:", round(delta_voltage, 3),
                "State:", state,
            )
            sleep_ms(LOOP_DELAY_MS)
    finally:
        blink_timer.deinit()
        for led in leds.values():
            led.value(0)


if __name__ == "__main__":
    main()
