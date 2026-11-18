import time

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

class Robot:
    def __init__(self, motorL, motorR, midL, midR, edgeL, edgeR) -> None:
        self.motorL = motorL
        self.motorR = motorR
        self.midL = midL
        self.midR = midR
        self.edgeL = edgeL
        self.edgeR = edgeR
        self.heading = EAST

    def _follow_line_step(self, cruise_speed, k_p, reverse, debug):
        left_sensor = self.midL.value()
        right_sensor = self.midR.value()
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
                "valid": left_sensor in (0, 1) and right_sensor in (0, 1),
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

    def rotate_left(self):
        # Move forward for 0.05 seconds to handle sensor offset
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 50:
            self.motorL.Forward(speed=50)
            self.motorR.Forward(speed=50)

        # Perform the rotation until midR detects line
        while self.midL.value() or self.midR.value():
            self.motorL.Reverse(speed=50)
            self.motorR.Forward(speed=50)
        while self.midR.value() == 0:
            self.motorL.Reverse(speed=50)
            self.motorR.Forward(speed=50)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 100:
            self.motorL.Reverse(speed=50)
            self.motorR.Forward(speed=50)

        while self.edgeL.value() == 1:
            self.follow_line()
        self.heading = (self.heading - 1) % 4

    def rotate_right(self):
        # Move forward for 0.05 seconds to handle sensor offset
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 50:
            self.motorL.Forward(speed=50)
            self.motorR.Forward(speed=50)

        while self.midL.value() or self.midR.value():
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)
        while self.midL.value() == 0:
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 100:
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)


        while self.edgeR.value() == 1:
            self.follow_line()
        self.heading = (self.heading + 1) % 4

    def turn_around(self):

        while self.edgeR.value() == 0:
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)
        while self.midL.value() == 0:
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 200:
            self.motorL.Forward(speed=50)
            self.motorR.Reverse(speed=50)

        self.heading = (self.heading + 2) % 4

    def follow_line_for(self, duration_ms):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < duration_ms:
            self.follow_line()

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
                    detected = self.edgeL.value() == 1 and self.edgeR.value() == 1
                else:
                    detected = sensor.value() == 1

                if detected:
                    consecutive += 1
                else:
                    consecutive = 0

                if consecutive < 3:
                    self.follow_line()

            if index < len(junctions) - 1:
                if junction_side == "both":
                    while self.edgeL.value() == 1 or self.edgeR.value() == 1:
                        self.follow_line()
                else:
                    while sensor.value() == 1:
                        self.follow_line()

        if stop_motor:
            self.motorL.off()
            self.motorR.off()
