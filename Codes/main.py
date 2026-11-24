from time import sleep

from functions import make_trackers
from motor import Motor, Servo
from sensor import DistanceSensor
from state import grabTest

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
DISTANCE_I2C_ID = 1
DISTANCE_SDA = 10
DISTANCE_SCL = 11


def main(debug=False):
    motor1 = None
    motor2 = None
    stop_reason = "initialisation interrupted or failed"

    try:
        motor1 = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
        motor2 = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)
        servo_lift = Servo(SERVO1)
        servo_clamp = Servo(SERVO2)
        distance_sensor = DistanceSensor(
            DISTANCE_SDA, DISTANCE_SCL, bus_id=DISTANCE_I2C_ID, debug=debug,
        )

        mid_left, mid_right, edge_left, edge_right = make_trackers()
        stop_reason = "startup delay interrupted or failed"
        sleep(3)
        stop_reason = "grab test interrupted or failed"
        grabTest(
            motor1, motor2, mid_left, mid_right, edge_left, edge_right,
            servo_clamp, servo_lift, distance_sensor, debug=debug,
        )
        stop_reason = "grab test completed"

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
