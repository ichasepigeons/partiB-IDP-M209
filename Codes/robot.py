import time
from machine import Pin, PWM, I2C, ADC, Timer, Timer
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

DISTANCE_I2C_ID = 0
DISTANCE_SDA = 8
DISTANCE_SCL = 9

RED_LED_PIN = 22
YELLOW_LED_PIN = 26
GREEN_LED_PIN = 27

IR_PIN = 14

HALL_PIN = 28

VREF = 3.3
THRESHOLD_ON = 0.08
THRESHOLD_OFF = 0.08

SAMPLES = 9
SAMPLE_DELAY_MS = 3
LOOP_DELAY_MS = 10
###

FORWARD_SPEED = 100
REVERSE_SPEED = 50
ROTATION_SPEED = 100

ROTATION_ANGULAR_OFFSET = 0 # Time in miliseconds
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
        self.leds = LEDController()
        self.motorL = Motor(dirPin=MOTOR3_DIR, PWMPin=MOTOR3_PWM)
        self.motorR = Motor(dirPin=MOTOR4_DIR, PWMPin=MOTOR4_PWM)
        self.lifter = Servo(SERVO1)
        self.pincher = Servo(SERVO2)
        # Inner sensors steer along the line; outer sensors detect junctions.
        self.midL = Pin(MID_LEFT, Pin.IN, Pin.PULL_UP)
        self.midR = Pin(MID_RIGHT, Pin.IN, Pin.PULL_UP)
        self.edgeL = Pin(EDGE_LEFT, Pin.IN, Pin.PULL_UP)
        self.edgeR = Pin(EDGE_RIGHT, Pin.IN, Pin.PULL_UP)
        self.distSensor = DistanceSensor(DISTANCE_SDA, DISTANCE_SCL, bus_id=DISTANCE_I2C_ID)
        self.hallSensor = HallSensor()
        self.led = LEDController()
        self.irSensor = IRSensor(IR_PIN)
        self.heading = initial_heading
        self.rackCleared = {1: False, -1: False} # 1 = rack A, -1 = rack B, BOTTOM RACKS ONLY (for deposit -> search shortcut)
        self.bayFull = {1: False, -1: False} # Keeps track of whether the first bay is full or not. 
        # Bay 2 not tracked since there are 2 boxes of each polarity. 1 = north bay, -1 = south bay
        self.topClearedSide = 0 # 1 = rack A (ie left side), -1 = rack B (ie right side). 0 means didn't search top yet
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

        self.heading = (self.heading + 1) % 4 # three (west) loops back down to zero (north)

    def turn_around_c(self):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)


        # Turn until at 90 degrees
        while self.edgeR.value() == 0:
            self.motorL.Forward(ROTATION_SPEED)
            self.motorR.Reverse(ROTATION_SPEED)
        while self.edgeR.value() == 1:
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

        self.brake()

        self.heading = (self.heading + 2) % 4

    def turn_around_cc(self):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)


        # Turn until at 90 degrees
        while self.edgeL.value() == 0:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)
        while self.edgeL.value() == 1:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)


        # Finish full 180 turn
        while self.midR.value() == 0:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < ROTATION_ANGULAR_OFFSET:
            self.motorL.Reverse(ROTATION_SPEED)
            self.motorR.Forward(ROTATION_SPEED)

        self.brake()

        self.heading = (self.heading + 2) % 4

    def turn_around(self, direction = 1):
        if direction == 1:
            self.turn_around_c()
        elif direction == -1:
            self.turn_around_cc()


    def turn(self, side, clear_junction=True): # Useful when argument for side is a variable
        if side == 1:
            self.turn_right()
        elif side == -1:
            self.turn_left()

        # Move forward from junction so that it isn't double-counted
        if clear_junction:
            while self.edgeR.value() == 1 or self.edgeL.value() == 1:
                self._follow_line_step(ROTATION_SPEED, 0.3 * ROTATION_SPEED)

        self.brake()

    def follow_line_for(self, duration_ms, brake=False, speed=FORWARD_SPEED):
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < duration_ms:
                self._follow_line_step(speed, 0.3 * speed)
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
    def sniff(self, bottom_floor=True):
        self.brake()
        self.pincher.set_angle(6)

        if bottom_floor: # Height of sensor must change to match height of box
            self.lifter.set_angle(35)
            time.sleep(SERVO_SETTLE_OFFSET/1000)
        else:
            self.lifter.set_angle(20)
            time.sleep(SERVO_SETTLE_OFFSET/1000)
            self.lifter.set_angle(0)
            time.sleep(SERVO_SETTLE_OFFSET/1000)


        time.sleep(0.5)
        result = self.hallSensor.read()
        self.leds.show_polarity(result)
        print(result)
        self.brake()
        self.lifter.set_angle(10 + 30*bottom_floor) # 40 if bottom floor, 10 if top floor 
        return result

    def pickup(self, bottom_floor=True):
        print("Picking up box")
        self.brake()
        if bottom_floor:
            self.lifter.set_angle(40)
        else:
            self.lifter.set_angle(25)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(13)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        if bottom_floor:
            self.lifter.set_angle(45)
            time.sleep(SERVO_SETTLE_OFFSET / 1000)

        if bottom_floor==False:
            self.lifter.set_angle(30)
            time.sleep(SERVO_SETTLE_OFFSET / 1000)
            self.lifter.set_angle(40)
            time.sleep(SERVO_SETTLE_OFFSET / 1000)

        if bottom_floor:
            self.reverse_for(500)

        self.lifter.set_angle(50)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)
        self.lifter.set_angle(55)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)
        self.lifter.set_angle(60)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        print("Finished picking up box")


    def putdown(self):
        print("Putting down box")
        self.brake()

        self.lifter.set_angle(0)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.pincher.set_angle(32)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

        self.lifter.set_angle(50)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)
        self.leds.show_polarity(0)
        print("Finished putting down box")


    def idle(self):
        print("Moving servos to idle position")
        self.pincher.set_angle(32)
        self.lifter.set_angle(50)
        time.sleep(SERVO_SETTLE_OFFSET / 1000)

    ######### BE VERY CAREFUL: SERVO FUNCTIONS ABOVE #########



    def slow_approach(self, target_dist=100, speed = 40, timeout = 1000):
        distance = self.read_distance(20) 
        time_start = time.ticks_ms()
        while distance > target_dist and time.ticks_diff(time.ticks_ms(), time_start) < timeout: # type: ignore
                self._follow_line_step(speed, 0.3 * speed)
                distance = self.read_distance(20) 
                print(distance)
        self.brake()

    def handle_leds(self, polarity):
        if polarity == 1: # North pole
            self.led.red_on()
        elif polarity == -1: # South pole
            self.led.green_on()
        elif polarity == 0: # No magnetic box held
            self.led.red_off()
            self.led.green_off()

    def search_bottom_rack(self, side: int):
        # assuming before first junction of rack area
        polarity = 0 
        rack = 0
        while rack < 6 and polarity == 0:
            self.brake()
            self.idle()
            self.turn(side)
            print(f"Turning in to rack {rack}")
            self.follow_line_for(1000) # CALIBRATE THIS
            self.slow_approach(target_dist=103)
                    
            polarity = self.sniff()
            print(polarity)
            self.handle_leds(polarity)

            if polarity == 1 or polarity == -1:
                self.idle()
                self.slow_approach(target_dist=48)
                self.pickup()

            self.reverse_for(350)
            self.brake()
            self.turn_around()
            self.follow_line_until_edge(-side)
            self.brake()

            if polarity != 0 or rack == 5:
                self.turn(-side)
                break
            else:
                self.turn(side)
                #self.follow_line_for(100)
                self.follow_line_until_edge(side)
                rack += 1

        self.follow_line_for(300)
        while rack > 0:
            self.follow_line_until_edge(-side)
            self.follow_line_for(300)
            rack -= 1
            print(f"Currently at rack {rack}")

        self.rackCleared[side] = True
        return polarity

    def top_shelf_sequence(self, side): # Sequence for approaching, detecting, & picking up box. +1 for Rack A, -1 for rack B
        polarity = 0

        self.follow_line_for(750) # CALIBRATE THIS
        self.brake()
        time.sleep(0.3)
        print(f"DONE MOVING, Distance = {self.read_distance(20)}")
        if self.read_distance(20) < 215: #type: ignore CALIBRATE THIS
            self.slow_approach(target_dist=112, timeout=750)
            polarity = self.sniff(False)
            print(polarity)
            self.handle_leds(polarity)

            if polarity == 1 or polarity == -1:
                self.idle()
                self.slow_approach(target_dist=48)
                self.pickup(False)
                self.topClearedSide = side
        if polarity != 0:
            self.reverse_for(450)
        self.reverse_for(350) # Reverse sequence should be performed whether box is picked up or not
        self.brake()
        self.turn_around(side)
        self.follow_line_until_edge(side)
        self.brake()

        return polarity


    def search_top_rack(self): 
        polarity = 0 
        rack = 0
        while rack < 6 and polarity == 0:
            self.idle()
            self.turn(1)

            polarity = self.top_shelf_sequence(-1)

            if polarity != 0: # If box already found, turn left and leave
                self.turn(-1)
                break

            self.idle()
            self.brake()

            polarity = self.top_shelf_sequence(1)

            # Continue inwards if not found yet, turn to leave if found
            if polarity != 0 or rack == 5:
                self.turn(1)
                break
            else:
                self.turn(-1)
                self.brake()
                #self.follow_line_for(100)
                self.follow_line_until_edge(1)
                self.brake()
                rack += 1

        self.follow_line_for(300)
        while rack > 0:
            self.follow_line_until_edge(-1)
            self.follow_line_for(300)
            rack -= 1
            print(f"Currently at rack {rack}")

        self.brake()
        return polarity

    def search_top_rack_side(self, side): # +1 for rack A, -1 for rack B (rack B is on the right this time)
        polarity = 0 
        rack = 0
        while rack < 5: # Searches in reverse to save time since front-search was done beforehand
            self.follow_line_for(300)
            self.follow_line_until_edge(side)
            rack += 1
            print(f"Currently at rack {rack}")
        self.brake() # Should be at rack 5 now

        while rack >= 0 and polarity == 0: 
            if rack == 5:
                self.turn(-side)
            else:
                self.turn(side)
            self.idle()
            polarity = self.top_shelf_sequence(side)        
            self.turn(side)
            if rack > 0 and polarity == 0: # Shouldn't pass the final line before function ends
                self.follow_line_until_edge(side)
            else:
                break # Skip rest of search sequence if box is found
            self.brake()
            rack -= 1

        self.follow_line_for(300)
        while rack > 0: # Exit sequence
            self.follow_line_until_edge(-1)
            self.follow_line_for(300)
            rack -= 1
            print(f"Currently at rack {rack}")

        self.brake()
        return polarity 
    
    def deposit_sequence(self):
        self.follow_line_for(300)
        self.follow_line_until_edge(0)
        self.reverse_for(1265) # CALIBRATE THIS
        self.putdown()
        self.handle_leds(0)
        self.reverse_for(500)
        self.reverse_until_junction()
        self.brake()
        self.idle()

    def deliver_box(self, start_pos, polarity, proceed = False): # +1 for north bay/pole, -1 for south, 0 for upper floor. Proceed brings robot to rack near bay instead of starting box
        if polarity == 0: # Error: no box found. Go back to startpos. Should not normally be necessary
            if start_pos == 0:
                self.follow_line_for(500)
                self.follow_line_until_edge(0) # Until starting box
                self.follow_line_for(250)
                self.follow_line_until_edge(0)
                self.turn(polarity, clear_junction=False) # We want to be centred on starting box
                self.turn(polarity, clear_junction=False)
            else:
                for i in range(2): # Ignore 2 bays
                    self.follow_line_until_edge(polarity)
                    self.follow_line_for(400)
                self.follow_line_until_edge(polarity)
                self.turn(polarity)
                self.follow_line_for(1000)
                self.follow_line_until_edge(0)
                self.follow_line_for(250)
                self.follow_line_until_edge(0)
                self.turn(-polarity, clear_junction=False)
            return 0

        if start_pos == polarity:
            self.follow_line_until_edge(-polarity) # ie Left if North, Right if South
            if self.bayFull[polarity] == True: # Skip bay 1 if full
                self.follow_line_for(500)
                self.follow_line_until_edge(-polarity)
            self.turn(-polarity) # These will execute identically regardless
            self.deposit_sequence()
            self.turn(polarity)
            self.follow_line_for(500)
            if self.bayFull[polarity] == False: # Skip bay 2 if didn't deliver there
                self.follow_line_until_edge(-polarity)
                self.follow_line_for(500)

        elif start_pos == 0: # If we're coming in from top floor
            self.follow_line_for(500)
            self.follow_line_until_edge(0) # Until starting box
            self.follow_line_for(250)
            self.follow_line_until_edge(0)
            self.turn(polarity)
            self.follow_line_for(150)
            self.follow_line_until_edge(0)
            self.follow_line_for(1000) # Left starting box

        else: # If we're coming in from the opposite-side bottom rack
            for i in range(2): # Ignore 2 bays
                self.follow_line_until_edge(polarity)
                self.follow_line_for(400)
            self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.follow_line_for(1000)
            for i in range(3): # Ignore starting box
                self.follow_line_until_edge(polarity)
                self.follow_line_for(400) # Left starting box

        if start_pos != polarity: # As long as you're coming from starting box, the following parts are identical
            self.follow_line_until_edge(polarity) 
            self.turn(polarity)
            self.follow_line_for(1000) # We have reached delivery bay area
            
            self.follow_line_until_edge(polarity)
            if self.bayFull[polarity] == False:
                self.follow_line_for(500)
                self.follow_line_until_edge(polarity)
            self.turn(polarity)
            self.deposit_sequence()

            if proceed == True: # Shortcut, brings robot to rack A/B instead of starting box
                self.turn(-polarity)
                if self.bayFull[polarity] == True: # Skips bay 1 if we deposited into bay 2
                    self.follow_line_for(500)
                    self.follow_line_until_edge(polarity)
                self.follow_line_for(500)
                self.follow_line_until_edge(polarity) # We have reached rack
            if proceed == False: # Takes robot out of loading bay area
                self.turn(polarity)
                if self.bayFull[polarity] == False: # Skips bay 2 if we didn't deposit there
                    self.follow_line_for(500)
                    self.follow_line_until_edge(-polarity)
                self.follow_line_for(500) # Ready to move towards starting box

        if proceed == False: # Return to starting box if our destination isn't rack A or B
            self.follow_line_until_edge(-polarity)
            self.turn(-polarity)
            self.follow_line_for(1000)
            self.follow_line_until_edge(0)
            self.follow_line_for(300)
            self.follow_line_until_edge(-polarity)
            self.turn(-polarity, clear_junction=False) # We want to be centred on starting box
            # Back to start pos, facing NORTH

        self.bayFull[polarity] = True # Update at the very end since old state is useful for pathfinding logic

    def go_to_rack(self, end_pos): # +1 for rack A, -1 for rack B, 0 for upper rack

        if end_pos != 0:
            self.idle()
            self.turn(-end_pos)
            self.follow_line_for(2000) # Left starting box
            self.leds.blink_yellow()

            self.follow_line_until_edge(end_pos)
            self.turn(end_pos)
            self.follow_line_for(1000)
            for i in range(2): # Ignore 2 bays
                self.follow_line_until_edge(end_pos)
                self.follow_line_for(400)
            self.follow_line_until_edge(end_pos)
            
        elif end_pos == 0:
            self.idle()
            self.brake()
            self.irSensor.wait_light()
            self.follow_line_for(2000)
            self.leds.blink_yellow()
            self.follow_line_until_edge(0)
            self.brake()

    def competition_1(self): # B bottom -> A bottom -> Top -> Top
        time_start = time.ticks_ms()
        # Reset state
        self.heading = NORTH
        self.rackCleared = {1: False, -1: False}
        self.bayFull = {1: False, -1: False}
        self.topClearedSide = 0

        self.go_to_rack(-1) # rack B
        polarity = self.search_bottom_rack(-1)
        if polarity == 1:
            self.deliver_box(-1, (polarity if polarity else None), proceed=True) # continue to rack A without returning to start
            polarity = self.search_bottom_rack(1)

            self.deliver_box(1, polarity)
        elif polarity == -1:
            self.deliver_box(-1, -1)
            self.go_to_rack(1) # go to rack A from starting box
            polarity = self.search_bottom_rack(1)
            self.deliver_box(1, polarity)

        # THE HALFWAY MARK HAS BEEN ATTAINED. 2/4 boxes

        self.go_to_rack(0)
        polarity = self.search_top_rack()
        self.deliver_box(0, polarity)
        self.go_to_rack(0)
        polarity = self.search_top_rack_side(-self.topClearedSide) # Only search the rack on the top floor that we didn't take a box from yet
        self.deliver_box(0, polarity)

        if time.ticks_diff(time.ticks_ms(), time_start) < 4 * 60 * 1000: # if less than 4 minutes were spent
            self.competition_1() # Recursively call competition_1 if there's time left 

    def competition_2(self): # Top -> wherever it deposits -> other bottom (if on the way) OR top again -> top again OR other bottom
        # Best case: Top north -> bottom A north -> starting box -> top south -> bottom B south -> end
        # Worst case: Top north -> bottom A south -> bottom B north -> deliver to north -> starting box -> top south -> deliver to south -> end
        # Reset state
        time_start = time.ticks_ms()
        self.heading = NORTH
        self.rackCleared = {1: False, -1: False}
        self.bayFull = {1: False, -1: False}
        self.topClearedSide = 0

        self.go_to_rack(0)
        polarity = self.search_top_rack()
        self.deliver_box(0, polarity, proceed=True) # continue searching rack at delivered location regardless
        start_pos = polarity
        polarity = self.search_bottom_rack(polarity)
        self.deliver_box(start_pos, polarity, proceed = (not self.rackCleared[polarity])) # proceed again if we're at an unsearched rack
        if not self.rackCleared[polarity]: # if the rack we're at hasn't been searched yet
            start_pos = polarity
            polarity = self.search_bottom_rack(polarity)
            self.deliver_box(start_pos, polarity) # return to starting box here
            self.go_to_rack(0)
            polarity = self.search_top_rack_side(-self.topClearedSide)
            self.deliver_box(0, polarity)
        else:
            self.go_to_rack(0) # Go to top rack as 3rd box in this scenario
            polarity = self.search_top_rack_side(-self.topClearedSide)
            while polarity == 0:
                self.turn(1, clear_junction=False)
                self.turn(1, clear_junction=False)
                polarity = self.search_top_rack_side(-self.topClearedSide)
            self.deliver_box(0, polarity, proceed=True) # Since the last 2 boxes were the same pole, guaranteed to go to unsearched rack for delivery
            start_pos = polarity
            polarity = self.search_bottom_rack(polarity)
            self.deliver_box(start_pos, polarity)

        if time.ticks_diff(time.ticks_ms(), time_start) < 230 * 1000: # if 70 secs remain
            self.heading = NORTH
            self.rackCleared = {1: False, -1: False}
            self.bayFull = {1: False, -1: False}
            self.topClearedSide = 0
            self.go_to_rack(0) # Go for one more box if 60 seconds remain
            polarity = self.search_top_rack()
            self.deliver_box(0, polarity, proceed=False) 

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

# Set up the VL53L0X distance sensor and return distances in millimetres.
class DistanceSensor:
    def __init__(self, sda_pin, scl_pin, address=0x29, *, bus_id=0):
        # Use the supplied GPIO numbers for the 100 kHz I2C bus.
        freq_hz = 100000
        i2c = I2C(
            bus_id,
            sda=Pin(sda_pin),
            scl=Pin(scl_pin),
            freq=freq_hz,
        )

        # Give the sensor time to power up, then check that it responds.
        time.sleep(0.1)
        devices = i2c.scan()
        detected = address in devices
        if not detected:
            raise RuntimeError(
                f"VL53L0X not found at address {hex(address)} on I2C{bus_id}. "
                f"Check SDA=GP{sda_pin}, SCL=GP{scl_pin}, sensor power, and common GND."
            )

        self.sensor = VL53L0X(i2c, address=address)
        # Set the laser pulse periods for the pre-range and final-range steps.
        for period_type, period_pclks in zip(self.sensor.vcsel_period_type, (18, 14)):
            calibrated = self.sensor.set_Vcsel_pulse_period(period_type, period_pclks)
            if not calibrated:
                raise RuntimeError(f"VL53L0X {period_type} calibration failed")

    def start(self):
        # Start continuous measurements before taking a series of readings.
        self.sensor.start()

    def read(self):
        # Wait for the next measurement and return its distance in mm.
        # The driver raises TimeoutError if the sensor does not respond in time.
        return self.sensor.read()

    def stop(self):
        # Stop continuous measurements when the caller has finished reading.
        self.sensor.stop()

# Detect magnetic polarity from the Hall sensor voltage relative to a baseline.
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
        # Thresholds are supplied in volts, but ADC readings use 0 to 65535.
        self.on_counts = int(threshold_on / vref * 65535)
        self.off_counts = int(threshold_off / vref * 65535)
        self.samples = samples
        self.sample_delay_ms = sample_delay_ms
        self.baseline = None
        # 1 = north, -1 = south, 0 = no magnet detected.
        self.state = 0

    def read_filtered(self):
        # Take several ADC readings and return the middle value to reduce noise.
        values = []
        for _ in range(self.samples):
            values.append(self.adc.read_u16())
            time.sleep(self.sample_delay_ms / 1000)

        values.sort()
        print(values)
        return values[len(values) // 2]

    def calibrate(self):
        # Measure the resting voltage with no magnet near the sensor.
        print("Remove magnets from sensor.")
        time.sleep(2)

        # Average 30 filtered readings to set the zero-field baseline.
        readings = [self.read_filtered() for _ in range(30)]
        self.baseline = sum(readings) / len(readings)
        self.state = 0

        print("Baseline ADC:", self.baseline)
        print("Calibration complete.")
        return self.baseline

    def _classify(self, delta):
        # Keep the current polarity while the signal exceeds its off threshold.
        # Separate on/off thresholds allow hysteresis when configured differently.
        if self.state == 1 and delta > self.off_counts:
            return 1
        if self.state == -1 and delta < -self.off_counts:
            return -1
        # A positive change gives north, a negative change gives south.
        if delta > self.on_counts:
            return 1
        if delta < -self.on_counts:
            return -1
        return 0

    def read(self):
        # Calibrate first so that voltage changes can be compared with no magnet.
        if self.baseline is None:
            raise RuntimeError("calibrate() must be called before read()")

        raw = self.read_filtered()
        delta = raw - self.baseline
        # Save the result so the next reading can use the previous polarity.
        self.state = self._classify(delta)
        return self.state

class LEDController:

    def __init__(self, active_high=True):
        self._on = int(active_high)
        self._off = 1 - self._on
        self._red = Pin(RED_LED_PIN, Pin.OUT, value=self._off)
        self._yellow = Pin(YELLOW_LED_PIN, Pin.OUT, value=self._off)
        self._green = Pin(GREEN_LED_PIN, Pin.OUT, value=self._off)
        self._timer = Timer()
        self._blinking = False

    def red_on(self):
        self._red.value(self._on)

    def red_off(self):
        self._red.value(self._off)

    def yellow_on(self):
        self._stop_blink()
        self._yellow.value(self._on)

    def yellow_off(self):
        self._stop_blink()
        self._yellow.value(self._off)

    def green_on(self):
        self._green.value(self._on)

    def green_off(self):
        self._green.value(self._off)

    def _stop_blink(self):
        if self._blinking:
            self._blinking = False
            self._timer.deinit()

    def _toggle_yellow(self, timer):
        if self._blinking:
            self._yellow.toggle()

    def blink_yellow(self):
        if self._blinking:
            return
        self._yellow.value(self._on)
        self._blinking = True
        self._timer.init(period=500, mode=Timer.PERIODIC, callback=self._toggle_yellow)

    def show_polarity(self, polarity):
        self.red_off()
        self.green_off()
        if polarity == 1:
            self.red_on()
        elif polarity == -1:
            self.green_on()

    def all_off(self):
        self.yellow_off()
        self.red_off()
        self.green_off()

    def status(self):
        """Current GPIO output levels and timer state, available from the REPL."""
        return {
            "red_gpio": self._red.value(),
            "yellow_gpio": self._yellow.value(),
            "green_gpio": self._green.value(),
            "active_level": self._on,
            "yellow_blinking": self._blinking,
        }

# Watch the digital IR receiver for the changing signal from the traffic light.
class IRSensor:
    def __init__(self, pin):
        # Keep the input high when the receiver is not pulling the pin low.
        self.pin = Pin(pin, Pin.IN, Pin.PULL_UP)

    def wait_light(self, timeout_ms=10000, min_edges=6):
        # Wait up to timeout_ms for high, then start a new timeout to wait for low.
        # Return 1 on low in the second stage, or 0 if that stage times out.
        # An input held low returns 1 after the first stage times out.
        # min_edges is accepted for compatibility but is not used here.
        start = time.ticks_ms()
        while self.pin.value() == 0 and time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            pass
        start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            current = self.pin.value()
            if not current:
                return 1
        return 0