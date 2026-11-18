from machine import I2C, Pin, PWM
from motor import rotate, timer_forward, timer_rotate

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

    def set_angle(self, angle, diagnostics=False):
        requested_angle = angle
        if angle < 0:
            angle = 0
        if angle > 270:
            angle = 270
        duty = int(self.MIN_DUTY + (angle / 270) * (self.MAX_DUTY - self.MIN_DUTY))
        self.servo.duty_u16(duty)
        if diagnostics:
            return {
                "requested_angle_deg": requested_angle,
                "commanded_angle_deg": angle,
                "duty_u16": duty,
            }

    def off(self):
        self.servo.duty_u16(0)


def set_grabber_lift_angle(lift_servo, angle, diagnostics=False):
    return lift_servo.set_angle(angle, diagnostics=diagnostics)


def set_grabber_opening_angle(opening_servo, angle, diagnostics=False):
    return opening_servo.set_angle(angle, diagnostics=diagnostics)


class Gravity:
    def __init__(self, i2c=None, address=0x29):
        from libs.VL53L0X.VL53L0X import VL53L0X

        if i2c is None:
            i2c = I2C(
                0, sda=Pin(8), scl=Pin(9), freq=100000,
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
