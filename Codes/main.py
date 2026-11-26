from state import *
from robot import Robot
import time
from machine import Pin


def main(debug=False):
    robot = Robot(initial_heading=0)
    robot.brake()
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 10000:
        robot._follow_line_step(60, 50)
    robot.brake()


if __name__ == "__main__":
    main()
