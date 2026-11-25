import time
from machine import Pin, PWM, I2C
from libs.VL53L0X.VL53L0X import VL53L0X


### PIN NUMBERS
MOTOR1_DIR = 0
MOTOR1_PWM = 1
MOTOR2_DIR = 3
MOTOR2_PWM = 2
MOTOR3_DIR = 4
MOTOR3_PWM = 5
MOTOR4_DIR = 7
MOTOR4_PWM = 6

MID_LEFT = 8 # Pin 11 on Pico 
MID_RIGHT = 9 # Pin 12 on Pico
EDGE_LEFT = 18 # Pin 24 on Pico
EDGE_RIGHT = 19 # Pin 25 on Pico

SERVO1 = 15 # Lifter, labelled J35 on Pico
SERVO2 = 13 # Pincher, labelled J36 on Pico

DISTANCE_I2C_ID = 1
DISTANCE_SDA = 10
DISTANCE_SCL = 11
###

FORWARD_SPEED = 100
REVERSE_SPEED = 50
ROTATION_SPEED = 50

ROTATION_ANGULAR_OFFSET = 100 # Time in miliseconds
SERVO_SETTLE_OFFSET = 500 # Time in miliseconds

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

def read_tracker(tracker):
    raw = tracker.value()
    return raw

class Robot:
    def __init__(self, initial_heading=EAST):
        self.motorL = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
        self.motorR = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)
        self.lifter = Servo(SERVO1)
        self.pincher = Servo(SERVO2)
        self.midL = Pin(MID_LEFT, Pin.IN, Pin.PULL_UP)
        self.midR = Pin(MID_RIGHT, Pin.IN, Pin.PULL_UP)
        self.edgeL = Pin(EDGE_LEFT, Pin.IN, Pin.PULL_UP)
        self.edgeR = Pin(EDGE_RIGHT, Pin.IN, Pin.PULL_UP)
        self.distSensor = DistanceSensor(DISTANCE_SDA, DISTANCE_SCL, bus_id=DISTANCE_I2C_ID)
        self.heading = initial_heading

    def _follow_line_step(self, speed, k_p):

        u = k_p * (self.midL.value() - self.midR.value())

        self.motorL.Forward(speed - u)
        self.motorR.Forward(speed + u)

    def turn_left(self):
        # Avoid front sensors being falsely triggered by T-junction
        while self.midL.value() == 1 or self.midR.value() == 1:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)

        # Perform rotation until both front sensors have seen the line
        while self.midR.value() == 0:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)

        # Continue rotation for [ROTATION_ANGULAR_OFFSET] ms to ensure alignment
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)

        # Move forward from junction so that it isn't double-counted
        while self.edgeR.value() == 1:
            self._follow_line_step(ROTATION_SPEED, 0.3 * ROTATION_SPEED)

        self.heading = (self.heading - 1) % 4 # zero (north) loops back to three (west)

    def turn_right(self):
        while self.midL.value() == 1 or self.midR.value() == 1:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        while self.midL.value() == 0:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        while self.edgeR.value() == 1:
            self._follow_line_step(ROTATION_SPEED, 0.3 * ROTATION_SPEED)

        self.heading = (self.heading + 1) % 4 # three (west) loops back down to zero (north)

    def turn_around(self):
        # Turn until at 90 degrees
        while self.edgeR.value() == 0:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        # Finish full 180 turn
        while self.midL.value() == 0:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)

        self.heading = (self.heading + 2) % 4

    def follow_line_for(self, duration_ms, brake=False):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < duration_ms:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        if brake:
            self.motorL.off()
            self.motorR.off()

    def follow_line_until_edge(self, side):
        if side == "left":
            while self.edgeL.value() == 0:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        elif side == "right":
            while self.edgeR.value() == 0:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        else:
            raise ValueError("side must be 'left' or 'right'")

    def follow_line_until_end(self):
        while self.midL.value() == 1 or self.midR.value() == 1:
            self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)

    def follow_line_until_junction(self, side, brake=False, skip=()):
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
                    detected = self.edgeL.value() and self.edgeR.value()
                else:
                    detected = sensor.value()

                if detected:
                    consecutive += 1
                else:
                    consecutive = 0

                if consecutive < 3:
                    self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)

            skipped = index < len(junctions) - 1
            if skipped:
                if junction_side == "both":
                    while self.edgeL.value() or self.edgeR.value():
                        self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
                else:
                    while sensor.value():
                        self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
            elif brake:
                self.brake()

    def brake(self):
        self.motorL.off()
        self.motorR.off()

    def pickup(self, on_rack=True):
        self.brake()
        if on_rack:
            self.lifter.set_angle(30)
        else:
            self.lifter.set_angle(0)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(0)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.lifter.set_angle(40)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

    def putdown(self):
        self.brake()

        self.lifter.set_angle(0)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(30)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.lifter.set_angle(80)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

    def search_rack(self, side: str, rack_n: int, approach_t: int, found_dist_thresh: int) -> int:
        # assuming before first junction of rack area
        if side == "right":
            turn_in = self.turn_right
            turn_out = self.turn_left
        elif side == "left":
            turn_in = self.turn_right
            turn_out = self.turn_left
        else:
            raise ValueError(f"The racks are at {side} side? (expect left/right)")

        for current_junction in range(rack_n):
            self.follow_line_until_junction(side=side, brake=True)
            turn_in()
            self.follow_line_for(approach_t, brake=True)
            distance_mm = self.read_distance(2000)
            found = distance_mm <= found_dist_thresh
            if found:
                return current_junction
            self.turn_around()
            self.follow_line_until_junction("both")
            if current_junction == rack_n - 1:
                turn_out()
            else:
                turn_in()
        return -1

    def read_distance(self, t_window: int): # Returns average distance over time t_window in mm
        total = 0
        readings = 0
        self.distSensor.start()
        try:
            start_time = time.ticks_ms()
            while True:
                last_mm = self.distSensor.read()
                total += last_mm # type: ignore
                readings += 1
                elapsed_ms = time.ticks_diff(time.ticks_ms(), start_time)
                if elapsed_ms >= t_window:
                    break
        finally:
            self.distSensor.stop()

        average_mm = total / readings
        return average_mm

class Servo:
    MIN_DUTY = 1638 # 0°
    MID_DUTY = 4915 # 135°
    MAX_DUTY = 8192 # 270°

    def __init__(self, ServoPin):
        self.servo = PWM(ServoPin)
        self.servo.freq(50)  # 50 Hz for servo

    def set_angle(self, angle):
       if angle < 0:
           angle = 0
       if angle > 90: # Capped at 90 for safety purposes
           angle = 90
 
       duty = int(Servo.MIN_DUTY + (angle / 270) * (Servo.MAX_DUTY - Servo.MIN_DUTY))
       self.servo.duty_u16(duty)

class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT)  # set motor direction pin
        self.pwm = PWM(Pin(PWMPin))  # set motor pwm pin
        self.pwm.freq(1000)  # set PWM frequency
        self.pwm.duty_u16(0)  # set duty cycle - 0=off
        
    def off(self):
        self.pwm.duty_u16(0)
        
    def Forward(self, speed=100):
        bounded_speed = max(0, min(100, speed)) # 0 < speed < 100

        self.mDir.value(0)                     # forward = 0, reverse = 1 motor
        self.pwm.duty_u16(int(65535 * bounded_speed / 100))  # speed range 0-100 motor

    def Reverse(self, speed=100):
        bounded_speed = max(0, min(100, speed))
        
        self.mDir.value(1)
        self.pwm.duty_u16(int(65535 * bounded_speed / 100))

class DistanceSensor:
    def __init__(self, sda_pin, scl_pin, address=0x29, *, bus_id=0):
        freq_hz = 100000
        i2c = I2C(
            bus_id,
            sda=Pin(sda_pin),
            scl=Pin(scl_pin),
            freq=freq_hz,
        )

        time.sleep(0.1)
        devices = i2c.scan()
        detected = address in devices
        if not detected:
            raise RuntimeError(
                f"VL53L0X not found at address {hex(address)} on I2C{bus_id}. "
                f"Check SDA=GP{sda_pin}, SCL=GP{scl_pin}, sensor power, and common GND."
            )

        self.sensor = VL53L0X(i2c, address=address)
        for period_type, period_pclks in zip(self.sensor.vcsel_period_type, (18, 14)):
            calibrated = self.sensor.set_Vcsel_pulse_period(period_type, period_pclks)
            if not calibrated:
                raise RuntimeError(f"VL53L0X {period_type} calibration failed")

    def start(self):
        self.sensor.start()

    def read(self):
        return self.sensor.read()

    def stop(self):
        self.sensor.stop()
