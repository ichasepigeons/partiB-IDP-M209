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
        print("Motor off")
        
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
    if direction == "left":
        left_motor.Reverse(speed)
        right_motor.Forward(speed)
    else:
        left_motor.Forward(speed)
        right_motor.Reverse(speed)


def _timed_move(left_motor, right_motor, duration, speed, direction, *, turning, debug):
    commanded_direction = None
    stop_reason = "duration check failed"
    try:
        if duration > 0:
            stop_reason = "motor command failed or interrupted"
            if turning:
                movement = "left" if direction == "left" else "right"
                rotate(left_motor, right_motor, speed, movement)
            else:
                movement = "forward"
                left_motor.Forward(speed)
                right_motor.Forward(speed)
            commanded_direction = movement
            stop_reason = "wait failed or interrupted"
            sleep(duration)
            stop_reason = "duration elapsed"
        else:
            stop_reason = "duration not positive"
    finally:
        stop_commands_ok = False
        try:
            _stop_motors(left_motor, right_motor)
            stop_commands_ok = True
        finally:
            if debug:
                print({
                    "action": "timer_rotate" if turning else "timer_forward",
                    "requested_direction": direction,
                    "requested_pwm_percent": speed,
                    "commanded_direction": commanded_direction,
                    "commanded_pwm_percent": speed if commanded_direction is not None else None,
                    "duration_s": duration,
                    "stop_reason": stop_reason,
                    "stop_commands_ok": stop_commands_ok,
                })


def timer_rotate(left_motor, right_motor, duration, speed=30, direction="left", debug=False):
    _timed_move(left_motor, right_motor, duration, speed, direction, turning=True, debug=debug)


def timer_forward(left_motor, right_motor, duration, speed=100, debug=False):
    _timed_move(left_motor, right_motor, duration, speed, "forward", turning=False, debug=debug)
