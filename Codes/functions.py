from machine import I2C, Pin, PWM
from utime import sleep

pins = __import__("def")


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


class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT, value=0)
        self.pwm = PWM(Pin(PWMPin))
        self.pwm.duty_u16(0)
        self.pwm.freq(1000)

    def off(self):
        self.pwm.duty_u16(0)

    def Forward(self, speed=100):
        self._drive(0, speed)

    def Reverse(self, speed=30):
        self._drive(1, speed)

    def _drive(self, direction, speed):
        if not 0 <= speed <= 100:
            raise ValueError("Motor speed must be between 0 and 100")
        duty = int(65535 * speed / 100)
        if self.mDir.value() != direction:
            self.off()
            self.mDir.value(direction)
        self.pwm.duty_u16(duty)


class Servo:
    MIN_DUTY = 1638
    MID_DUTY = 4915
    MAX_DUTY = 8192

    def __init__(self, ServoPin):
        if isinstance(ServoPin, int):
            ServoPin = Pin(ServoPin)
        self.servo = PWM(ServoPin)
        self.servo.duty_u16(0)
        self.servo.freq(50)

    def set_angle(self, angle):
        if angle < 0:
            angle = 0
        if angle > 270:
            angle = 270
        duty = int(self.MIN_DUTY + (angle / 270) * (self.MAX_DUTY - self.MIN_DUTY))
        self.servo.duty_u16(duty)

    def off(self):
        self.servo.duty_u16(0)


class Tracker:
    def __init__(self, pin, line_level=1, pull=None):
        if line_level not in (0, 1):
            raise ValueError("line_level must be 0 or 1")
        self.pin = Pin(pin, Pin.IN, pull)
        self.line_level = line_level

    def get_line(self, diagnostics=False):
        raw = self.pin.value()
        on_line = raw == self.line_level
        if diagnostics:
            return {
                "raw_level": raw,
                "line_level": self.line_level,
                "on_line": on_line,
                "valid": raw in (0, 1),
            }
        return on_line


class Gravity:
    def __init__(self, i2c=None, address=pins.GRAVITY_ADDRESS):
        from libs.VL53L0X.VL53L0X import VL53L0X

        if i2c is None:
            i2c = I2C(
                pins.GRAVITY_I2C_ID,
                sda=Pin(pins.GRAVITY_SDA),
                scl=Pin(pins.GRAVITY_SCL),
                freq=pins.GRAVITY_I2C_FREQ,
            )
        self.sensor = VL53L0X(i2c, address=address)

    def get_distance(self):
        return self.sensor.read()


class Crasher:
    def __init__(self, pin, active_level=0, pull=None):
        if active_level not in (0, 1):
            raise ValueError("active_level must be 0 or 1")
        self.pin = Pin(pin, Pin.IN, pull)
        self.active_level = active_level

    def get_pressed(self, diagnostics=False):
        raw = self.pin.value()
        pressed = raw == self.active_level
        if diagnostics:
            return {
                "raw_level": raw,
                "active_level": self.active_level,
                "pressed": pressed,
                "valid": raw in (0, 1),
            }
        return pressed
