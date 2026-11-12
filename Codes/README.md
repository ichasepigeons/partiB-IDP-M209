# Codes

The PicoBot runs MicroPython. Upload `main.py`, `motor.py` and `pid.py` together for two-sensor line following. On startup, `main.py` waits 0.5 seconds, commands both motors forward at 50%, then calls `follow_line()`.

## Current files

| File | Purpose |
| --- | --- |
| [def.py](def.py) | Central GPIO assignments and the distance sensor's I²C settings. Contains constants only; does not initialise hardware. |
| [functions.py](functions.py) | Hardware wrappers for motors, servos, line trackers, the distance sensor and collision switches, plus two-motor movement helpers. Higher-level code uses these interfaces instead of handling GPIO, PWM and I²C directly. |
| [pid.py](pid.py) | Two-sensor line-following loop used by the current main program. |
| [pid_drive.py](pid_drive.py) | `PID` calculations and `PIDDrive`: distance-controlled forward movement with discrete line correction, line-guided left/right turns, shutdown protections and cached diagnostics. Uses the hardware wrappers rather than accessing GPIO directly. |
| [main.py](main.py) | Initialises the two motors and tracker inputs and starts line following. |
| [sensor_tests.py](sensor_tests.py) | Selected-device initialisation, digital/raw range sampling, I²C scan, bounded-memory summaries and error/interrupt diagnostics. |
| [libs/VL53L0X/VL53L0X.py](libs/VL53L0X/VL53L0X.py) | MicroPython driver for the VL53L0X laser distance sensor. Handles sensor setup, I²C communication and distance measurements. Used internally by `Gravity` in `functions.py`; copied from the course's `SampleCodes/sw/libs/VL53L0X/VL53L0X.py`. |
| `README.md` | This guide to the folder's files, responsibilities and deployment. |

### Pin definitions in `def.py`

All assignments are integer **GP numbers**, not physical header-pin numbers. `def.py` contains constants only and does not create any `Pin`, PWM or I²C objects. Use these constants wherever hardware is constructed; change the assignments in this file after rewiring, then restart the program.

| Constant | Default GPIO | Interface / role |
| --- | --- | --- |
| `LT1` | GP18 | Digital input, outer-left tracker on the wheel axle |
| `LT2` | GP19 | Digital input, front-left tracker |
| `LT3` | GP20 | Digital input, front-right tracker |
| `LT4` | GP21 | Digital input, outer-right tracker on the wheel axle |
| `CRASHER1` | GP22 | Digital input, left/only collision switch |
| `CRASHER2` | GP26 | Digital input, optional right collision switch |
| `MOTOR1_DIR` / `MOTOR1_PWM` | GP0 / GP1 | Motor 1 direction / PWM |
| `MOTOR2_DIR` / `MOTOR2_PWM` | GP3 / GP2 | Motor 2 direction / PWM |
| `MOTOR3_DIR` / `MOTOR3_PWM` | GP4 / GP5 | Motor 3 direction / PWM |
| `MOTOR4_DIR` / `MOTOR4_PWM` | GP7 / GP6 | Motor 4 direction / PWM |
| `SERVO1` / `SERVO2` | GP15 / GP13 | Servo PWM outputs |
| `GRAVITY_SDA` / `GRAVITY_SCL` | GP8 / GP9 | VL53L0X I²C0 data / clock |

`GRAVITY_I2C_ID`, `GRAVITY_I2C_FREQ` and `GRAVITY_ADDRESS` also live there (defaults: `0`, `100000` Hz and `0x29`). `Gravity()` uses these settings automatically unless a bus or address is supplied explicitly. Changing `GRAVITY_ADDRESS` only changes which address the driver contacts; it does not reprogram the sensor.

Tracker/collision GPIOs are legal, non-overlapping placeholders, not confirmed wiring. Motor and servo defaults match the PicoBot's fixed onboard connectors; changing a constant does not rewire an onboard driver. Keep a legal SDA/SCL pair for the selected hardware I²C bus. Motor PWM is 1 kHz and servo PWM is 50 Hz: do not assign them to the same PWM slice when remapping.

Since `def` is a Python keyword, `import def` and `from def import ...` are invalid. Load the requested filename this way:

```python
from functions import Tracker

pins = __import__("def")
trackers = [Tracker(pin=pin) for pin in (pins.LT1, pins.LT2, pins.LT3, pins.LT4)]
```

This list is already in the order required by `PIDDrive`: outer left, front left, front right, outer right.

### Hardware interfaces in `functions.py`

| Class | Purpose | Main methods |
| --- | --- | --- |
| `Motor` | Control a motor's direction and PWM speed. Speed is a percentage from 0 to 100. | `Forward(speed=100)`, `Reverse(speed=30)`, `off()` |
| `Servo` | Set a servo's requested angle, clamped to 0–270 degrees, or disable its PWM signal. Actual travel must be checked on the robot. | `set_angle(angle)`, `off()` |
| `Tracker` | Read a digital line-tracking sensor. The detected line level is configurable. | `get_line()` → `True` when the configured line level is detected |
| `Gravity` | Read the VL53L0X distance sensor. Defaults come from `def.py`: I²C0, SDA GP8, SCL GP9 and address `0x29`; an existing I²C bus can also be supplied. | `get_distance()` → raw distance in millimetres |
| `Crasher` | Read a collision switch. The pressed signal level is configurable. | `get_pressed()` → `True` while the switch is pressed |

Importing `functions.py` does not initialise hardware or start a control loop. Hardware objects are created by the calling program, and motor/servo PWM starts disabled. Robot behaviour and task sequences should live in the main program, not in this file.

### Movement helpers

Pass the left and right `Motor` objects explicitly. Speeds are PWM percentages from 0 to 100; durations are finite, non-negative values in **seconds**.

| Function | Behaviour |
| --- | --- |
| `rotate(left_motor, right_motor, speed=30, direction="left")` | Start an in-place turn: one wheel reverses while the other moves forward. `direction` must be `"left"` or `"right"`. Returns immediately and keeps turning until stopped. |
| `timer_rotate(left_motor, right_motor, duration, speed=30, direction="left")` | Turn in place for `duration` seconds, then stop both motors. |
| `timer_forward(left_motor, right_motor, duration, speed=100)` | Drive both motors forward for `duration` seconds, then stop both motors. |

The timed helpers block using MicroPython's `utime.sleep`; they are not asynchronous timer callbacks. A zero duration stops both motors without starting a movement. Both motors are stopped in `finally` even if a motor command or the wait raises an exception, including a keyboard interrupt. If `rotate` fails while starting the turn, it also attempts to stop both motors. These helpers do not measure an angle or distance and do not ramp speed before changing direction: stop and allow the motors to slow before a reversal.

```python
from utime import sleep
from functions import Motor, rotate, timer_rotate, timer_forward

pins = __import__("def")
left_motor = Motor(dirPin=pins.MOTOR3_DIR, PWMPin=pins.MOTOR3_PWM)
right_motor = Motor(dirPin=pins.MOTOR4_DIR, PWMPin=pins.MOTOR4_PWM)

timer_forward(left_motor, right_motor, duration=2, speed=50)
sleep(0.5)
timer_rotate(left_motor, right_motor, duration=1, speed=30, direction="right")
```

The left/right motor assignment and settling pause above are examples; increase the pause if the wheels need longer to slow. The helpers assume `Forward()` moves each wheel toward the front of the robot. Verify both wheels' physical direction and the left/right motor assignment before running these examples; the electrical direction names alone do not establish the robot's motion. Use `try/finally` to call `off()` on both motors when using the continuous `rotate` helper.

### Distance and line control in `pid_drive.py`

`PID` supplies reusable PID calculations. `PIDDrive.forward()` controls measured travel while the two front trackers provide discrete left/right corrections. The two outer trackers sit on the wheel axle and detect junctions; they do not steer the robot. `PIDDrive.turn()` rotates until the front trackers leave the old line and reacquire a new one, without adding a sensor-to-axle approach movement. Pass trackers in `[outer_left, front_left, front_right, outer_right]` order.

See the [distance-control guide](../docs/Codes.md#distance-control-and-line-guided-turns-codespid_drivepy) for construction, feedback requirements, calibration, shutdown behaviour and `get_diagnostics()`. These are blocking movement calls, not a background controller. The repository does not currently supply an encoder/heading driver; a suitable distance callback is required for nonzero forward travel. Desktop simulations do not establish that the robot is calibrated or safe to run on the track.

## Earlier sensor bench

The instructions below apply to the [previous sensor-bench main.py](https://github.com/ichasepigeons/partiB-IDP-M209/blob/0064d91/Codes/main.py). The current `main.py` drives the motors automatically.

The bench entry point starts a manual sensor-test menu. Importing `main` or `sensor_tests` does not initialise hardware. The menu waits for a choice before constructing any devices, and only constructs the selected sensor or group. Neither file constructs motors/servos, creates PWM outputs, imports the course test scripts, or starts PID movement. Disconnect motor/actuator power for bench work; this program is not an emergency stop for outputs left running by another program.

### Proposed bench wiring

These assignments are ready to wire but **not yet hardware-verified**. Signal GPIOs come from `def.py`; polarity and pull settings live in `main.SENSOR_CONFIG`. Restart after changing either file. The physical numbers below refer to the PicoBot's **40-position I/O header**, as shown on page 4 of the course's *PicoBot - Getting Started* guide, not sensor connector pin numbers.

| Test name | Role | GPIO constant | GP number | I/O header position |
| --- | --- | --- | --- | --- |
| `outer_left` | Left outer tracker on the wheel axle | `LT1` | GP18 | 24 |
| `front_left` | Front-left steering tracker | `LT2` | GP19 | 25 |
| `front_right` | Front-right steering tracker | `LT3` | GP20 | 26 |
| `outer_right` | Right outer tracker on the wheel axle | `LT4` | GP21 | 27 |
| `crasher_left` | Left collision switch, or the only switch | `CRASHER1` | GP22 | 29 |
| `crasher_right` | Optional right collision switch | `CRASHER2` | GP26 | 31 |
| `i2c` / `gravity` | VL53L0X data | `GRAVITY_SDA` | GP8 | 11 |
| `i2c` / `gravity` | VL53L0X clock | `GRAVITY_SCL` | GP9 | 12 |

- Power **off** before connecting, disconnecting or moving wires. Use the course-required protection/interface board; the table specifies its processor-side signal destinations, **not permission to connect bare sensor signals directly to the processor**. Sensor power and processor-side logic must be 3.3 V, not motor/actuator supplies. The PicoBot header has 3V3 OUT at position 36 and GND at position 38; position 37 is 3V3 EN, not a supply. Check connector orientation, shorts, continuity and voltage before connecting signals. Follow the interface circuit's grounding arrangement.
- I²C protection/buffering must preserve the bidirectional open-drain bus. A normal single-transistor inverting digital-input circuit is not a substitute for a suitable I²C interface. Keep SDA/SCL pull-ups on the processor side at 3.3 V. The default bus is I²C0 at 100 kHz, expected address `0x29`.
- Both collision inputs default to `active_level=0`, `pull="up"`; each tracker defaults to `line_level=1`, `pull="up"`. These are **initial assumptions after the interface circuit**, not calibrated facts. Compare raw levels with pressed/released and black/white states before trusting the boolean decisions. Change the corresponding `active_level` or `line_level` if the interface inverts the signal. Pulls may be `"up"`, `"down"` or `None` as appropriate for the actual circuit; internal pulls do not replace protection or any required external resistors.
- If there is only one collision switch, connect GP22 and skip `crasher_right`. Unselected sensors can remain disconnected. GPIOs GP0-GP7 and GP13/GP15 are reserved for onboard motor/servo outputs; the test runner rejects those assignments, shared signal pins and incompatible hardware I²C pins before initialising anything.

### Running one test at a time

Upload the Python files and driver as described below, then run `/main.py` in Thonny. On boot it only displays the wiring/menu and waits. Enter a test number or name; enter `q` or press `Ctrl+C` to return to the REPL. A sampled test normally takes 40 readings with a 250 ms **delay between readings**, then returns to the menu. Sensor communication and printing add time, so this is not a fixed-rate control loop. `i2c` scans once instead of taking 40 samples. Communication, initialisation and reading failures print a diagnostic summary and propagate with a traceback; there is no automatic retry or continuation to another sensor after an error.

Start with one switch, then one tracker at a time, then the four trackers together, then scan I²C before ranging:

```python
from main import test_func

test_func("crasher_left")
test_func("outer_left")
test_func("front_left")
test_func("front_right")
test_func("outer_right")
test_func("trackers")
test_func("i2c")
test_func("gravity")
```

Run only the line for the sensor currently connected; do not paste the whole sequence if you want to inspect each result first. Press/release a switch several times, or alternate black/white surfaces under a tracker. Start with the course's suggested 1-2 cm tracker height and adjust to the actual sensor. With all trackers selected, confirm the changing name matches the physical sensor being covered. For the VL53L0X use a flat target roughly 100-500 mm away and move it; seeing `0x29` in a scan only proves an address acknowledges, not that range measurements are correct.

```python
result = test_func("crasher_left", samples=10, interval_ms=500, verbose=False)
print(result)

test_func("outer_left", samples=None)  # Continuous sampling until Ctrl+C.
```

`verbose=False` disables the runner's sample, scan and summary printing without changing reads or exception propagation. Only counters and the latest sample are retained; there is no unbounded sample history. A finite successful call returns the summary dictionary. Direct calls with `samples=None` or a cancelled finite test print the partial summary if verbose, then propagate `KeyboardInterrupt`; the interactive `main()` catches it and exits to the REPL.

### Reading the diagnostics

- Digital records contain `raw_level`, configured `line_level`/`active_level`, `on_line`/`pressed`, `valid` and the GP number. Each GPIO is sampled **once** per iteration; the decision, logging and transition counter reuse that same value. The optional `Tracker.get_line(diagnostics=True)` and `Crasher.get_pressed(diagnostics=True)` return those raw/converted fields directly; without the argument both methods keep their original boolean return values. No software filtering or debouncing is applied.
- A digital summary includes high/low counts, transition count and the last reading. `response="changed"` means a logic transition was observed, **not an automatic PASS**. `no_change_observed` is inconclusive: the sensor may have been held still, wired incorrectly, disconnected or at the wrong height. An unconnected input held high by a pull-up cannot be distinguished from a real high signal by this test. Digital `valid=True` only means the GPIO returned 0 or 1, not that wiring or polarity has been verified.
- Ranging records contain `raw_mm`, `read_ok`, `within_test_range` and the configured 30-2000 mm plausibility bounds. The copied driver does not expose measurement quality/range status, so `valid` and `range_status` remain `None`, even when the value lies inside the bounds. This is **not validated movement feedback**. Zero or unusually large readings remain visible rather than being replaced by a normal distance. Summary minimum/maximum values and in-range counts reuse those raw samples.
- An exception summary names the current sensor/stage and includes the error and any earlier samples. An I²C scan reports addresses in hexadecimal plus `expected_found`; an absent `0x29` stops the gravity test before driver initialisation. An empty scan is not silently reported as a working distance sensor. No hardware error is converted into a normal boolean/distance reading.

[GitHub Actions](../.github/workflows/ci.yml) checks source syntax and the copied driver's integrity, then runs standard-library smoke simulations on Python 3.11 and 3.13. The simulations call the real wrappers, sensor menu and PID movement code with fake GPIO/PWM/I²C and a deterministic clock; they cover normal operation, junction re-arming, turn completion and shutdown/error paths. The two inline Python blocks in the workflow can also be run from the repository root for local verification; they add no runtime dependency or separate test framework. `sensor_tests.py` remains a **hardware bench utility**, not a desktop test suite. Desktop simulations/static checks cannot replace testing the uploaded files on the actual PicoBot. Connection continuity, interface polarity, tracker height, switch response and range accuracy remain **unverified on hardware**. Autonomous route/task sequencing and validated PID distance feedback are still future work.

## Uploading to the robot

Use Thonny with the Pico's MicroPython interpreter, not desktop Python.

- Copy the Python files from this folder to the Pico's filesystem root, preserving the `libs/VL53L0X/VL53L0X.py` path. Do not place them inside an extra `Codes/` directory on the Pico.
- The sensor bench requires `/main.py`, `/sensor_tests.py`, `/functions.py`, `/def.py` and `/libs/VL53L0X/VL53L0X.py`. `main.py` alone is not enough. `/pid.py` is optional for these sensor tests and is not imported by the menu.
- Saving the entry point as `/main.py` makes it run on startup, but it only displays the wiring/menu and waits for input. If it exits after a sensor error, fix wiring with power off and rerun it; it does not retry automatically.
- `README.md` does not need to be uploaded, and `SampleCodes/` is reference material rather than a runtime dependency.
- Verify sensor polarity and readings before adding movement. Any future movement sequence must also verify wheel direction/servo travel, initialise sensors before starting motors, and shut motors down with `off()` in `finally` on completion, interruption or error.
