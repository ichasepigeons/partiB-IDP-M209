# Robot code (`Codes/`)

Source review and desktop simulations are not Pico or robot acceptance results.

## Current entry point

[Codes/main.py](../Codes/main.py) initializes the hardware and, after a three-second startup delay, calls `state.grabTest()`. See the [controller guide](../Codes/README.md) for the complete upload list, wiring, route and REPL diagnostics. The entry point attempts to stop both drive motors in `finally` on completion, Ctrl+C or an error, including partial startup. Junction and turn waits remain blocking and have no timeout.

## Modules and boundaries

| File | Current interface and boundary |
| --- | --- |
| [motor.py](../Codes/motor.py) | `Motor`, `Servo`, `rotate(left_motor, right_motor, speed=30, direction="left")`, `timer_rotate(..., duration, speed=30, direction="left", debug=False)` and `timer_forward(..., duration, speed=100, debug=False)`. These timed helpers take seconds and attempt both stop calls on completion, Ctrl+C or an error. Nonpositive durations do not start movement. Untimed `rotate()` does not stop the motors. |
| [robot.py](../Codes/robot.py) | `Robot` owns turning, steering, rack search and servo commands. `follow_line_for(duration_ms, reverse=False, stop_motor=False)` uses milliseconds; it stops both motors on error and on normal completion if `stop_motor=True`. `follow_line_until_junction(..., skip=(), reverse=False)` uses three consecutive detections, clears skipped markings before looking for the next and uses the requested drive direction for both detection and clearing. `follow_line_until_edge(side)` ends at the first detection. |
| [state.py](../Codes/state.py) | `grabTest(...)` runs the active route. `lineTest(...)` is a separate manual route; callers outside `main()` need their own motor cleanup. Route progress messages remain unconditional. |
| [functions.py](../Codes/functions.py) | Tracker setup (`make_trackers()`), black/white checks, `Crasher` switches, legacy `Gravity` distance readings and legacy servo helpers. `Crasher(pin, active_level=0, pull=None).get_pressed(diagnostics=True)` exposes the raw level and interpreted state; the default return remains a boolean. `Gravity()` defaults to I²C0 on GP8/GP9, which conflict with the current main trackers, so pass a separate compatible bus if using it alongside the route. |
| [sensor.py](../Codes/sensor.py) | `DistanceSensor(sda_pin, scl_pin, address=0x29, *, bus_id=0, debug=False)` scans for the configured address and calibrates before use. `main()` selects I²C1 on GP10/GP11. `start()`, `read()` and `stop()` control ranging; reads are in mm and I²C errors propagate. |
| [VL53L0X driver](../Codes/libs/VL53L0X/VL53L0X.py) | Used by both wrappers; preserve the `libs/VL53L0X/` path when uploading. The driver polls the result interrupt status during calibration and reports a timeout instead of proceeding as if calibration succeeded. |

`Robot.read_distance()` averages the range samples it successfully reads and stops ranging when sampling ends or fails. `search_rack()` compares this result to the supplied threshold in mm. A successful read is not evidence of mechanical clearance or that a payload is present.

Pass `diagnostics=True` to `Motor.Forward()` or `Motor.Reverse()` for the PWM request, direction pin level (`FORWARD = 0`, `BACKWARD = 1`) and written `duty_u16`. For `Servo.set_angle()`, it reports the requested angle, 0–270° clamped command and written `duty_u16`. Default returns remain `None`. PWM is a command, not measured speed or angle; `Motor.off()` sets duty to zero and is not a mechanical brake.

Pass `debug=True` to the timed motor helpers to report the movement command, reason the action exited and whether both stop calls succeeded. See the [REPL diagnostics](../Codes/README.md#diagnostics-and-validation) for the `grabTest()` trace.

## Verification and operation boundary

The former GitHub Actions software-check workflow was removed on 2026-11-12 (`570b3fa`); there is no current software CI result to infer from a push. `SampleCodes/sw/test_*.py` are hardware bench scripts, not a desktop test suite.

Desktop simulations can check imports, commands, route decisions and normal/interrupted/error cleanup. They cannot verify tracker polarity, junction geometry, actual motion, mechanical travel or the full AGV task. Use the course's electrical isolation and 3.3 V interface requirements; software wrappers do not replace electrical protection.
