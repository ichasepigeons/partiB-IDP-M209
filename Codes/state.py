import time
from functions import on_black, on_white
from robot import EAST, Robot


def lineTest(motorL, motorR, midL, midR, edgeL, edgeR,
             servo_clamp, servo_lift, dist_sensor,
             initial_heading=EAST, debug=False):
    print("Starting lineTest")
    robot = Robot(
        motorL, motorR, midL, midR, edgeL, edgeR,
        servo_clamp, servo_lift, dist_sensor,
        initial_heading=initial_heading,
        debug=debug,
    )

    robot.follow_line_until_edge("left")
    print("Saw starting box border")
    robot.follow_line_for(2000)
    print("Cooldown ended")

    # Now we leave starting box
    robot.follow_line_until_edge("left")
    print("Saw first junction")
    robot.rotate_left()
    print("Finished turn")

    for i in range(2):
        robot.follow_line_until_edge("left")
        print(f"Saw loading bay {i+1}")
        robot.follow_line_for(1000)

    # Gone past the two loading bays
    robot.follow_line_until_edge("left")
    print("Turning towards rack")
    robot.rotate_left()
    print("Finished turn")

    while on_white(midL) or on_white(midR):
        robot.follow_line_forward_step()
    print("Saw rack")
    motorL.off()
    motorR.off()
    print("Turned motors off")
    time.sleep(2)
    print("Awake now, starting reverse")

    # Simulated loading
    robot.follow_line_for(1000, reverse=True)
    print("Finished reverse")
    robot.turn_around()
    print("Finished turning around")
    robot.follow_line_until_edge("right")
    print("Reached junction")
    robot.rotate_right()
    print("Finished turn right")

    # Left the rack in reverse
    robot.follow_line_until_edge("right")
    print("Saw bay 1")
    robot.follow_line_for(1000)
    robot.follow_line_until_edge("right")
    print("Saw bay 2, turning right")

    robot.rotate_right()
    print("Finished turn right, starting cooldown")
    robot.follow_line_for(800)
    print("Cooldown ended, continuing forward")
    while on_black(edgeR) and on_black(edgeL):
        robot.follow_line_forward_step()
    print("Reached bay, dropping off package")
    motorL.off()
    motorR.off()
    print("Turned motors off")
    time.sleep(2)

    # 'Dropped off' load
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 250:
        motorL.Reverse(speed=50)
        motorR.Reverse(speed=50)
    while on_black(edgeL):
        motorL.Reverse(speed=50)
        motorR.Reverse(speed=50)

    print("Reached junction")
    robot.rotate_left()
    print("Finished turn left")

    # Left the bay in reverse
    robot.follow_line_for(1500)
    robot.follow_line_until_edge("right")

    # Reached L turn again
    robot.rotate_right()
    robot.follow_line_for(2000)

"""
    rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 2000:
        follow_line_forward_step(motorL, motorR, midL, midR)

    while edgeL.value() == 0 or edgeR.value() == 0:
        follow_line_forward_step(motorL, motorR, midL, midR)
    time_start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), time_start) < 1000:
        follow_line_forward_step(motorL, motorR, midL, midR)
    while edgeR.value() == 0:
        follow_line_forward_step(motorL, motorR, midL, midR)
    # Back to start pos

def checkBoxes(motorL, motorR, midL, midR, edgeL, edgeR):
    heading = NORTH
    junction = 0
    polarity = False
    while junction < 6 and polarity == False:
        print(f"Going to Junction {junction + 1}")

        while edgeR.value() == 0:
            follow_line_forward_step(motorL, motorR, midL, midR)
            
        rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
        while midL.value() == 1 or midR.value() == 1:
            follow_line_forward_step(motorL, motorR, midL, midR)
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
            follow_line_forward_step(motorL, motorR, midL, midR)
        print("Reached junction")

        if polarity == False: 
            junction += 1
            rotate_right(motorL, motorR, midL, midR, edgeL, edgeR, heading)
            print("Finished turn right")
            while edgeR.value() == 1:
                follow_line_forward_step(motorL, motorR, midL, midR)

    # We "picked up" a box, now we exit rack area
    rotate_left(motorL, motorR, midL, midR, edgeL, edgeR, heading)

    while junction > 0:
        while edgeL.value() == 0:
            follow_line_forward_step(motorL, motorR, midL, midR)
        while edgeR.value() == 0:
            follow_line_forward_step(motorL, motorR, midL, midR)

        print(f"left Junction {junction+1}")
        junction -= 1

    print("Exited rack area")
    while on_black(edgeL) or on_black(edgeR):
        robot.follow_line_forward_step()
    robot.follow_line_for(1000)
    robot.follow_line_until_edge("right")
    # Back to start pos
"""

def grabTest(motorL, motorR, midL, midR, edgeL, edgeR,
             servo_clamp, servo_lift, dist_sensor,
             initial_heading=EAST, debug=False):
    robot = Robot(
            motorL, motorR, midL, midR, edgeL, edgeR,
            servo_clamp, servo_lift, dist_sensor,
            initial_heading=initial_heading,
            debug=debug,
        )

    robot.follow_line_until_edge("left")
    print("Saw starting box border")
    robot.follow_line_for(2000)
    print("Cooldown ended")

    # Now we leave starting box
    robot.follow_line_until_edge("left")
    print("Saw first junction")
    robot.rotate_left()
    print("Finished turn")

    for i in range(2):
        robot.follow_line_until_edge("left")
        print(f"Saw loading bay {i+1}")
        robot.follow_line_for(1000)

    rack_num = 8
    search_result = robot.search_rack("left", rack_num, 5000, 200)
    if search_result == -1:
        for i in range(rack_num-1):
            robot.follow_line_until_edge("right")
            print(f"passing rack {i+1}")
            robot.follow_line_for(1000)

        for i in range(2):
            robot.follow_line_until_edge("right")
            print(f"Saw loading bay {i+1}")
            robot.follow_line_for(1000)

        robot.follow_line_until_edge("right")
        robot.rotate_right()
        robot.follow_line_for(2000)

    else:
        while on_white(midL) or on_white(midR):
            robot.follow_line_forward_step()
        print("Saw rack")
        motorL.off()
        motorR.off()
        print("Turned motors off")
        time.sleep(1)
        robot.pickup()
        print("picked up payload")
        robot.follow_line_for(5000, reverse=True)
        robot.turn_around()
        robot.follow_line_until_junction("right", stop_motor=True)
        print("reached first junction after picking")
        robot.rotate_right()
        preceding_racks_and_first_bay = ("right",) * (search_result + 1)
        robot.follow_line_until_junction(
            "right", stop_motor=True, skip=preceding_racks_and_first_bay,
        )
        print("saw loading bay")
        robot.rotate_right()
        robot.follow_line_until_junction("both", stop_motor=True)
        print("unloading")
        robot.putdown()
        print("finished unloading")
        robot.follow_line_for(1000, reverse=True)
        robot.follow_line_until_junction("left", stop_motor=True, reverse=True)
        robot.rotate_left()
        robot.follow_line_until_junction("right", stop_motor=True, skip=("right",))
        robot.rotate_right()
        robot.follow_line_for(2000)

    robot.follow_line_until_junction("right", stop_motor=True, skip=("both",))
    print("test completed")
