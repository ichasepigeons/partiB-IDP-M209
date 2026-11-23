import time
from functions import (
    TRACKER_BLACK, TRACKER_WHITE, on_black, on_white, read_tracker,
)

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

class Robot:
    def __init__(self, motorL, motorR, midL, midR, edgeL, edgeR,
                 heading=EAST, debug=False) -> None:
        self.motorL = motorL
        self.motorR = motorR
        self.midL = midL
        self.midR = midR
        self.edgeL = edgeL
        self.edgeR = edgeR
        self.heading = heading
        self.debug = debug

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
                "state": "follow_line_reverse" if reverse else "follow_line",
                "raw_left": left_sensor, "raw_right": right_sensor,
                "err": err, "p": u, "k_p": k_p,
                "left_requested_pwm_percent": requested_left,
                "right_requested_pwm_percent": requested_right,
                "left_command_pwm_percent": speed_left,
                "right_command_pwm_percent": speed_right,
            })

    def follow_line(self, debug=False):
        self._follow_line_step(100, 30.0, False, debug)

    def follow_line_reverse(self, debug=False):
        self._follow_line_step(50, 15.0, True, debug)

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
        while mid_raw == TRACKER_BLACK:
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
            self.follow_line()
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

    def follow_line_for(self, duration_ms, reverse=False):
        step = self.follow_line_reverse if reverse else self.follow_line
        time_start = time.ticks_ms()
        elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
        while elapsed_ms < duration_ms:
            step()
            elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
        if self.debug:
            print({
                "state": "follow_line_for", "reverse": reverse,
                "duration_ms": duration_ms, "elapsed_ms": elapsed_ms,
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
            self.follow_line()
            raw = read_tracker(edge)
        if self.debug:
            print({
                "state": "follow_line_until_edge", "side": side,
                "edge_raw": raw, "edge_exit_level": TRACKER_WHITE,
            })

    def follow_line_until_junction(self, side, stop_motor=False, skip=()):
        junctions = tuple(skip) + (side,)
        for index, junction_side in enumerate(junctions):
            if junction_side == "left":
                sensor = self.edgeL
            elif junction_side == "right":
                sensor = self.edgeR

            consecutive = 0
            while consecutive < 3:
                if junction_side == "both":
                    detected = on_white(self.edgeL) and on_white(self.edgeR)
                else:
                    detected = on_white(sensor)

                if detected:
                    consecutive += 1
                else:
                    consecutive = 0

                if consecutive < 3:
                    self.follow_line()

            if index < len(junctions) - 1:
                if junction_side == "both":
                    while on_white(self.edgeL) or on_white(self.edgeR):
                        self.follow_line()
                else:
                    while on_white(sensor):
                        self.follow_line()

        if stop_motor:
            self.motorL.off()
            self.motorR.off()
