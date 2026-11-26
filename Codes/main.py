from state import *
from robot import Robot
import time
from machine import Pin

BUTTON_PIN = 18
DEBOUNCE_MS = 50
robot = Robot(initial_heading=0)
last_press_ms = 0


def button_press_ready():
    global last_press_ms

    now = time.ticks_ms()
    if time.ticks_diff(now, last_press_ms) < DEBOUNCE_MS:
        return False
    last_press_ms = now
    return True


def main(pin):
    global robot
    if not button_press_ready():
        return

    button.irq(trigger=Pin.IRQ_RISING, handler=terminate)
    
    robot.follow_line_until_edge(1)
    robot.turn_right()
    robot.follow_line_for(500)
    robot.brake()


def terminate(pin):
    global robot
    if not button_press_ready():
        return

    button.irq(trigger=Pin.IRQ_RISING, handler=main)
    robot.brake()


if __name__ == "__main__":
    button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_DOWN)
    button.irq(trigger=Pin.IRQ_RISING, handler=main)

    while True:
        time.sleep(1)
