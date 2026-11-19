from functions import LT1, LT2, LT3, LT4, make_trackers
from motor import Motor
from state import lineTest
from time import sleep

MOTOR1_DIR = 0
MOTOR1_PWM = 1
MOTOR2_DIR = 3
MOTOR2_PWM = 2
MOTOR3_DIR = 4
MOTOR3_PWM = 5
MOTOR4_DIR = 7
MOTOR4_PWM = 6

SERVO1 = 15
SERVO2 = 13


def main(debug=False):
    motor1 = None
    motor2 = None
    stop_reason = "initialisation interrupted"

    try:
        motor1 = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
        motor2 = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)
        mid_left, mid_right, edge_left, edge_right = make_trackers()
        lineTest(motor1, motor2, mid_left, mid_right, edge_left, edge_right, debug=debug)
    finally:
        try:
            if motor1 is not None:
                motor1.off()
        finally:
            try:
                if motor2 is not None:
                    motor2.off()
            finally:
                if debug:
                    print({"state": "STOP", "reason": stop_reason})


if __name__ == "__main__":
    main()
