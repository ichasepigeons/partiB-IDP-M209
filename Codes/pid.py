from math import isfinite
from utime import sleep_ms, ticks_diff, ticks_ms


def _clamp(value, lower, upper):
    return max(lower, min(value, upper))


def _number(value, name):
    if not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(name + " must be a finite number")
    return value


def _milliseconds(value, name, allow_zero=False):
    minimum = 0 if allow_zero else 1
    if not isinstance(value, int) or value < minimum:
        raise ValueError(name + " must be an integer >= " + str(minimum))


class PID:
    def __init__(self, kp, ki=0, kd=0, min_output=0, max_output=100):
        for name, value in (("kp", kp), ("ki", ki), ("kd", kd)):
            if _number(value, name) < 0:
                raise ValueError(name + " must be non-negative")
        _number(min_output, "min_output")
        _number(max_output, "max_output")
        if min_output >= max_output:
            raise ValueError("min_output must be less than max_output")
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.min_output = min_output
        self.max_output = max_output
        self.reset()

    def reset(self):
        self.integral = 0
        self.previous_error = None
        self.dt = None
        self.p_term = self.i_term = self.d_term = 0
        self.unclamped_output = self.output = None

    def update(self, error, dt):
        _number(error, "error")
        if _number(dt, "dt") <= 0:
            raise ValueError("dt must be positive, in seconds")
        derivative = 0
        if self.previous_error is not None:
            derivative = (error - self.previous_error) / dt
        integral = self.integral + error * dt if self.ki else 0
        self.p_term = self.kp * error
        self.i_term = self.ki * integral
        self.d_term = self.kd * derivative
        output = self.p_term + self.i_term + self.d_term
        if (
            self.min_output <= output <= self.max_output
            or (output > self.max_output and error < 0)
            or (output < self.min_output and error > 0)
        ):
            self.integral = integral
        self.previous_error = error
        self.dt = dt
        self.unclamped_output = output
        self.output = _clamp(output, self.min_output, self.max_output)
        return self.output

    def get_diagnostics(self):
        return {
            "error": self.previous_error,
            "dt_s": self.dt,
            "p": self.p_term,
            "i": self.i_term,
            "d": self.d_term,
            "integral": self.integral,
            "unclamped_output": self.unclamped_output,
            "output": self.output,
            "min_output": self.min_output,
            "max_output": self.max_output,
        }


class PIDDrive:
    def __init__(
        self,
        left_motor,
        right_motor,
        trackers,
        read_distance=None,
        distance_sign=1,
        left_forward=1,
        right_forward=1,
        stop_requested=None,
        interval_ms=20,
        debounce_ms=60,
        coast_ms=150,
    ):
        trackers = tuple(trackers)
        if len(trackers) != 4:
            raise ValueError("trackers must be ordered: outer left, inner left, inner right, outer right")
        for name, value in (
            ("distance_sign", distance_sign),
            ("left_forward", left_forward),
            ("right_forward", right_forward),
        ):
            if value not in (-1, 1):
                raise ValueError(name + " must be -1 or 1")
        if read_distance is not None and not callable(read_distance):
            raise ValueError("read_distance must be callable")
        if stop_requested is not None and not callable(stop_requested):
            raise ValueError("stop_requested must be callable")
        _milliseconds(interval_ms, "interval_ms")
        _milliseconds(debounce_ms, "debounce_ms")
        _milliseconds(coast_ms, "coast_ms", allow_zero=True)
        self.left_motor = left_motor
        self.right_motor = right_motor
        self.trackers = trackers
        self.read_distance = read_distance
        self.distance_sign = distance_sign
        self.left_forward = left_forward
        self.right_forward = right_forward
        self.stop_requested = stop_requested
        self.interval_ms = interval_ms
        self.debounce_ms = debounce_ms
        self.coast_ms = coast_ms
        self._pid = None
        self._junction_latched = False
        self._junction_clear_since = None
        self._diagnostics = {"state": "idle", "reason": None}

    def get_diagnostics(self):
        values = dict(self._diagnostics)
        if self._pid is not None:
            values["pid"] = self._pid.get_diagnostics()
        return values

    def _begin(self, motion):
        self._pid = None
        self._diagnostics.clear()
        self._diagnostics.update(
            motion=motion,
            state="starting",
            reason=None,
            tracker_line_levels=tuple(getattr(t, "line_level", None) for t in self.trackers),
            distance_sign=self.distance_sign,
            left_forward=self.left_forward,
            right_forward=self.right_forward,
            interval_ms=self.interval_ms,
            debounce_ms=self.debounce_ms,
            coast_ms=self.coast_ms,
        )

    def _done(self, reason):
        if reason == "junction":
            self._junction_latched = True
            self._junction_clear_since = None
        elif reason == "line":
            lines = self._diagnostics["trackers_on_line"]
            self._junction_latched = lines[0] or lines[3]
            self._junction_clear_since = None
        self._diagnostics["state"] = "complete"
        self._diagnostics["reason"] = reason
        self._diagnostics["junction_armed"] = not self._junction_latched
        return reason

    def _junction_detected(self, lines, mode, now):
        if self._junction_latched:
            if not (lines[0] or lines[3]):
                if self._junction_clear_since is None:
                    self._junction_clear_since = now
                if ticks_diff(now, self._junction_clear_since) >= self.debounce_ms:
                    self._junction_latched = False
            else:
                self._junction_clear_since = None
        candidate = lines[0] and lines[3] if mode == "both" else lines[0] or lines[3]
        self._diagnostics["junction_candidate"] = candidate
        self._diagnostics["junction_armed"] = not self._junction_latched
        return candidate and not self._junction_latched

    def _failed(self, error):
        if self._diagnostics["state"] != "failed":
            self._diagnostics["failed_state"] = self._diagnostics["state"]
        self._diagnostics["state"] = "failed"
        if self._diagnostics["reason"] is None:
            self._diagnostics["reason"] = "exception"
        self._diagnostics["exception"] = repr(error)

    def stop(self):
        try:
            try:
                self._diagnostics["left_command_pct"] = None
                self.left_motor.off()
                self._diagnostics["left_command_pct"] = 0
            finally:
                self._diagnostics["right_command_pct"] = None
                self.right_motor.off()
                self._diagnostics["right_command_pct"] = 0
        except BaseException as error:
            self._diagnostics["reason"] = "motor_stop_error"
            self._failed(error)
            raise

    def _check_stop(self):
        if self.stop_requested is not None:
            requested = self.stop_requested()
            self._diagnostics["stop_requested"] = requested
            if requested:
                self._diagnostics["reason"] = "stop_requested"
                raise RuntimeError("Movement stopped by stop_requested")

    def _prepare(self):
        self._diagnostics["state"] = "coast"
        self.stop()
        self._check_stop()
        sleep_ms(self.coast_ms)
        self._check_stop()

    def _lines(self):
        self._diagnostics["trackers_valid"] = False
        lines = tuple(bool(tracker.get_line()) for tracker in self.trackers)
        self._diagnostics["trackers_on_line"] = lines
        self._diagnostics["trackers_valid"] = True
        return lines

    def _distance(self):
        self._diagnostics["distance_valid"] = False
        self._diagnostics["distance_raw_mm"] = None
        value = self.read_distance()
        self._diagnostics["distance_raw_mm"] = value
        value = _number(value, "read_distance()")
        self._diagnostics["distance_valid"] = True
        return value

    def _motor_speed(self, motor, speed):
        if speed > 0:
            motor.Forward(speed)
        elif speed < 0:
            motor.Reverse(-speed)
        else:
            motor.off()

    def _drive(self, left, right, limit=100):
        self._diagnostics["left_requested_pct"] = left
        self._diagnostics["right_requested_pct"] = right
        left = _clamp(left, -limit, limit) * self.left_forward
        right = _clamp(right, -limit, limit) * self.right_forward
        self._diagnostics["left_command_pct"] = None
        self._motor_speed(self.left_motor, left)
        self._diagnostics["left_command_pct"] = left
        self._diagnostics["right_command_pct"] = None
        self._motor_speed(self.right_motor, right)
        self._diagnostics["right_command_pct"] = right

    def _correction(self, lines, steer_speed):
        front_left, front_right = lines[1], lines[2]
        if front_left == front_right:
            return 0
        return -steer_speed if front_left else steer_speed

    def forward(
        self,
        distance_mm,
        kp=0.3,
        ki=0,
        kd=0,
        min_speed=15,
        max_speed=40,
        steer_speed=5,
        tolerance_mm=5,
        timeout_ms=10000,
        lost_line_ms=200,
        stop_at_junction=False,
        junction_mode="both",
    ):
        try:
            self._begin("forward")
            self.stop()
            self._diagnostics.update(
                target_mm=distance_mm,
                tolerance_mm=tolerance_mm,
                timeout_ms=timeout_ms,
                lost_line_ms=lost_line_ms,
                stop_at_junction=stop_at_junction,
                junction_mode=junction_mode,
                steer_speed_pct=steer_speed,
            )
            if _number(distance_mm, "distance_mm") < 0:
                raise ValueError("distance_mm must be non-negative")
            if _number(tolerance_mm, "tolerance_mm") < 0:
                raise ValueError("tolerance_mm must be non-negative")
            _number(min_speed, "min_speed")
            _number(max_speed, "max_speed")
            if not 0 < min_speed < max_speed <= 100:
                raise ValueError("Speeds must satisfy 0 < min_speed < max_speed <= 100")
            if not 0 <= _number(steer_speed, "steer_speed") <= min_speed:
                raise ValueError("steer_speed must be between 0 and min_speed")
            if junction_mode not in ("both", "either"):
                raise ValueError("junction_mode must be 'both' or 'either'")
            _milliseconds(timeout_ms, "timeout_ms")
            _milliseconds(lost_line_ms, "lost_line_ms")
            self._pid = PID(kp, ki, kd, min_speed, max_speed)
            if distance_mm <= tolerance_mm:
                return self._done("distance")
            if self.read_distance is None:
                raise ValueError("forward requires a read_distance callback in millimetres")
            self._prepare()
            started = ticks_ms()
            start_distance = self._distance()
            self._diagnostics["start_distance_mm"] = start_distance
            previous_time = started
            lost_since = None
            junction_since = None
            while True:
                self._check_stop()
                lines = self._lines()
                front_on_line = lines[1] or lines[2]
                new_junction = self._junction_detected(lines, junction_mode, ticks_ms())
                junction = stop_at_junction and new_junction
                self._diagnostics["front_on_line"] = front_on_line
                if not front_on_line or junction:
                    self.stop()
                distance = self._distance()
                now = ticks_ms()
                elapsed = ticks_diff(now, started)
                dt = max(1, ticks_diff(now, previous_time)) / 1000
                travelled = self.distance_sign * (distance - start_distance)
                error = distance_mm - travelled
                self._diagnostics["elapsed_ms"] = elapsed
                self._diagnostics["dt_s"] = dt
                self._diagnostics["travelled_mm"] = travelled
                self._diagnostics["error_mm"] = error
                self._check_stop()
                if elapsed >= timeout_ms:
                    self._diagnostics["reason"] = "timeout"
                    raise RuntimeError("Forward timed out")
                if junction:
                    self._diagnostics["state"] = "junction_candidate"
                    lost_since = None
                    if junction_since is None:
                        junction_since = now
                    if ticks_diff(now, junction_since) >= self.debounce_ms:
                        return self._done("junction")
                    self._pid.reset()
                elif error <= tolerance_mm:
                    return self._done("distance")
                elif not front_on_line:
                    self._diagnostics["state"] = "line_lost"
                    junction_since = None
                    if lost_since is None:
                        lost_since = now
                    if ticks_diff(now, lost_since) >= lost_line_ms:
                        self._diagnostics["reason"] = "line_lost"
                        raise RuntimeError("Line lost during forward")
                    self._pid.reset()
                else:
                    self._diagnostics["state"] = "forward"
                    lost_since = None
                    junction_since = None
                    correction = self._correction(lines, steer_speed)
                    self._pid.max_output = min(max_speed, min_speed + abs(correction)) if correction else max_speed
                    speed = self._pid.update(error, dt)
                    self._diagnostics["steer_pct"] = correction
                    self._drive(speed + correction, speed - correction, max_speed)
                previous_time = now
                sleep_ms(self.interval_ms)
        except BaseException as error:
            self._failed(error)
            raise
        finally:
            self.stop()

    def turn(self, direction, speed=25, timeout_ms=5000, require_both_front=True):
        try:
            self._begin("turn")
            self.stop()
            self._diagnostics.update(
                direction=direction,
                speed_pct=speed,
                timeout_ms=timeout_ms,
                require_both_front=require_both_front,
            )
            if direction not in ("left", "right"):
                raise ValueError("direction must be 'left' or 'right'")
            if not 0 < _number(speed, "speed") <= 100:
                raise ValueError("speed must be between 0 (exclusive) and 100")
            if not isinstance(require_both_front, bool):
                raise ValueError("require_both_front must be a boolean")
            _milliseconds(timeout_ms, "timeout_ms")
            self._prepare()
            started = ticks_ms()
            previous_time = started
            left_speed = -speed if direction == "left" else speed
            left_old_line = False
            clear_since = None
            aligned_since = None
            self._diagnostics["state"] = "leave_line"
            while True:
                self._check_stop()
                lines = self._lines()
                front_on_line = lines[1] or lines[2]
                now = ticks_ms()
                elapsed = ticks_diff(now, started)
                self._diagnostics["elapsed_ms"] = elapsed
                self._diagnostics["dt_s"] = max(1, ticks_diff(now, previous_time)) / 1000
                self._diagnostics["front_on_line"] = front_on_line
                if elapsed >= timeout_ms:
                    self._diagnostics["reason"] = "timeout"
                    raise RuntimeError("Turn timed out before finding a new line")
                if not left_old_line:
                    if not front_on_line:
                        if clear_since is None:
                            clear_since = now
                        if ticks_diff(now, clear_since) >= self.debounce_ms:
                            left_old_line = True
                    else:
                        clear_since = None
                self._diagnostics["left_old_line"] = left_old_line
                on_new_line = lines[1] and lines[2] if require_both_front else front_on_line
                aligned = left_old_line and on_new_line
                self._diagnostics["aligned_candidate"] = aligned
                if aligned:
                    self._diagnostics["state"] = "confirm_line"
                    self.stop()
                    if aligned_since is None:
                        aligned_since = now
                    if ticks_diff(now, aligned_since) >= self.debounce_ms:
                        return self._done("line")
                else:
                    aligned_since = None
                    if left_old_line:
                        self._diagnostics["state"] = "align" if front_on_line else "seek_line"
                    self._drive(left_speed, -left_speed)
                previous_time = now
                sleep_ms(self.interval_ms)
        except BaseException as error:
            self._failed(error)
            raise
        finally:
            self.stop()
