from state import *
from robot import Robot
import time
from machine import Pin


def main(debug=False):
    robot = Robot(initial_heading=0)
    robot.follow_line_until_edge(1)
    robot.turn_right()
    robot.follow_line_for(500)
    robot.brake()


if __name__ == "__main__":
    main()
