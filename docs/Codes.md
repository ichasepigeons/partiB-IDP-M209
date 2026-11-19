# Robot code (`Codes/`)

Source review and desktop simulations are not Pico or robot acceptance results.

## Current entry point

Upload `main.py`, `motor.py`, `robot.py` and `state.py` together to the Pico's filesystem root using MicroPython. [Codes/main.py](../Codes/main.py) creates the motors and tracker inputs; `state.lineTest()` runs the route with `Robot`. See [the controller guide](../Codes/README.md) for wiring, route behavior and diagnostics.

- Startup creates both motors and four tracker inputs, then waits five seconds before running the route.
- The new-chassis tracker mapping is GP12/GP13 for the main pair and GP18/GP19 for the junction pair. Drive motors remain DIR GP4/PWM GP5 and DIR GP7/PWM GP6.
- `state.lineTest()` uses `Robot` actions to travel from the starting box via the rack and loading bays, simulate loading/drop-off and return towards the start. Sensor waits are blocking and have no timeout.
- `main()` attempts to stop both motors in `finally` on completion, Ctrl+C or another error, including partial startup. Errors are not swallowed.

These are GPIO numbers, not physical header-pin numbers. The route assumes white reads `1` and black `0`; verify polarity and wheel direction against the actual wiring. PWM commands are not measured speed or turn angle. The unused `SERVO2 = 13` placeholder conflicts with the main right tracker and must be remapped before that servo is connected.

## Modules and boundaries

| File | Current interface and boundary |
| --- | --- |
| [motor.py](../Codes/motor.py) | `Motor`, `rotate(left_motor, right_motor, speed=30, direction="left")`, `timer_rotate(..., duration, speed=30, direction="left", debug=False)`, `timer_forward(..., duration, speed=100, debug=False)`. Duration is seconds; speed is PWM percent. Both timed helpers attempt to stop both motors on normal completion, Ctrl+C or an error, even if the first stop call fails. Nonpositive durations do not start movement. Untimed `rotate()` does not stop the motors. |
| [robot.py](../Codes/robot.py) | `Robot` implements turn commands, single-step forward/reverse steering, `follow_line_for(duration_ms, reverse=False)`, and `follow_line_until_edge(side)` for the route's first-detection stops. `follow_line_until_junction(...)` still uses three consecutive detections. The route's timed steering moves do not stop the motors between steps. |
| [state.py](../Codes/state.py) | `lineTest(...)` calls `Robot` to run the route. The three standalone turn functions still accept the same arguments and forward to `Robot`. Callers outside `main()` need their own motor cleanup. Progress messages are unconditional. |
| [functions.py](../Codes/functions.py) | Defines `Servo`, `Gravity`, `Crasher`, `set_grabber_lift_angle(lift_servo, angle, diagnostics=False)` and `set_grabber_opening_angle(opening_servo, angle, diagnostics=False)`, and re-exports the three movement helpers. It does not export `Motor` or `Tracker`; import `Motor` from `motor`. |
| [VL53L0X driver](../Codes/libs/VL53L0X/VL53L0X.py) | Used by `Gravity`; preserve the `libs/VL53L0X/` path when uploading that wrapper. The current line-test entry point does not use it. |

`Servo.set_angle()` clamps commands to 0–270 degrees; the two grabber helpers pass their servo and angle to this method. Pass `diagnostics=True` to either helper or directly to `set_angle()` to return the requested angle, clamped angle command and 16-bit PWM duty; the default return remains `None`. These values are commands, not measured mechanical angles. `off()` disables PWM and is not a mechanical brake. `Gravity()` defaults to I²C0, SDA GP8/SCL GP9, 100 kHz and address `0x29`; `get_distance()` returns the driver's reading and propagates I²C/timeout errors. `Crasher(pin, active_level=0, pull=None)` exposes raw state and interpretation with `get_pressed(diagnostics=True)` while its default return remains a boolean. Pin changes for the entry point belong in `main.py`; wrapper defaults must be checked separately.

Pass `debug=True` to either timed motor helper to report the requested direction, PWM percentage and duration, the movement command if both motor calls returned, the reason the action exited, and whether both stop calls succeeded. This output reports commands, not measured movement or braking.

## Verification and operation boundary

The former GitHub Actions software-check workflow was removed at the user's request on 2026-11-12 (`570b3fa`); there is no current software CI result to infer from a push. There is no automated test runner; `SampleCodes/sw/test_*.py` are hardware bench scripts. The timed helpers have their own cleanup and do not depend on the entry point to stop the motors.

For this integration, desktop simulations can exercise the real module imports and route with simulated sensors, enforce PWM bounds and check normal/interrupted/error cleanup. They cannot verify tracker polarity, junction geometry, actual movement, mechanical travel or the full AGV task. This merged version remains **unverified on hardware**. Use the course's electrical isolation and 3.3 V interface requirements; software wrappers do not replace electrical protection.
