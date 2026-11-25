from state import *
from robot import Robot
from time import sleep
from machine import Pin


def main(debug=False):
    robot = Robot(initial_heading=0)

    robot.brake()
    time.sleep(2)
    robot.pickup()
    time.sleep(2)
    robot.follow_line_for(500)
    time.sleep(0.5)
    robot.putdown()
    time.sleep(2)
    robot.reverse_for(1000)
    time.sleep(1)
    robot.brake()

if __name__ == "__main__":
    main()
