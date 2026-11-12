def follow_line(motor1, motor2, input1, input2):
    k_i = 1.0
    k_p = 5.0
    accum_err = 0.0

    while True:
        # Poll the value
        value1 = input1.value()
        value2 = input2.value()
        value1 *= -1
        value2 *= -1
        err = value2 - value1
        # accum_err += err

        u = k_i * accum_err + k_p * err

        speed1 = int(50 - u)
        speed2 = int(50 + u)
        motor1.Forward(speed=speed1)
        motor2.Forward(speed=speed2)

        print(f"{value1}, {value2}, {u}, {speed1}, {speed2}")
