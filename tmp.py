from machine import Pin, PWM
from math import pi, sin
from utime import sleep_ms

def test_led():
    led_pins = (27, 26, 22)
    leds = [PWM(Pin(led_pin), freq=1000) for led_pin in led_pins]

    breathing_period_ms = 2000
    update_interval_ms = 20
    steps = breathing_period_ms // update_interval_ms
    blink_duration_ms = 100

    while True:
        # All three LEDs breathe together over one 2-second cycle
        for step in range(steps):
            phase = 2 * pi * step / steps
            brightness = (sin(phase - pi / 2) + 1) / 2
            for led in leds:
                led.duty_u16(int(brightness * 65535))
            sleep_ms(update_interval_ms)

        # Then blink each LED once, one after another
        for led in leds:
            led.duty_u16(0)
        for led in leds:
            led.duty_u16(65535)
            sleep_ms(blink_duration_ms)
            led.duty_u16(0)
            sleep_ms(blink_duration_ms)

if __name__ == "__main__":
    test_led()
