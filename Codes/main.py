from machine import Pin
from motor import Motor
from state import lineTest
from time import sleep

LT1 = 12
LT2 = 13
LT3 = 18
LT4 = 19

CRASHER1 = 22
CRASHER2 = 26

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
        mid_left = Pin(LT1, Pin.IN, Pin.PULL_UP)
        mid_right = Pin(LT2, Pin.IN, Pin.PULL_UP)
        edge_left = Pin(LT3, Pin.IN, Pin.PULL_UP)
        edge_right = Pin(LT4, Pin.IN, Pin.PULL_UP)

        if debug:
            print({
                "state": "INIT", "startup_delay_s": 5,
                "mid_left_gpio": LT1, "mid_right_gpio": LT2,
                "edge_left_gpio": LT3, "edge_right_gpio": LT4,
            })
        sleep(5)
        stop_reason = "line test interrupted"
        lineTest(motor1, motor2, mid_left, mid_right, edge_left, edge_right, debug=debug)
        stop_reason = "line test completed"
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
