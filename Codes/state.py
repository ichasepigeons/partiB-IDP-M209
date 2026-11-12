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
    time_end = time.time() + 0.5
    while time.time() < time_end:
        motorL.Forward(speed=30)
        motorR.Forward(speed=30)

    # Perform the rotation until midR detects line
    while midR.value() == 0: 
        motorL.Reverse(speed=50)
        motorR.Forward(speed=50)
    while edgeL.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    heading = (heading - 1) % 4

def rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading):
    # Move forward for 0.5 seconds to handle sensor offset
    time_end = time.time() + 0.5
    while time.time() < time_end:
        motorL.Forward(speed=30)
        motorR.Forward(speed=30)

    while midL.value() == 0: 
        motorL.Forward(speed=50)
        motorR.Reverse(speed=50)
    while edgeR.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    heading = (heading + 1) % 4

def lineTest(motorL, motorR, midL, midR, edgeL, edgeR):
    heading = EAST

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    time_end = time.time() + 2
    while time.time() < time_end:
        follow_line(motorL, motorR, midL, midR)
    
    # Now we leave starting box

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)

    # We completed the rotation

    for i in range(2):
        while edgeL.value() == 0:
            follow_line(motorL, motorR, midL, midR)
        time_end = time.time() + 2
        while time.time() < time_end:
            follow_line(motorL, motorR, midL, midR)

    # Gone past the two loading bays

    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)

    while midL.value() == 1 or midR.value() == 1:
        follow_line(motorL, motorR, midL, midR)
    time.sleep(2)

    # Simulated loading

    while edgeL.value() == 0 and edgeR.value() == 0:
        follow_line_reverse(motorL, motorR, midL, midR)
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)

    # Left the rack in reverse

    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    time_end = time.time() + 2
    while time.time() < time_end:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)

    # Skipped first bay

    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    time_end = time.time() + 1
    while time.time() < time_end:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0 and edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    time.sleep(2)

    # 'Dropped off' load

    time_end = time.time() + 1
    while time.time() < time_end:
        follow_line_reverse(motorL, motorR, midL, midR)
    while edgeL.value() == 0 and edgeR.value() == 0:
        follow_line_reverse(motorL, motorR, midL, midR)

    # Left the bay in reverse
    
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    time_end = time.time() + 2
    while time.time() < time_end:
        follow_line(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line(motorL, motorR, midL, midR)

    # Reached L turn again 

    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    while edgeL.value() == 0:
        follow_line(motorL, motorR, midL, midR)
    time_end = time.time() + 2
    while time.time() < time_end:
        follow_line(motorL, motorR, midL, midR)

    # Back to start pos