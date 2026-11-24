import time
from machine import Pin

from functions import TRACKER_BLACK, TRACKER_WHITE, on_black, on_white
from motor import Motor, Servo
from sensor import DistanceSensor

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

SER_LIFT_IDLE = 80
SER_LIFT_UP = 80
SER_LIFT_DOWN = 0
SER_CLMP_OPEN = 270
SER_CLMP_CLOSE = 240
SERVO_SETTLE_MS = 500

FORWARD_SPEED = 100
REVERSE_SPEED = 50

def read_tracker(tracker):
    raw = tracker.value()
    return raw

class Robot:
    def __init__(self, motorL:Motor, motorR:Motor, 
                 midL:Pin, midR:Pin, edgeL:Pin, edgeR:Pin, 
                 servo_clamp:Servo, servo_lift:Servo, 
                 dist_sensor:DistanceSensor,
                 initial_heading=EAST, debug=False) -> None:
        self.motorL = motorL
        self.motorR = motorR
        self.servo_clamp = servo_clamp
        self.servo_lift = servo_lift
        self.midL = midL
        self.midR = midR
        self.edgeL = edgeL
        self.edgeR = edgeR
        self.dist_sensor = dist_sensor
        self.heading = initial_heading
        self.debug = debug
        self._set_servo(self.servo_lift, "lift", SER_LIFT_IDLE)
        self._set_servo(self.servo_clamp, "clamp", SER_CLMP_OPEN)
        self.servo_state = ["idle", "open"]

    def _follow_line_step(self, cruise_speed, k_p, reverse, debug):
        left_sensor = read_tracker(self.midL)
        right_sensor = read_tracker(self.midR)
        err = left_sensor - right_sensor
        u = k_p * err
        requested_left = int(cruise_speed - u)
        requested_right = int(cruise_speed + u)
        speed_left = max(0, min(100, requested_left))
        speed_right = max(0, min(100, requested_right))

        if reverse:
            self.motorL.Reverse(speed=speed_left)
            self.motorR.Reverse(speed=speed_right)
        else:
            self.motorL.Forward(speed=speed_left)
            self.motorR.Forward(speed=speed_right)

        if debug:
            print({
                "state": "follow_line_reverse_step" if reverse else "follow_line_forward_step",
                "raw_left": left_sensor, "raw_right": right_sensor,
                "err": err, "p": u, "k_p": k_p,
                "left_requested_pwm_percent": requested_left,
                "right_requested_pwm_percent": requested_right,
                "left_command_pwm_percent": speed_left,
                "right_command_pwm_percent": speed_right,
            })

    def follow_line_forward_step(self, debug=False):
        self._follow_line_step(FORWARD_SPEED, 30.0, False, debug)

    def follow_line_reverse_step(self, debug=False):
        self._follow_line_step(REVERSE_SPEED, 15.0, True, debug)

    def _rotate(self, direction, mid, edge, heading_delta):
        speed = 50
        # Move forward for 0.05 seconds to handle sensor offset
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 50:
            self.motorL.Forward(speed=speed)
            self.motorR.Forward(speed=speed)

        while read_tracker(self.midL) or read_tracker(self.midR):
            if direction == "left":
                self.motorL.Reverse(speed)
                self.motorR.Forward(speed)
            else:
                self.motorL.Forward(speed)
                self.motorR.Reverse(speed)
#
        mid_raw = read_tracker(mid)
        while mid_raw == 0:
            if direction == "left":
                self.motorL.Reverse(speed)
                self.motorR.Forward(speed)
            else:
                self.motorL.Forward(speed)
                self.motorR.Reverse(speed)
            mid_raw = read_tracker(mid)

        time_start = time.ticks_ms()
        elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
        while elapsed_ms < 100:
            if direction == "left":
                self.motorL.Reverse(speed)
                self.motorR.Forward(speed)
            else:
                self.motorL.Forward(speed)
                self.motorR.Reverse(speed)
            elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)

        edge_raw = read_tracker(edge)
        while edge_raw == TRACKER_WHITE:
            self.follow_line_forward_step()
            edge_raw = read_tracker(edge)
        self.heading = (self.heading + heading_delta) % 4

        if self.debug:
            print({
                "state": "rotate", "direction": direction,
                "turn_command_pwm_percent": speed,
                "settle_target_ms": 100, "settle_elapsed_ms": elapsed_ms,
                "mid_raw": mid_raw, "mid_exit_level": TRACKER_WHITE,
                "edge_raw": edge_raw, "edge_exit_level": TRACKER_BLACK,
                "heading": self.heading,
            })

    def rotate_left(self):
        self._rotate("left", self.midR, self.edgeL, -1)

    def rotate_right(self):
        self._rotate("right", self.midL, self.edgeR, 1)

    def turn_around(self):
        while on_black(self.edgeR):
            self.motorL.Forward(50)
            self.motorR.Reverse(50)
        while on_black(self.midL):
            self.motorL.Forward(50)
            self.motorR.Reverse(50)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 200:
            self.motorL.Forward(50)
            self.motorR.Reverse(50)

        self.heading = (self.heading + 2) % 4

    def follow_line_for(self, duration_ms, reverse=False, stop_motor=False):
        step = self.follow_line_reverse_step if reverse else self.follow_line_forward_step
        elapsed_ms = 0
        completed = False
        stop_commands_ok = None
        try:
            time_start = time.ticks_ms()
            elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
            while elapsed_ms < duration_ms:
                step()
                elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
            completed = True
        finally:
            try:
                if stop_motor or not completed:
                    stop_commands_ok = False
                    self.brake_motor()
                    stop_commands_ok = True
            finally:
                if self.debug:
                    print({
                        "state": "follow_line_for", "reverse": reverse,
                        "duration_ms": duration_ms, "elapsed_ms": elapsed_ms,
                        "reason": "duration elapsed" if completed else "interrupted or failed",
                        "stop_requested": stop_motor, "stop_commands_ok": stop_commands_ok,
                    })

    def follow_line_until_edge(self, side):
        if side == "left":
            edge = self.edgeL
        elif side == "right":
            edge = self.edgeR
        else:
            raise ValueError("side must be 'left' or 'right'")

        raw = read_tracker(edge)
        while raw == TRACKER_BLACK:
            self.follow_line_forward_step()
            raw = read_tracker(edge)
        if self.debug:
            print({
                "state": "follow_line_until_edge", "side": side,
                "edge_raw": raw, "edge_exit_level": TRACKER_WHITE,
            })

    def follow_line_until_junction(self, side, stop_motor=False, skip=(), reverse=False):
        step = self.follow_line_reverse_step if reverse else self.follow_line_forward_step
        junctions = tuple(skip) + (side,)
        for index, junction_side in enumerate(junctions):
            if junction_side == "left":
                sensor = self.edgeL
            elif junction_side == "right":
                sensor = self.edgeR
            elif junction_side != "both":
                raise ValueError("side must be 'left', 'right', or 'both'")

            consecutive = 0
            right_raw = None
            while consecutive < 3:
                if junction_side == "both":
                    edge_raw = read_tracker(self.edgeL)
                    right_raw = read_tracker(self.edgeR) if edge_raw == TRACKER_WHITE else None
                    detected = edge_raw == TRACKER_WHITE and right_raw == TRACKER_WHITE
                else:
                    edge_raw = read_tracker(sensor)
                    detected = edge_raw == TRACKER_WHITE

                if detected:
                    consecutive += 1
                else:
                    consecutive = 0

                if consecutive < 3:
                    step()

            skipped = index < len(junctions) - 1
            if skipped:
                if junction_side == "both":
                    while on_white(self.edgeL) or on_white(self.edgeR):
                        step()
                else:
                    while on_white(sensor):
                        step()
            elif stop_motor:
                self.brake_motor()

            if self.debug:
                print({
                    "state": "follow_line_until_junction", "side": junction_side,
                    "reverse": reverse, "left_raw": edge_raw if junction_side != "right" else None,
                    "right_raw": edge_raw if junction_side == "right" else right_raw,
                    "target_level": TRACKER_WHITE, "consecutive": consecutive,
                    "skipped_and_cleared": skipped,
                    "stop_commands_ok": True if not skipped and stop_motor else None,
                })

    def brake_motor(self):
        try:
            self.motorL.off()
        finally:
            self.motorR.off()

    def _set_servo(self, servo, channel, angle, settle_ms=0):
        if self.debug:
            command = servo.set_angle(angle, diagnostics=True)
            command.update({"state": "servo_command", "channel": channel, "settle_ms": settle_ms})
            print(command)
        else:
            servo.set_angle(angle)
        if settle_ms:
            time.sleep_ms(settle_ms)

    def pickup(self):
        self.brake_motor()
        if not (self.servo_state[0] == "idle" and self.servo_state[1] == "open"):
            self._set_servo(self.servo_lift, "lift", SER_LIFT_IDLE)
            self._set_servo(self.servo_clamp, "clamp", SER_CLMP_OPEN, SERVO_SETTLE_MS)

        self._set_servo(self.servo_clamp, "clamp", SER_CLMP_CLOSE, SERVO_SETTLE_MS)
        self._set_servo(self.servo_lift, "lift", SER_LIFT_UP, SERVO_SETTLE_MS)
        self.servo_state = ["up", "close"]

    def putdown(self):
        self.brake_motor()
        if not (self.servo_state[0] == "up" and self.servo_state[1] == "close"):
            print("nothing picked up")
            return

        self._set_servo(self.servo_lift, "lift", SER_LIFT_DOWN, SERVO_SETTLE_MS)
        self._set_servo(self.servo_clamp, "clamp", SER_CLMP_OPEN, SERVO_SETTLE_MS)
        self._set_servo(self.servo_lift, "lift", SER_LIFT_IDLE, SERVO_SETTLE_MS)
        self.servo_state = ["idle", "open"]

    def search_rack(self, side: str, rack_n: int, approach_t: int, found_dist_thresh: int) -> int:
        # assuming before first junction of rack area
        if side == "right":
            turn_in = self.rotate_right
            turn_out = self.rotate_left
        elif side == "left":
            turn_in = self.rotate_left
            turn_out = self.rotate_right
        else:
            raise ValueError(f"The racks are at {side} side? (expect left/right)")

        for current_junction in range(rack_n):
            self.follow_line_until_junction(side=side, stop_motor=True)
            turn_in()
            self.follow_line_for(approach_t, stop_motor=True)
            try:
                distance_mm = self.read_distance(2000)
            except Exception as exc:
                if self.debug:
                    print({
                        "state": "search_rack", "rack_index": current_junction,
                        "side": side, "read_ok": False, "error": repr(exc),
                    })
                raise
            found = distance_mm <= found_dist_thresh
            if self.debug:
                print({
                    "state": "search_rack", "rack_index": current_junction, "side": side,
                    "distance_mm": distance_mm, "threshold_mm": found_dist_thresh, "found": found,
                })
            if found:
                return current_junction
            self.follow_line_until_junction(side=side, stop_motor=True, reverse=True)
            if current_junction == rack_n - 1:
                turn_in()
            else:
                turn_out()
        return -1

    def read_distance(self, t_window: int):
        total = 0
        readings = 0
        self.dist_sensor.start()
        try:
            start_time = time.ticks_ms()
            while True:
                last_mm = self.dist_sensor.read()
                total += last_mm
                readings += 1
                elapsed_ms = time.ticks_diff(time.ticks_ms(), start_time)
                if elapsed_ms >= t_window:
                    break
        finally:
            self.dist_sensor.stop()

        average_mm = total / readings
        if self.debug:
            print({
                "state": "read_distance", "read_ok": True,
                "window_ms": t_window, "elapsed_ms": elapsed_ms, "samples": readings,
                "last_raw_mm": last_mm, "average_mm": average_mm,
            })
        return average_mm

    def identify_box(self):
        return 1


