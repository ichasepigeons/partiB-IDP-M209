from state import *
from robot import Robot
from time import sleep
from machine import Pin


def main(debug=False):
    robot = Robot(initial_heading=0)
    robot.brake()
    robot.idle()
    while True:
        print(robot.hallSensor.read())

if __name__ == "__main__":
    main()
