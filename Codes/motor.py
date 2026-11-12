from machine import Pin, PWM
from utime import sleep


class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT)  # set motor direction pin
        self.pwm = PWM(Pin(PWMPin))  # set motor pwm pin
        self.pwm.freq(1000)  # set PWM frequency
        self.pwm.duty_u16(0)  # set duty cycle - 0=off
        
    def off(self):
        self.pwm.duty_u16(0)
        
    def Forward(self, speed=50):
        self.mDir.value(0)                     # forward = 0 reverse = 1 motor
        self.pwm.duty_u16(int(65535 * speed / 100))  # speed range 0-100 motor

    def Reverse(self, speed=50):
        self.mDir.value(1)
        self.pwm.duty_u16(int(65535 * speed / 100))


def _stop_motors(left_motor, right_motor):
    try:
        left_motor.off()
    finally:
        right_motor.off()


def rotate(left_motor, right_motor, speed=30, direction="left"):
    if not 0 <= speed <= 100:
        raise ValueError("Motor speed must be between 0 and 100")
    if direction not in ("left", "right"):
        raise ValueError("Direction must be 'left' or 'right'")
    try:
        if direction == "left":
            left_motor.Reverse(speed)
            right_motor.Forward(speed)
        else:
            left_motor.Forward(speed)
            right_motor.Reverse(speed)
    except BaseException:
        _stop_motors(left_motor, right_motor)
        raise


def timer_rotate(left_motor, right_motor, duration, speed=30, direction="left"):
    if not 0 <= duration < float("inf"):
        raise ValueError("Duration must be a finite, non-negative number of seconds")
    if not 0 <= speed <= 100:
        raise ValueError("Motor speed must be between 0 and 100")
    if direction not in ("left", "right"):
        raise ValueError("Direction must be 'left' or 'right'")
    try:
        if duration > 0:
            rotate(left_motor, right_motor, speed, direction)
            sleep(duration)
    finally:
        _stop_motors(left_motor, right_motor)


def timer_forward(left_motor, right_motor, duration, speed=100):
    if not 0 <= duration < float("inf"):
        raise ValueError("Duration must be a finite, non-negative number of seconds")
    if not 0 <= speed <= 100:
        raise ValueError("Motor speed must be between 0 and 100")
    try:
        if duration > 0:
            left_motor.Forward(speed)
            right_motor.Forward(speed)
            sleep(duration)
    finally:
        _stop_motors(left_motor, right_motor)
