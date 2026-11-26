import time
from machine import Pin, PWM, I2C, ADC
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

MID_LEFT = 16 
MID_RIGHT = 19 
EDGE_LEFT =  17 
EDGE_RIGHT = 20 

SERVO1 = 15 # Lifter, labelled J35 on Pico
SERVO2 = 13 # Pincher, labelled J36 on Pico

DISTANCE_I2C_ID = 1
DISTANCE_SDA = 10
DISTANCE_SCL = 11

HALL_PIN = 28

VREF = 3.3
THRESHOLD_ON = 0.2
THRESHOLD_OFF = 0.2

SAMPLES = 9
SAMPLE_DELAY_MS = 3
LOOP_DELAY_MS = 10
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
        #self.distSensor = DistanceSensor(DISTANCE_SDA, DISTANCE_SCL, bus_id=DISTANCE_I2C_ID)
        self.hallSensor = HallSensor()
        self.heading = initial_heading

        self.hallSensor.calibrate()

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
        print("All sensors black")    
        while self.midL.value() == 0:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)
        print("Mid left on white")
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)
        print("Rotation complete")    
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

    def turn(self, side): # Useful when argument for side is a variable
        if side == 1:
            self.turn_right()
        elif side == -1:
            self.turn_left()

    def follow_line_for(self, duration_ms, brake=False):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < duration_ms:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        if brake:
            self.motorL.off()
            self.motorR.off()

    def follow_line_until_edge(self, side): #-1 for left, 1 for right, 0 for either
        if side == -1:
            while self.edgeL.value() == 0:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        elif side == 1:
            while self.edgeR.value() == 0:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        elif side == 0:
            while self.edgeL.value() == 0 and self.edgeR.value() == 0:
                self._follow_line_step(FORWARD_SPEED, 0.3 * FORWARD_SPEED)
        else:
            raise ValueError("-1 for left, 1 for right, 0 for either")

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

    def reverse_for(self, duration_ms, brake=False):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < duration_ms:
                self.motorL.Reverse(REVERSE_SPEED)
                self.motorR.Reverse(REVERSE_SPEED)
        if brake:
            self.motorL.off()
            self.motorR.off()

    def reverse_until_junction(self, brake=False): # No argument necessary, either side works
        while self.edgeL.value() == 0 and self.edgeR.value() == 0:
            self.motorL.Reverse(REVERSE_SPEED)
            self.motorR.Reverse(REVERSE_SPEED)
        if brake:
            self.motorL.off()
            self.motorR.off()

    ######### BE VERY CAREFUL: SERVO FUNCTIONS BELOW #########
    def sniff(self, on_rack=True):
        self.brake()
        self.pincher.set_angle(10)
        self.lifter.set_angle(35)
        time.sleep(1)
        result = self.hallSensor.read()
        self.lifter.set_angle(40)
        return result


    def pickup(self, on_rack=True):
        print("Picking up box")
        self.brake()
        if on_rack:
            self.lifter.set_angle(40)
        else:
            self.lifter.set_angle(40)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(10)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.lifter.set_angle(45)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)


        if on_rack:
            self.reverse_for(500)

        self.lifter.set_angle(40)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)
        print("Finished picking up box")


    def putdown(self):
        print("Putting down box")
        self.brake()

        self.lifter.set_angle(0)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(35)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.lifter.set_angle(40)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)
        print("Finished putting down box")


    def idle(self):
        print("Moving servos to idle position")
        self.pincher.set_angle(40)
        self.lifter.set_angle(40)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

    ######### BE VERY CAREFUL: SERVO FUNCTIONS ABOVE #########


    def search_rack(self, side: int) -> int:
        # assuming before first junction of rack area
        if side == 1:
            turn_in = self.turn_right
            turn_out = self.turn_left
        elif side == -1:
            turn_in = self.turn_right
            turn_out = self.turn_left
        else:
            raise ValueError(f"The racks are at {side} side? (expect 1/-1)")

        found = 0 
        rack = 0
        self.idle()
        while rack < 6 and found == 0:
            turn_in()
            print(f"Turning in to rack {rack}")
            self.follow_line_for(1500)

            #found = self.hallSensor.read()
            found = 1

            if found != 0:
                self.reverse_for(200)
                self.pickup()
                print(f"Found magnet. Polarity: {found}")

            self.reverse_for(750)
            self.turn_around()
            self.follow_line_until_junction(side)
            if found != 0 or rack == 6:
                turn_out()
            else:
                turn_in()
                self.follow_line_until_junction(side)
                rack += 1

        self.follow_line_for(150)
        while rack > 0:
            self.follow_line_until_junction(-side)
            self.follow_line_for(300)
            rack -= 1
            print(f"Currently at rack {rack}")

        return found

    def deliver_box(self, start_pos, polarity): # +1 for north bay/pole, -1 for south, 0 for upper floor
        if start_pos == polarity:
            self.follow_line_until_edge(-polarity) # ie Left if North, Right if South
            self.turn(-polarity)
            self.follow_line_for(500)
            self.follow_line_until_edge(0) 
            self.reverse_for(200) # Tweak this offset from bay
            self.putdown()
            self.reverse_until_junction()
            self.idle()
            self.turn(polarity)

            self.follow_line_for(500)
            self.follow_line_until_edge(-polarity) # Ignore second bay
            self.follow_line_for(500)

        if start_pos != polarity:
            for i in range(2): # Ignore 2 bays
                self.follow_line_until_edge(polarity)
                self.follow_line_for(400)
            self.turn(polarity)
            self.follow_line_for(1000)
            for i in range(3): # Ignore starting box
                self.follow_line_until_edge(polarity)
                self.follow_line_for(400)

            self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.follow_line_for(1000)
            
            self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.follow_line_for(500)
            self.follow_line_until_edge(0) 
            self.reverse_for(200) # Tweak this offset from bay
            self.putdown()
            self.reverse_until_junction()
            self.idle()
            self.turn(polarity)
            self.follow_line_for(1000)

        if start_pos == 0:
            self.follow_line_for(500)
            self.follow_line_until_edge(0) # Until starting box
            self.follow_line_for(250)
            self.follow_line_until_edge(0)
            self.turn(polarity)
            self.follow_line_for(200)
            self.follow_line_until_edge(0)
            self.follow_line_for(1000) # Left starting box

            self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.follow_line_for(1000)
            
            self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.follow_line_for(500)
            self.follow_line_until_edge(0) 
            self.reverse_for(200) # Tweak this offset from bay
            self.putdown()
            self.reverse_until_junction()
            self.idle() 
            self.turn(polarity)
            self.follow_line_for(1000)

        # Return to starting box either way    
        self.follow_line_until_edge(-polarity)
        self.turn(-polarity)
        self.follow_line_for(1000)
        self.follow_line_until_edge(0)
        self.follow_line_for(300)
        self.follow_line_until_edge(-polarity)
        self.turn(-polarity)
        # Back to start pos, facing NORTH

    def go_to_rack(self, end_pos): # +1 for rack A, -1 for rack B, 0 for upper rack

        if end_pos != 0:
            self.idle()
            self.turn(-end_pos)
            self.follow_line_for(2000) # Left starting box

            self.follow_line_until_edge(end_pos)
            self.turn(end_pos)
            self.follow_line_for(1000)
            for i in range(2): # Ignore 2 bays
                self.follow_line_until_edge(end_pos)
                self.follow_line_for(400)
            self.follow_line_until_edge(end_pos)
            
        elif end_pos == 0:
            self.idle()
            self.follow_line_for(2000)
            self.follow_line_until_edge(0)

    def grabTest(self, side): # Start facing towards correct direction
        self.idle()
        self.follow_line_for(2000)
        self.follow_line_until_edge(side)
        self.turn(side)
        self.follow_line_for(500)
        for i in range(2):
            self.follow_line_until_edge(side)
            self.follow_line_for(500)
        self.follow_line_until_edge(side)
        self.turn(side)
        self.follow_line_for(1500) # CALIBRATE THIS
        polarity = self.sniff(on_rack=True)
        if polarity == 1 or polarity == -1:
            self.idle()
            self.follow_line_for(350)
            self.pickup(on_rack=True)
        self.reverse_for(650)
        self.turn_around()
        self.follow_line_until_edge(0)
        self.turn(-side)
        self.follow_line_for(500)
        self.follow_line_until_edge(-side)
        self.turn(-side)
        self.follow_line_for(300)
        self.follow_line_until_edge(0)
        self.reverse_for(1000) # CALIBRATE THIS
        self.putdown()
        self.reverse_for(500)
        self.reverse_until_junction()
        self.brake()
        self.idle()
        self.turn(side)
        self.follow_line_for(500)
        self.follow_line_until_edge(-side)
        self.follow_line_for(500)
        self.follow_line_until_edge(-side)
        self.turn(-side)
        self.follow_line_for(1000)
        self.follow_line_until_edge(0)
        self.follow_line_for(750)
        self.brake()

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

class HallSensor:
    def __init__(
        self,
        pin=HALL_PIN,
        *,
        vref=VREF,
        threshold_on=THRESHOLD_ON,
        threshold_off=THRESHOLD_OFF,
        samples=SAMPLES,
        sample_delay_ms=SAMPLE_DELAY_MS,
    ):
        self.adc = ADC(Pin(pin))
        self.vref = vref
        self.on_counts = int(threshold_on / vref * 65535)
        self.off_counts = int(threshold_off / vref * 65535)
        self.samples = samples
        self.sample_delay_ms = sample_delay_ms
        self.baseline = None
        self.state = 0

    def read_filtered(self):
        values = []
        for _ in range(self.samples):
            values.append(self.adc.read_u16())
            time.sleep(self.sample_delay_ms / 1000)

        values.sort()
        print(values)
        return values[len(values) // 2]

    def calibrate(self):
        print("Remove magnets from sensor.")
        time.sleep(2)

        readings = [self.read_filtered() for _ in range(30)]
        self.baseline = sum(readings) / len(readings)
        self.state = 0

        print("Baseline ADC:", self.baseline)
        print("Calibration complete.")
        return self.baseline

    def _classify(self, delta):
        if self.state == 1 and delta > self.off_counts:
            return 1
        if self.state == -1 and delta < -self.off_counts:
            return -1
        if delta > self.on_counts:
            return 1
        if delta < -self.on_counts:
            return -1
        return 0

    def read(self):
        if self.baseline is None:
            raise RuntimeError("calibrate() must be called before read()")

        raw = self.read_filtered()
        delta = raw - self.baseline
        self.state = self._classify(delta)
        return self.state