# Line-test controller

`main.py` runs the route in `state.lineTest()` from the `state-machine` branch. Upload `main.py`, `motor.py`, `pid.py` and `state.py` together to the Pico's filesystem root. The entry point is no longer self-contained. `state2.py` is an unfinished prototype and is not imported by this controller.

## New-chassis wiring

| Function | GPIO |
| --- | --- |
| Left/right main trackers (`LT1` / `LT2`) | GP12 / GP13 |
| Left/right junction trackers (`LT3` / `LT4`) | GP18 / GP19 |
| Left motor direction / PWM | GP4 / GP5 |
| Right motor direction / PWM | GP7 / GP6 |

These are GPIO numbers, not physical header-pin numbers. The route assumes white reads `1` and black `0`. Verify polarity, wheel direction and tracker placement on the actual chassis. The unused `SERVO2` constant also names GP13; remap it before adding a servo on that channel.

## Route and control

After creating the motors and four pull-up tracker inputs, `main()` waits five seconds before calling `lineTest()`. The route leaves the starting box, passes the two loading bays, approaches the rack, simulates loading, reverses and turns back, simulates a drop-off, then returns towards the start.

`state.py` performs blocking sensor and timing loops. `pid.follow_line()` and `pid.follow_line_reverse()` each perform **one** sensor read and steering update, then return so that the route can check its next condition. Forward steering uses a 100% base command and proportional gain 30; reverse uses 50% and gain 15. Both wheel commands are clamped to 0–100% before reaching PWM. This replaces the earlier continuous counter-steer helper and the standalone `INIT` / `NAV` / turn-state controller; their interfaces and tuning do not apply to this entry point.

Both turn helpers advance for 50 ms before rotating. Their completion depends on the trackers; the route has no sensor-wait timeout. Ctrl+C or another exception propagates out of the route, and `main()` attempts to stop both motors in `finally`, including when startup fails partway through. Direct calls to `state.py` helpers must provide their own cleanup.

## Diagnostics and validation

- Call `main.main(debug=True)` from the REPL to print startup GPIOs and the final exit reason. Importing `main` does not start the route.
- For an individual steering update, pass `debug=True` to `pid.follow_line(...)` or `pid.follow_line_reverse(...)` to print the sampled raw tracker values, validity, error, proportional correction, requested PWM and clamped PWM commands. This is on-demand output; avoid enabling it on every high-frequency route iteration.
- The route's existing progress messages and `Motor.off()` messages remain unconditional.

Desktop simulations can check imports, steering commands, route control flow and cleanup. They do not establish actual speed, turn angle or successful navigation. Tracker polarity, PWM tuning, timing, loading/drop-off geometry and the full route remain **unverified on hardware** for this merged version. There is no current automated test runner or software CI workflow; `SampleCodes/sw/test_*.py` are hardware bench scripts.
