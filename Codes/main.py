from machine import Pin, PWM
from utime import sleep, ticks_ms, ticks_diff

K_P = 5.0
K_D = 0.0
K_I = 1.0
CRUISE_SPEED = 50
TURN_SPEED = 30
PID_INTERVAL = 10  # milliseconds, rate of PID loop

# Trackers read 1 on the white line and 0 on the black background.
LT1 = 19 # Left tracker
LT2 = 18 # right tracker
LT3 = 20 # left turning sensor
LT4 = 21 # right turning sensor

CRASHER1 = 22
CRASHER2 = 26

MOTOR1_DIR = 0
MOTOR1_PWM = 1
MOTOR2_DIR = 3
MOTOR2_PWM = 2
MOTOR3_DIR = 4 # left motor
MOTOR3_PWM = 5
MOTOR4_DIR = 7 # right motor
MOTOR4_PWM = 6

SERVO1 = 15
SERVO2 = 13


class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT)
        self.pwm = PWM(Pin(PWMPin))
        self.pwm.freq(1000)
        self.pwm.duty_u16(0)

    def off(self):
        self.pwm.duty_u16(0)

    def Forward(self, speed=50):
        self.mDir.value(0)
        self.pwm.duty_u16(int(65535 * speed / 100))

    def Reverse(self, speed=50):
        self.mDir.value(1)
        self.pwm.duty_u16(int(65535 * speed / 100))


class PID:
    def __init__(self, motor_left: Motor, motor_right: Motor, pin1: Pin, pin2: Pin,
                 pin_turn_left: Pin, pin_turn_right: Pin):
        self.motor_left = motor_left
        self.motor_right = motor_right
        self.tracker_left = pin1
        self.tracker_right = pin2
        self.tracker_turn_left = pin_turn_left
        self.tracker_turn_right = pin_turn_right
        self.turn_enabled = True
        self.turn_seen_black = False
        self.k_p = K_P
        self.k_d = K_D
        self.k_i = K_I

        self.accum_err = 0
        self.off_timer = 0

    def step_pid(self):
        reading_left = self.tracker_left.value()
        reading_right = self.tracker_right.value()
        err = reading_left - reading_right

        self.accum_err += err
        if reading_right and reading_left:
            self.accum_err = 0

        u = self.k_i * self.accum_err + self.k_p * err
        speed1 = int(CRUISE_SPEED - u)
        speed2 = int(CRUISE_SPEED + u)
        self.motor_left.Forward(speed=speed1)
        self.motor_right.Forward(speed=speed2)

    def detect_turn(self):
        reading_left = self.tracker_turn_left.value()
        reading_right = self.tracker_turn_right.value()

        if reading_left == reading_right == 0:
            self.turn_enabled = True
        elif self.turn_enabled:
            self.turn_enabled = False
            self.turn_seen_black = False
            # Left takes priority when both turn trackers detect a line.
            return "left" if reading_left == 1 else "right"
        return None

    def step_turn(self, direction: str):
        reading_left = self.tracker_left.value()
        reading_right = self.tracker_right.value()

        both_white = reading_left and reading_right
        if not both_white:
            self.turn_seen_black = True
        elif self.turn_seen_black:
            try:
                self.motor_left.off()
            finally:
                self.motor_right.off()
            self.accum_err = 0
            self.turn_seen_black = False
            return True

        if direction == "left":
            self.motor_left.Reverse(speed=TURN_SPEED)
            self.motor_right.Forward(speed=TURN_SPEED)
        else:
            self.motor_left.Forward(speed=TURN_SPEED)
            self.motor_right.Reverse(speed=TURN_SPEED)
        return False


def main():
    state = "INIT"
    motor1 = None
    motor2 = None

    try:
        # Main loop, always keep this loop running at full speed
        while True:
            try:
                if state == "INIT":
                    motor1 = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
                    motor2 = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)

                    input1 = Pin(LT1, Pin.IN, Pin.PULL_UP)
                    input2 = Pin(LT2, Pin.IN, Pin.PULL_UP)
                    input_turn_left = Pin(LT3, Pin.IN, Pin.PULL_UP)
                    input_turn_right = Pin(LT4, Pin.IN, Pin.PULL_UP)

                    pid = PID(motor1, motor2, input1, input2,
                              input_turn_left, input_turn_right)

                    sleep(0.5)
                    t_last_pid = ticks_ms()
                    state = "NAV"

                elif state == "NAV":
                    turn_direction = pid.detect_turn()
                    if turn_direction is not None:
                        state = "TURN_LEFT" if turn_direction == "left" else "TURN_RIGHT"
                    else:
                        t_now = ticks_ms()
                        if ticks_diff(t_now, t_last_pid) >= PID_INTERVAL:
                            pid.step_pid()
                            t_last_pid = t_now

                elif state == "TURN_LEFT":
                    if pid.step_turn("left"):
                        t_last_pid = ticks_ms()
                        state = "NAV"

                elif state == "TURN_RIGHT":
                    if pid.step_turn("right"):
                        t_last_pid = ticks_ms()
                        state = "NAV"

                elif state == "STOP":
                    break

            except KeyboardInterrupt:
                state = "STOP"
    finally:
        try:
            if motor1 is not None:
                motor1.off()
        finally:
            if motor2 is not None:
                motor2.off()


if __name__ == "__main__":
    main()
