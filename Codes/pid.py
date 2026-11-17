def _follow_line_step(motor1, motor2, input1, input2, cruise_speed, k_p,
                      reverse, debug):
    left_sensor = input1.value()
    right_sensor = input2.value()
    err = left_sensor - right_sensor
    u = k_p * err
    requested_left = int(cruise_speed - u)
    requested_right = int(cruise_speed + u)
    speed_left = max(0, min(100, requested_left))
    speed_right = max(0, min(100, requested_right))

    if reverse:
        motor1.Reverse(speed=speed_left)
        motor2.Reverse(speed=speed_right)
    else:
        motor1.Forward(speed=speed_left)
        motor2.Forward(speed=speed_right)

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


def follow_line(motor1, motor2, input1, input2, debug=False):
    _follow_line_step(motor1, motor2, input1, input2, 100, 30.0, False, debug)


def follow_line_reverse(motor1, motor2, input1, input2, debug=False):
    _follow_line_step(motor1, motor2, input1, input2, 50, 15.0, True, debug)
