# Pico robot controller

Copy these files from `Codes/` to the Pico for the current competition route:

```text
main.py
robot.py
libs/VL53L0X/VL53L0X.py
```

The indicator outputs are GP22 (red), GP26 (yellow) and GP27 (green).
Run `SampleCodes/sw/test_led.py` with the files above on the Pico to check each output.
The driver defaults to active-high. Inspect `robot.leds.status()` in the REPL
to see the GPIO levels and whether yellow flashing is enabled.

## Historical grab-test notes

## New-chassis wiring

| Function | GPIO |
| --- | --- |
| Left/right main trackers (`LT1` / `LT2`) | GP8 / GP9 |
| Left/right junction trackers (`LT3` / `LT4`) | GP18 / GP19 |
| Left motor direction / PWM | GP4 / GP5 |
| Right motor direction / PWM | GP7 / GP6 |
| Lift / clamp servo PWM (`SERVO1` / `SERVO2`) | GP15 / GP13 |
| VL53L0X SDA / SCL (`I2C1`, 100 kHz) | GP10 / GP11 |

These are GPIO numbers, not physical header-pin numbers. Tracker levels are white `1` and black `0` in `functions.py`. Check polarity, motor direction and servo roles against the actual chassis. The [v2 schematic](../electrical/IDP_hardware%20v2.kicad_sch) shows two VL53L0X modules on the same I²C bus. This test uses one module at the default 7-bit address `0x29`; do not connect two modules with that same address to this bus. GP8/GP9 are occupied by the main trackers when running the route.

## Route and control

`main()` initializes the motors, servos, range sensor and four pull-up tracker inputs, then waits three seconds before starting the route. A missing range sensor or calibration failure aborts startup rather than assuming the first rack is occupied. The test leaves the starting box, checks up to eight left-side rack positions, then picks up and unloads at the second loading bay on the way back if it finds a load. At each rack it stops after the timed approach, averages readings over a 2 s window and compares the result to 200 mm. It does not identify box polarity or verify that a grip succeeded.

`Robot.follow_line_forward_step()` and `Robot.follow_line_reverse_step()` read both middle trackers once. Forward steering uses a 100% base command and proportional gain 30; reverse uses 50% and gain 15. Commands are clamped to 0–100% PWM. `follow_line_until_edge()` ends on the first detection; `follow_line_until_junction()` uses three consecutive detections and clears each skipped marking before counting the next one. `follow_line_for(..., stop_motor=True)` zeros both motor PWM outputs at the end of the timed segment.

Servo commands allow `SERVO_SETTLE_MS = 500` between grab/release steps. The current lift idle and up targets are both 80°; confirm the intended angles, travel and settling time on the mechanism before a floor run.

Left and right turns advance for 50 ms before rotating. Junction and turn waits still have **no timeout**. Ctrl+C or another exception propagates out of the route, and `main()` attempts to stop both motors in `finally`, including when startup fails partway through. Callers that use `lineTest()` or `Robot` directly must handle motor cleanup.

## Diagnostics and validation

- Call `main.main(debug=True)` from the REPL for the I²C scan, calibration result, rack distance and threshold, junction samples, timed segments, servo commands and stop reason. Importing `main` alone does not start the route.
- Read `.value()` on a pin from `functions.make_trackers()` to inspect its raw level. For a single steering update, pass `debug=True` to `Robot.follow_line_forward_step()` or `Robot.follow_line_reverse_step()` to see raw levels, steering error and requested/clamped PWM. The route does not log every steering step.
- Pass `diagnostics=True` to `Motor.Forward()`, `Motor.Reverse()` or `Servo.set_angle()` to inspect the command and its 16-bit duty cycle. These are commands, not measured speeds or angles. `Motor.off()` sets PWM duty to zero; it is not a mechanical brake.

Desktop simulations can exercise the route and stop logic, but they cannot establish actual speed, turn angle, sensor readings, grip or navigation. Tracker polarity, wheel direction, sensor mounting and threshold, servo travel and the full route remain **unverified on hardware**. There is no automated software test runner or CI workflow; `SampleCodes/sw/test_*.py` are hardware bench scripts.
