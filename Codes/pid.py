def follow_line(motor1, motor2, input1, input2):
    k_p = 30.0

    # Poll the value
    left_sensor = input1.value()
    right_sensor = input2.value()
    err = left_sensor - right_sensor # positive when too far to the right

    u = k_p * err

    motor1.Forward(speed=int(100 - u))
    motor2.Forward(speed=int(100 + u))

    #print(f"{left_sensor}, {right_sensor}, {u}, {int(50 - u)}, {int(50 + u)}")

def follow_line_reverse(motor1, motor2, input1, input2):
    k_p = 15.0

    # Poll the value
    left_sensor = input1.value()
    right_sensor = input2.value()
    err = left_sensor - right_sensor # positive when too far to the right

    u = k_p * err

    motor1.Reverse(speed=int(50 - u))
    motor2.Reverse(speed=int(50 + u))

    #print(f"{left_sensor}, {right_sensor}, {u}, {int(30 - u)}, {int(30 + u)}")
