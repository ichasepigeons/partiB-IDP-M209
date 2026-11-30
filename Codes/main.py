from robot import Robot
import time
import machine
from machine import Pin

BUTTON_PIN = 11
DEBOUNCE_MS = 50

robot = Robot(initial_heading=0)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)  # Button to GND: pressed = 0


def wait_for_release():
    while button.value() == 0:
        time.sleep_ms(10)
    time.sleep_ms(DEBOUNCE_MS)


def wait_for_press():
    wait_for_release() 
    while button.value() == 1:
        time.sleep_ms(10)
    time.sleep_ms(DEBOUNCE_MS)


def reset_irq(pin):
    robot.brake()
    robot.leds.all_off()
    print("stopped")
    time.sleep_ms(2000)
    machine.reset() 


def main():
    robot.brake()
    try:
        robot.full_sequence(side=1)
    finally:
        robot.brake()
        robot.leds.all_off()


if __name__ == "__main__":
    print("press to start")
    wait_for_press()
    wait_for_release() 
    button.irq(trigger=Pin.IRQ_FALLING, handler=reset_irq)

    main()

    while True: 
        time.sleep_ms(100)
