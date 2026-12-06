# File for testing button, unused in final code

import time
from machine import Pin


BUTTON_PIN = 8
DEBOUNCE_MS = 50

last_press_ms = 0


def on_button_press():
    print("Button pressed")


def button_irq(pin):
    global last_press_ms

    now = time.ticks_ms()
    if time.ticks_diff(now, last_press_ms) < DEBOUNCE_MS:
        return
    last_press_ms = now

    on_button_press()


# The button connects VCC to the pin, so pull the pin low when released.
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)
button.irq(trigger=Pin.IRQ_RISING, handler=button_irq)


if __name__ == "__main__":
    print("hello")
    while True:
        print(button.value())
        time.sleep(1)
