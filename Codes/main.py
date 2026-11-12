from machine import Pin, PWM
from motor import Motor
from time import sleep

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
    input1_pin = 19  
    input2_pin = 18
    input1 = Pin(input1_pin, Pin.IN, Pin.PULL_UP) # Think carefully whether you need pull up or pull down
    input2 = Pin(input2_pin, Pin.IN, Pin.PULL_UP)

    accum_err = 0.0

    k_i = 1.0
    k_p = 5.0

    accum_err = 0.0

    sleep(0.5)
    motor1.Forward(speed=50)
    motor2.Forward(speed=50)


    # ---------------------------MAIN LOOP-------------------------
    while True:
        # Poll the value
        value1 = input1.value()
        value2 = input2.value()
        value1 *= -1
        value2 *= -1
        err = value2 - value1
        # accum_err += err

        u = k_i * accum_err + k_p * err

        speed1 = int(50 - u)
        speed2 = int(50 + u)
        motor1.Forward(speed = speed1)
        motor2.Forward(speed = speed2)

        print(f"{value1}, {value2}, {u}, {speed1}, {speed2}")
        # sleep(0.2)

if __name__ == "__main__":
    main()