from machine import Pin, PWM
from utime import sleep


FORWARD = 0
BACKWARD = 1

class Servo:
    MIN_DUTY = 1638 # 0°
    MID_DUTY = 4915 # 135°
    MAX_DUTY = 8192 # 270°

    def __init__(self, ServoPin):
        if isinstance(ServoPin, int):
            ServoPin = Pin(ServoPin)
        self.servo = PWM(ServoPin)
        self.servo.freq(50)  # 50 Hz for servo

    def set_angle(self, angle, *, diagnostics=False):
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

    def pinch(self):
        self.set_angle(240)
    def release(self):
        self.set_angle(270)

    def up(self):
        self.set_angle(80)
    def middle(self):
        self.set_angle(45)
    def down(self):
        self.set_angle(0)

class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT)
        self.pwm = PWM(Pin(PWMPin))
        self.pwm.freq(1000)
        self.pwm.duty_u16(0)

    def off(self):
        self.pwm.duty_u16(0)

    def Forward(self, speed=50, *, diagnostics=False):
        return self._drive(FORWARD, speed, diagnostics)

    def Reverse(self, speed=50, *, diagnostics=False):
        return self._drive(BACKWARD, speed, diagnostics)

    def _drive(self, direction_level, speed, diagnostics):
        self.mDir.value(direction_level)
        duty = int(65535 * speed / 100)
        self.pwm.duty_u16(duty)
        if diagnostics:
            return {
                "requested_direction": "forward" if direction_level == FORWARD else "backward",
                "requested_pwm_percent": speed,
                "direction_level": direction_level,
                "duty_u16": duty,
            }


def _stop_motors(left_motor, right_motor):
    try:
        left_motor.off()
    finally:
        right_motor.off()


def _turn(left_motor, right_motor, speed, direction):
    if direction == "left":
        left_motor.Reverse(speed)
        right_motor.Forward(speed)
        return "left"
    left_motor.Forward(speed)
    right_motor.Reverse(speed)
    return "right"


# def rotate(left_motor, right_motor, speed=30, direction="left"):
#     _turn(left_motor, right_motor, speed, direction)


def _timed_move(left_motor, right_motor, duration, speed, direction, *, action, debug):
    commanded_direction = None
    stop_reason = "duration check failed"
    try:
        if not (duration > 0):
            stop_reason = "duration not positive"
            return

        stop_reason = "motor command failed or interrupted"
        if action == "timer_rotate":
            commanded_direction = _turn(left_motor, right_motor, speed, direction)
        else:
            left_motor.Forward(speed)
            right_motor.Forward(speed)
            commanded_direction = "forward"
        stop_reason = "wait failed or interrupted"
        sleep(duration)
        stop_reason = "duration elapsed"
    finally:
        stop_commands_ok = False
        try:
            _stop_motors(left_motor, right_motor)
            stop_commands_ok = True
        finally:
            if debug:
                print({
                    "action": action,
                    "requested_direction": direction,
                    "requested_pwm_percent": speed,
                    "commanded_direction": commanded_direction,
                    "commanded_pwm_percent": speed if commanded_direction is not None else None,
                    "duration_s": duration,
                    "stop_reason": stop_reason,
                    "stop_commands_ok": stop_commands_ok,
                })


def timer_rotate(left_motor, right_motor, duration, speed=30, direction="left", debug=False):
    _timed_move(left_motor, right_motor, duration, speed, direction, action="timer_rotate", debug=debug)


def timer_forward(left_motor, right_motor, duration, speed=100, debug=False):
    _timed_move(left_motor, right_motor, duration, speed, "forward", action="timer_forward", debug=debug)
