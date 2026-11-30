from time import sleep
from led import LEDController


def test_led():
    # Copy Codes/led.py alongside this script on the Pico.
    leds = LEDController()
    try:
        for color, turn_on, turn_off in (
            ("red GP22", leds.red_on, leds.red_off),
            ("yellow GP26", leds.yellow_on, leds.yellow_off),
            ("green GP27", leds.green_on, leds.green_off),
        ):
            turn_on()
            print(color, leds.status())
            sleep(1)
            turn_off()

        leds.blink_yellow()
        print("Yellow flashing at 1 Hz", leds.status())
        sleep(3)
    finally:
        leds.all_off()


if __name__ == "__main__":
    test_led()
