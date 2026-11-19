from Codes.pid import follow_line
from Codes.state import lineTest
from machine import Pin, PWM
from motor import Motor
from time import sleep
from state import rotate_left, rotate_right

LT1 = 18
LT2 = 19
LT3 = 20
LT4 = 21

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

# GRAVITY_I2C_ID = 0
# GRAVITY_SDA = 8
# GRAVITY_SCL = 9
# GRAVITY_I2C_FREQ = 100000
# GRAVITY_ADDRESS = 0x29

def main():

    # ---------------------------INIT---------------------------
    # Motors
    motor1 = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
    motor2 = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)

    # Tracking sensor
    midLeft = Pin(12, Pin.IN, Pin.PULL_UP) # Think carefully whether you need pull up or pull down
    midRight = Pin(13, Pin.IN, Pin.PULL_UP)

    # Side sensor
    edgeLeft = Pin(18, Pin.IN, Pin.PULL_UP)
    edgeRight = Pin(19, Pin.IN, Pin.PULL_UP)

    print("HELLO WORLD")

    sleep(5)

    lineTest(motor1, motor2, midLeft, midRight, edgeLeft, edgeRight)

    motor1.off()
    motor2.off()


if __name__ == "__main__":
    main()
