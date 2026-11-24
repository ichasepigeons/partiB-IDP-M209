import time
from motor import *
from sensor import *
from machine import Pin
from functions import (
    TRACKER_BLACK, TRACKER_WHITE, on_black, on_white
)

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

SER_LIFT_IDLE = 80
SER_LIFT_UP = 80
SER_LIFT_DOWN = 0
SER_CLMP_OPEN = 270
SER_CLMP_CLOSE = 240
SER_WAIT_T = 100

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
        self.servo_lift.set_angle(SER_LIFT_IDLE)
        self.servo_clamp.set_angle(SER_CLMP_OPEN)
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

    def follow_line_for(self, duration_ms, reverse=False, stop_motor = False):
        step = self.follow_line_reverse_step if reverse else self.follow_line_forward_step
        time_start = time.ticks_ms()
        elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
        while elapsed_ms < duration_ms:
            step()
            elapsed_ms = time.ticks_diff(time.ticks_ms(), time_start)
        if stop_motor:
            self.brake_motor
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
            self.follow_line_forward_step()
            raw = read_tracker(edge)
        if self.debug:
            print({
                "state": "follow_line_until_edge", "side": side,
                "edge_raw": raw, "edge_exit_level": TRACKER_WHITE,
            })

    def follow_line_until_junction(self, side, stop_motor=False, skip=(), reverse = False):
        if reverse:
            step = self.follow_line_reverse_step
        else:
            step = self.follow_line_forward_step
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
                    self.follow_line_forward_step()

            if index < len(junctions) - 1:
                if junction_side == "both":
                    while on_white(self.edgeL) or on_white(self.edgeR):
                        step()
                else:
                    while on_white(sensor):
                        step()

        if stop_motor:
            self.brake_motor()

    def brake_motor(self):
        self.motorL.off()
        self.motorR.off()

    def pickup(self):
        self.brake_motor()
        if not (self.servo_state[0] == "idle" and self.servo_state[1] == "open"):
            self.servo_lift.set_angle(SER_LIFT_IDLE)
            self.servo_clamp.set_angle(SER_CLMP_OPEN)
            time.sleep(SER_WAIT_T)

        self.servo_clamp.set_angle(SER_CLMP_CLOSE)
        time.sleep(SER_WAIT_T)
        self.servo_lift.set_angle(SER_LIFT_UP)
        time.sleep(SER_WAIT_T)
        self.servo_state = ["up", "close"]

    def putdown(self):
        self.brake_motor()
        if not (self.servo_state[0] == "up" and self.servo_state[1] == "close"):
            print("nothing picked up")
            return

        self.servo_lift.set_angle(SER_LIFT_DOWN)
        time.sleep(SER_WAIT_T)
        self.servo_clamp.set_angle(SER_CLMP_OPEN)
        time.sleep(SER_WAIT_T)
        self.servo_lift.set_angle(SER_LIFT_IDLE)
        time.sleep(SER_WAIT_T)
        self.servo_state = ["idle", "open"]

    def search_rack(self, side:str, rack_n:int, approach_t:int, found_dist_thresh:int) -> int:
        # assuming before first junction of rack area
        found = False
        current_junction = 0
        if side == "right":
            turn_in = self.rotate_right
            turn_out = self.rotate_left
        elif side == "left":
            turn_in = self.rotate_left
            turn_out = self.rotate_right
        else:
            raise ValueError(f"The racks are at {side} side? (expect left/right)")
        
        while not found and current_junction < rack_n:
            self.follow_line_until_junction(side=side, stop_motor=True)
            turn_in()
            self.follow_line_for(approach_t, stop_motor=True)
            distance_reading = self.read_distance(2000)
            # if distance_reading <= found_dist_thresh:
            if True:
                return current_junction
            self.follow_line_until_junction(side=side, stop_motor=True, reverse=True)
            if current_junction == rack_n - 1:
                turn_in()
                return -1
            else:
                turn_out()
                current_junction += 1
        return -1

    def read_distance(self, t_window:int):
        total = 0
        readings = 0
        self.dist_sensor.start()
        start_time = time.ticks_ms()
        try:
            while True:
                total += self.dist_sensor.read() # type: ignore
                readings += 1
                if time.ticks_diff(time.ticks_ms(), start_time) >= t_window:
                    break
        finally:
            self.dist_sensor.stop()

        return total / readings

    def identify_box(self):
        return 1


