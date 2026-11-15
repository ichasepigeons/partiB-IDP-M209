# Robot code (`Codes/`)

Documentation checked on 2026-11-15 against `53358c3`. This is a source review, not a Pico or robot acceptance result.

## Current entry point

[Codes/main.py](../Codes/main.py) is now the self-contained controller: it defines its own `Motor` and `PID` classes, pin constants and state machine. Upload it as `main.py` to the Pico using MicroPython. It does not import `functions.py`, `motor.py` or `pid.py`; those separate modules remain in the repository for explicit reuse. See [the current controller guide](../Codes/README.md) for state transitions.

- `INIT` creates motors and tracker inputs, waits 0.5 seconds, then enters `NAV`.
- `NAV` uses the two main trackers every 10 ms, with 50% cruise PWM, P and accumulated I correction. `K_D` is defined but unused.
- Junction trackers select `TURN_LEFT` or `TURN_RIGHT`; both active defaults left. Turning is stepped without a sleep loop, uses 30% PWM and waits for black before accepting both-white as completion.
- Ctrl+C requests `STOP`; the outer `finally` attempts to stop both motors on exit or error.

The constants currently specify main trackers GP19/GP18, junction trackers GP20/GP21, and left/right drive motors DIR GP4/PWM GP5 and DIR GP7/PWM GP6. These are GPIO numbers, not physical header-pin numbers. The code assumes white reads `1` and black `0`; verify polarity and wheel direction against the actual wiring. PWM instructions do not prove physical speed or turn angle.

## Separate modules retained for reuse

| File | Current interface and boundary |
| --- | --- |
| [motor.py](../Codes/motor.py) | `Motor`, `rotate(left_motor, right_motor, speed=30, direction="left")`, `timer_rotate(..., duration, ...)`, `timer_forward(..., duration, speed=100)`. Duration is seconds; speed is PWM percent. The timed helpers stop after normal completion, but their stop calls are **not in `finally`**: interruption can skip them. Callers must provide their own cleanup. |
| [pid.py](../Codes/pid.py) | Includes `follow_line(..., counter_steer=5, counter_steer_ms=100, black_level=0, debug=False)` and a separate `PID` class. The function's counter-steer and optional diagnostics are not called by the current `main.py`. Do not assume the 100 ms counter-steer is part of the current entry point. |
| [functions.py](../Codes/functions.py) | Defines `Servo`, `Gravity`, `Crasher` and re-exports the three movement helpers. It no longer exports `Motor` or `Tracker`. Import `Motor` from `motor` when using the separate modules. |
| [VL53L0X driver](../Codes/libs/VL53L0X/VL53L0X.py) | Used by `Gravity`; preserve the `libs/VL53L0X/` path when uploading that wrapper. The self-contained line-following entry does not use it. |

`Servo.set_angle()` clamps commands to 0–270 degrees; `off()` disables PWM and is not a mechanical brake. `Gravity()` defaults to I²C0, SDA GP8/SCL GP9, 100 kHz and address `0x29`; `get_distance()` returns the driver's reading and propagates I²C/timeout errors. `Crasher(pin, active_level=0, pull=None)` exposes raw state and interpretation with `get_pressed(diagnostics=True)` while its default return remains a boolean. There is no current `Codes/def.py`; pin changes for the entry point belong in `main.py`, while wrapper defaults must be checked separately.

## Verification and operation boundary

The former GitHub Actions software-check workflow was removed at the user's request on 2026-11-12 (`570b3fa`); there is no current software CI result to infer from a push. Earlier smoke-test passes apply to their dated revisions. The earlier interrupted timed-movement failure must not be treated as fixed by deleting CI.

This documentation update did not execute or modify robot code. Tracker polarity, junction geometry, actual movement, sensor readings, mechanical travel and the full AGV task still require bench validation. Use the course's electrical isolation and 3.3 V interface requirements; software wrappers do not replace electrical protection.
