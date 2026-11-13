from machine import Pin
from motor import Motor
from utime import ticks_ms, ticks_diff


K_P = 5.0
K_D = 0.0
K_I = 1.0
CRUISE_SPEED = 50


def follow_line(motor1, motor2, input1, input2, counter_steer=5,
                counter_steer_ms=100, black_level=0, debug=False):
    """Counter-steer briefly after a correction ends on white (raw 1 by default)."""
    if not 0 <= counter_steer <= 50 or counter_steer_ms < 0:
        raise ValueError("counter_steer must be 0..50 and duration must be non-negative")
    if black_level not in (0, 1):
        raise ValueError("black_level must be 0 or 1")

    k_i = 1.0
    k_p = 5.0
    accum_err = 0.0
    previous_err = 0
    counter_u = 0
    counter_started = None
    last_debug = None
    previous_state = None

    try:
        while True:
            raw1 = input1.value()
            raw2 = input2.value()
            value1 = -raw1
            value2 = -raw2
            err = value2 - value1
            now = ticks_ms()
            both_white = raw1 == raw2 == 1 - black_level
            state = "follow"

            # Only start once: a one-black correction has just ended on white.
            if err:
                counter_started = None
            elif both_white and previous_err and counter_steer_ms > 0:
                counter_u = -counter_steer if previous_err > 0 else counter_steer
                counter_started = now
            elif not both_white:
                counter_started = None

            u = k_i * accum_err + k_p * err
            if counter_started is not None:
                if ticks_diff(now, counter_started) < counter_steer_ms:
                    u = counter_u
                    state = "counter_steer"
                else:
                    counter_started = None

            speed1 = int(50 - u)
            speed2 = int(50 + u)
            motor1.Forward(speed=speed1)
            motor2.Forward(speed=speed2)

            if debug and (state != previous_state or last_debug is None
                          or ticks_diff(now, last_debug) >= 200):
                print({
                    "state": state, "raw1": raw1, "raw2": raw2,
                    "black_level": black_level, "both_white": both_white,
                    "valid": raw1 in (0, 1) and raw2 in (0, 1),
                    "err": err, "previous_err": previous_err,
                    "p": k_p * err, "i": k_i * accum_err, "u": u,
                    "counter_steer_ms": counter_steer_ms,
                    "elapsed_ms": (ticks_diff(now, counter_started)
                                   if counter_started is not None else None),
                    "motor1_forward_pwm_percent": speed1,
                    "motor2_forward_pwm_percent": speed2,
                })
                last_debug = now
            previous_state = state
            previous_err = err
    finally:
        try:
            motor1.off()
        finally:
            motor2.off()
        if debug:
            print({"state": "stop", "reason": "line-following loop exited"})


class PID:
    def __init__(self, motor_left: Motor, motor_right: Motor, pin1: Pin, pin2: Pin):
        self.motor_left = motor_left
        self.motor_right = motor_right
        self.tracker_left = pin1
        self.tracker_right = pin2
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

    def step_turn(self, direction: bool):
        reading_left = self.tracker_left.value()
        reading_right = self.tracker_right.value()
