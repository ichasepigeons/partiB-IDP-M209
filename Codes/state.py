from machine import Pin, PWM
from motor import Motor
from pid import follow_line
from pid import follow_line_reverse
import time

NORTH = 0
EAST = 1
SOUTH = 2
WEST = 3

def rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading):
    # Move forward for 0.5 seconds to handle sensor offset
    time_start = time.ticks_ms()    
    while time.ticks_diff(time.ticks_ms(), time_start) < 50:
        motorL.Forward(speed=50)
        motorR.Forward(speed=50)

    # Perform the rotation until midR detects line
    while midL.value() or midR.value(): 
        motorL.Reverse(speed=50)
        motorR.Forward(speed=50)
    while midR.value() == 0: 
        motorL.Reverse(speed=50)
        motorR.Forward(speed=50)

    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 100:
        motorL.Reverse(speed=50)
        motorR.Forward(speed=50)

    while edgeL.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    heading = (heading - 1) % 4

def rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading):
    # Move forward for 0.5 seconds to handle sensor offset
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 50:
        motorL.Forward(speed=50)
        motorR.Forward(speed=50)

    while midL.value() or midR.value(): 
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)
    while midL.value() == 0: 
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)

    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 100:
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)


    while edgeR.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    heading = (heading + 1) % 4

def turn_around(motorL, motorR, midL, midR, edgeL, edgeR, heading):

    while edgeR.value() == 0:
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)
    while midL.value() == 0:
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)

    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 200:
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)

    heading = (heading + 2) % 4

def lineTest(motorL, motorR, midL, midR, edgeL, edgeR):
    print("Starting lineTest")

    heading = EAST

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)

    print("Saw starting box border")

    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 2000:
        follow_line(motorL, motorR, midL, midR)

    print("Cooldown ended")

    # Now we leave starting box

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)

    print("Saw first junction")
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turn")
    # We completed the rotation

    for i in range(2):
        while edgeL.value() == 0:
            follow_line(motorL, motorR, midL, midR)
        print(f"Saw loading bay {i+1}")
        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
            follow_line(motorL, motorR, midL, midR)

    # Gone past the two loading bays

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    print("Turning towards rack")
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turn")

    while midL.value() == 1 or midR.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    print("Saw rack")
    motorL.off()
    motorR.off()
    print("Turned motors off")
    time.sleep(2)
    print("Awake now, starting reverse")

    # Simulated loading

    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
        follow_line_reverse(motorL, motorR, midL, midR)
    print("Finished reverse")
    turn_around(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turning around")
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    print("Reached junction")
    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turn right")

    # Left the rack in reverse

    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    print("Saw bay 1")
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    print("Saw bay 2, turning right")
    # Skipped first bay

    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turn right, starting cooldown")
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 800:
        follow_line(motorL, motorR, midL, midR)
    print("Cooldown ended, continuing forward")
    while edgeR.value() == 0 and edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    print("Reached bay, dropping off package")
    motorL.off()
    motorR.off()
    print("Turned motors off")
    time.sleep(2)

    # 'Dropped off' load

    '''
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 250:
        follow_line_reverse(motorL, motorR, midL, midR)
    while edgeL.value() == 0:
        follow_line_reverse(motorL, motorR, midL, midR)
    '''
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 250:
        motorL.Reverse(speed=50)
        motorR.Reverse(speed=50)
    while edgeL.value() == 0:
        motorL.Reverse(speed=50)
        motorR.Reverse(speed=50)

    print("Reached junction")
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    print("Finished turn left")

    # Left the bay in reverse
    
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 1500:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)

    # Reached L turn again 

    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 2000:
        follow_line(motorL, motorR, midL, midR)

    while edgeL.value() == 0 or edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    # Back to start pos

def checkBoxes(motorL, motorR, midL, midR, edgeL, edgeR):
    heading = NORTH
    junction = 0
    polarity = False
    while junction < 6 and polarity == False:
        print(f"Going to Junction {junction + 1}")

        while edgeR.value() == 0:
            follow_line(motorL, motorR, midL, midR)
            
        rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
        while midL.value() == 1 or midR.value() == 1:
            follow_line(motorL, motorR, midL, midR)
        print("Saw rack")
        motorL.off()
        motorR.off()
        print("Turned motors off")
        time.sleep(2)

        # CHECK FOR BOX POLARITY HERE
        polarity = True

        time_start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
            motorL.Reverse(speed=50)
            motorR.Reverse(speed=50)
        print("Finished reverse")
        turn_around(motorL, motorR, midL, midR, edgeL, edgeR, heading)
        print("Finished turning around")
        while edgeR.value() == 0:
            follow_line(motorL, motorR, midL, midR)
        print("Reached junction")

        if polarity == False: 
            junction += 1
            rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
            print("Finished turn right")
            while edgeR.value() == 1:
                follow_line(motorL, motorR, midL, midR)

    # We "picked up" a box, now we exit rack area
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)

    while junction > 0:
        while edgeL.value() == 0:
            follow_line(motorL, motorR, midL, midR)
        while edgeR.value() == 0:
            follow_line(motorL, motorR, midL, midR)

        print(f"left Junction {junction+1}")
        junction -= 1

    print("Exited rack area")
