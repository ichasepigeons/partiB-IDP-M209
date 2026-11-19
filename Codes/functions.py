from machine import I2C, Pin, PWM
from motor import rotate, timer_forward, timer_rotate

LT1 = 12
LT2 = 13
LT3 = 18
LT4 = 19
CRASHER1 = 22
CRASHER2 = 26
TRACKER_BLACK = 0
TRACKER_WHITE = 1


# Set up the four line tracker inputs with pull-ups.
def make_trackers():
    return tuple(Pin(pin, Pin.IN, Pin.PULL_UP) for pin in (LT1, LT2, LT3, LT4))


# Check whether a digital reading is 0 or 1.
def valid_level(raw):
    return raw in (0, 1)


# Read the tracker level with optional diagnostics.
def read_tracker(tracker, diagnostics=False):
    raw = tracker.value()
    if diagnostics:
        return {
            "raw_level": raw,
            "black_level": TRACKER_BLACK,
            "white_level": TRACKER_WHITE,
            "on_black": raw == TRACKER_BLACK,
            "on_white": raw == TRACKER_WHITE,
            "valid": valid_level(raw),
        }
    return raw


# Check whether the tracker sees black.
def on_black(tracker):
    return tracker.value() == TRACKER_BLACK


# Check whether the tracker sees white.
def on_white(tracker):
    return tracker.value() == TRACKER_WHITE


class Crasher:
    # Set up the bump switch with the given active level.
    def __init__(self, pin, active_level=0, pull=None):
        if not valid_level(active_level):
            raise ValueError("active_level must be 0 or 1")
        self.pin = Pin(pin, Pin.IN, pull)
        self.active_level = active_level

    # Check whether the bump switch is pressed.
    def get_pressed(self, diagnostics=False):
        raw = self.pin.value()
        pressed = raw == self.active_level
        if diagnostics:
            return {
                "raw_level": raw,
                "active_level": self.active_level,
                "pressed": pressed,
                "valid": valid_level(raw),
            }
        return pressed


class Gravity:
    # Set up the distance sensor on the I2C bus.
    def __init__(self, i2c=None, address=0x29):
        from libs.VL53L0X.VL53L0X import VL53L0X

        if i2c is None:
            i2c = I2C(0, sda=Pin(8), scl=Pin(9), freq=100000)
        self.sensor = VL53L0X(i2c, address=address)

    # Read the current distance from the sensor.
    def get_distance(self):
        return self.sensor.read()


class Servo:
    MIN_DUTY = 1638
    MID_DUTY = 4915
    MAX_DUTY = 8192

    # Set up the servo PWM output at 50 Hz.
    def __init__(self, ServoPin):
        if isinstance(ServoPin, int):
            ServoPin = Pin(ServoPin)
        self.servo = PWM(ServoPin)
        self.servo.duty_u16(0)
        self.servo.freq(50)

    # Limit the angle to 0–270 degrees and set the PWM duty.
    def set_angle(self, angle, diagnostics=False):
        requested_angle = angle
        angle = min(max(angle, 0), 270)
        duty = int(self.MIN_DUTY + (angle / 270) * (self.MAX_DUTY - self.MIN_DUTY))
        self.servo.duty_u16(duty)
        if diagnostics:
            return {
                "requested_angle_deg": requested_angle,
                "commanded_angle_deg": angle,
                "duty_u16": duty,
            }

    # Turn off the servo PWM signal.
    def off(self):
        self.servo.duty_u16(0)


# Set the grabber lift angle.
def set_grabber_lift_angle(lift_servo, angle, diagnostics=False):
    return lift_servo.set_angle(angle, diagnostics=diagnostics)


# Set the grabber opening angle.
def set_grabber_opening_angle(opening_servo, angle, diagnostics=False):
    return opening_servo.set_angle(angle, diagnostics=diagnostics)
