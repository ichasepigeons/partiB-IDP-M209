# Line-test controller

`main.py` runs the route in `state.lineTest()`. Upload `main.py`, `motor.py`, `robot.py`, `state.py` and `functions.py` together to the Pico's filesystem root.

## New-chassis wiring

| Function | GPIO |
| --- | --- |
| Left/right main trackers (`LT1` / `LT2`) | GP12 / GP13 |
| Left/right junction trackers (`LT3` / `LT4`) | GP18 / GP19 |
| Left motor direction / PWM | GP4 / GP5 |
| Right motor direction / PWM | GP7 / GP6 |

These are GPIO numbers, not physical header-pin numbers. Tracker GPIOs and the white `1` / black `0` mapping are defined in `functions.py`. Verify polarity, wheel direction and tracker placement on the actual chassis. The unused `SERVO2` constant also names GP13; remap it before adding a servo on that channel.

## Route and control

After creating the motors and four pull-up tracker inputs, `main()` calls `lineTest()` without a startup delay. The route leaves the starting box, passes the two loading bays, approaches the rack, simulates loading, reverses and turns back, simulates a drop-off, then returns towards the start.

`state.py` keeps the route sequence; `Robot` handles the repeated moves. `Robot.follow_line()` and `Robot.follow_line_reverse()` each read both middle trackers once and update steering. Forward steering uses a 100% base command and proportional gain 30; reverse uses 50% and gain 15. Both wheel commands are clamped to 0–100% before reaching PWM. The route's single-side waits end on the first detected edge, not the three consecutive detections used by `follow_line_until_junction()`.

Left and right turns advance for 50 ms before rotating. Their completion depends on the trackers; the route has no sensor-wait timeout. Ctrl+C or another exception propagates out of the route, and `main()` attempts to stop both motors in `finally`, including when startup fails partway through. Callers that use `lineTest()` or `Robot` directly must handle motor cleanup.

## Diagnostics and validation

- Call `main.main(debug=True)` from the REPL to print completed left and right turn readings, edge-wait readings and elapsed times for timed segments. Importing `main` does not start the route.
- To inspect a tracker, pass one of the pins from `functions.make_trackers()` to `functions.read_tracker(tracker, diagnostics=True)` and print the result. It reports the raw level and black/white interpretation from one read.
- For an individual steering update, pass `debug=True` to `Robot.follow_line()` or `Robot.follow_line_reverse()` to print the sampled raw tracker values, error, proportional correction, requested PWM and clamped PWM commands. The route does not print these per-step diagnostics.
- Pass `diagnostics=True` to `Motor.Forward()` or `Motor.Reverse()` to inspect the requested PWM percentage, direction pin level and 16-bit PWM duty. The timed motor helpers log one summary per move with `debug=True`.
- `Motor.off()` sets PWM duty to zero without printing. The route's existing progress messages remain unconditional.

Desktop simulations can check imports, steering commands, route control flow and cleanup. They do not establish actual speed, turn angle or successful navigation. Tracker polarity, PWM tuning, timing, loading/drop-off geometry and the full route remain **unverified on hardware** for this merged version. There is no current automated test runner or software CI workflow; `SampleCodes/sw/test_*.py` are hardware bench scripts.
