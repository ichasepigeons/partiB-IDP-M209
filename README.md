# IDP-M209
Link to [Moodle page](https://www.vle.cam.ac.uk/course/view.php?id=163282#section-0).

## Pre-requisites
Clone the repository. From your terminal, type:
```bash
cd myFolder
git clone https://github.com/ichasepigeons/partiB-IDP-M209.git
```
partiB-IDP-M209 should appear under myFolder.

## Robot code (`Codes/`)

Robot code lives in `Codes/`. `functions.py` provides the five hardware wrappers below and the two-motor helpers `rotate`, `timer_rotate` and `timer_forward` for MicroPython on the PicoBot. See [Codes/README.md](Codes/README.md#movement-helpers) for their arguments and examples. Importing it does not initialise hardware or run any test loops. Motor and servo objects start with PWM disabled until a movement method is called.

GPIO assignments are centralised in [`Codes/def.py`](Codes/def.py); see the [pin-definition guide](Codes/README.md#pin-definitions-in-defpy). Values are GP numbers, not physical header-pin numbers. Since `def` is a Python keyword, load the file with `pins = __import__("def")`, then use its constants instead of literal GPIO numbers. Change the assignments there and restart the program after rewiring.

`Codes/main.py` is now a **manual sensor bench menu**, not an autonomous driving program. It calls `test_func()` to test one device at a time: four trackers on GP18-GP21, left/right collision switches on GP22/GP26 (the second is optional), and a VL53L0X on I²C0 SDA GP8 / SCL GP9. Only the selected device/group is initialised; no motor/servo objects or PWM outputs are created. See the [wiring table, deployment and test instructions](Codes/README.md#sensor-bench-mainpy-and-sensor_testspy). The assignments are proposed wiring, not hardware-verified connections; use the course-required protection/interface board and 3.3 V sensors.

| Device | Construction example | Interface |
| --- | --- | --- |
| Motor | `Motor(dirPin=pins.MOTOR3_DIR, PWMPin=pins.MOTOR3_PWM)` | `Forward(speed=100)`, `Reverse(speed=30)`, `off()`. Speed is a PWM percentage from 0 to 100; out-of-range values raise `ValueError`. |
| Servo | `Servo(pins.SERVO1)` | `set_angle(angle)`, clamped to 0–270 degrees; `off()` disables the PWM signal. |
| Tracker | `Tracker(pin=pins.LT1, line_level=1)` | `get_line()` returns `True` when the configured line level is detected. The default corresponds to white on the unmodified sensor output. |
| Gravity VL53L0X | `Gravity()` | `get_distance()` takes a blocking single-shot reading and returns the driver's raw distance in millimetres. I²C errors and measurement timeouts propagate to the caller. |
| Crasher | `Crasher(pin=pins.CRASHER1, active_level=0)` | `get_pressed()` returns `True` while the collision switch is pressed. The default assumes an active-low signal. |

Tracker and Crasher accept an optional `pull` such as `Pin.PULL_UP`. Configure `line_level` and `active_level` to match the signal **after** the interface/isolation circuit. Sensor assignments in `def.py` are placeholders, not the team's final wiring. Multiple sensors need separate input pins. Crasher returns the current contact state without debouncing or latching.

Motor 3 uses DIR GP4 / PWM GP5; Motor 4 uses DIR GP7 / PWM GP6. Servo 1 uses GP15 and Servo 2 uses GP13. Motor direction names refer to the electrical direction: check each wheel's actual forward direction after assembly. Stop and allow the motor to slow before reversing; the wrapper does not implement a speed ramp. Use `try/finally` with `motor.off()` in movement code. Disabling servo PWM is not a mechanical brake.

`Gravity` assumes the **VL53L0X laser distance sensor**, not another product in DFRobot's Gravity range. Its defaults come from `def.py`: I²C0 on SDA GP8 / SCL GP9 at 100 kHz, with device address `0x29`. Pass an existing bus as `Gravity(i2c=bus)` to share a bus or use different pins. It does not change the sensor's address. Initialise the sensor before starting any motors, and validate its readings on the real setup before using distance thresholds to control movement.

Upload the **contents** of `Codes/` to the Pico's filesystem root, including `def.py` and keeping `libs/VL53L0X/VL53L0X.py` in place. The VL53L0X driver is copied unchanged from `SampleCodes/sw/libs/VL53L0X/VL53L0X.py`; Motor and Servo retain the sample APIs without the samples' automatic test loops. No files from `SampleCodes/` are needed on the Pico for these wrappers.

```python
from functions import Tracker, Gravity, Crasher, Motor, Servo

pins = __import__("def")

tracker = Tracker(pin=pins.LT1)
gravity = Gravity()
crasher = Crasher(pin=pins.CRASHER1)
motor = Motor(dirPin=pins.MOTOR3_DIR, PWMPin=pins.MOTOR3_PWM)
servo = Servo(pins.SERVO1)

print(tracker.get_line())
print(gravity.get_distance())
print(crasher.get_pressed())
```

Use Thonny with the Pico's MicroPython interpreter, not desktop Python. Follow the course's 3.3 V sensor and interface/isolation requirements before connecting hardware; these wrappers do not replace electrical protection. [GitHub Actions](.github/workflows/ci.yml) checks source syntax, verifies the copied driver and runs hardware-free smoke simulations on Python 3.11 and 3.13. It uses the standard library without adding a test framework; `SampleCodes/sw/test_*.py` remain hardware demonstrations. Real hardware readings, direction, polarity and servo travel still need bench verification.

### Distance control and line-guided turns (`Codes/pid.py`)

`PIDDrive` uses the existing `Motor` and `Tracker` objects. Importing `pid` does not initialise hardware or start movement. Supply the trackers in **outer left, front left, front right, outer right** order. The two outer sensors are mounted on the **wheel axle** to detect junctions; the other two are at the **front** for steering and turn completion. `get_line()` must mean "on the track" (white for the default tracker configuration).

With hardware objects and a validated distance-reading function already configured, this example selects a left turn at a junction:

```python
from pid import PIDDrive

drive = PIDDrive(
    left_motor,
    right_motor,
    [outer_left, front_left, front_right, outer_right],
    read_distance=read_travelled_mm,
    stop_requested=crasher.get_pressed,
)
result = drive.forward(300, stop_at_junction=True)
if result == "junction":
    drive.turn("left")
```

There is **no extra forward movement between junction detection and turning**. The axle-mounted sensors remove the front-sensor-to-axle offset; finite line width and the robot's stopping/coasting distance still require low-speed calibration.

- `read_distance()` must return a finite, validated position in millimetres, increasing as the robot advances. `forward` subtracts the starting reading, so the callback need not reset for each movement. For two wheel encoders, use the mean of their signed wheel distances. No encoder or heading driver is currently provided by this repository.
- `distance_sign=-1` supports a reading that decreases as the robot advances. A forward-facing range sensor can approximate displacement **only while observing the same fixed target**; `Gravity.get_distance()` is not general odometry. Its raw range/error values must be validated by the callback. PWM multiplied by elapsed time is not measured distance feedback.
- Callbacks must return promptly. The default `interval_ms=20` is a delay between iterations, not a guaranteed 50 Hz rate; PID uses the elapsed time. Blocking sensor calls, including `Gravity.get_distance()`, delay steering and stop checks, and cannot be interrupted by the movement timeout. Do not use an unbounded or slow reader in the moving control loop.
- `forward(distance_mm)` applies distance PID to the common wheel speed. **Only the front pair steers**: front-left-only detection slows the left wheel and speeds the right, and vice versa. The correction is `steer_speed`, not another PID. During correction the PID's upper limit is reduced to `min(max_speed, min_speed + steer_speed)` so a small steering difference is not overwhelmed by high forward speed. Outer-only readings never become a steering command. Wheel commands stay between zero and `max_speed`.
- Speeds are PWM percentages. Defaults are `kp=0.3`, `ki=0`, `kd=0`, `min_speed=15`, `max_speed=40`, `steer_speed=5`, and `tolerance_mm=5`; these are uncalibrated starting values. Tune with I and D disabled first. It stops on reaching/passing the target tolerance, without reversing to correct overshoot or holding position. Distances within tolerance cause no movement.
- `forward` returns `"distance"` at the target. With `stop_at_junction=True`, it stops on a new outer-sensor detection and confirms it for `debounce_ms` (default 60 ms) before returning `"junction"`. Default `junction_mode="both"` requires both outer sensors; use `"either"` for junctions with only one detectable side branch. An enabled junction stop takes priority over the distance threshold and front-line loss. Direction is still chosen by the caller, not inferred automatically.
- Reuse the same `PIDDrive` instance for consecutive movements. A confirmed junction, or outer sensors still on the old line after a turn, is latched: the next forward call ignores that same marker until **both outer sensors have been off the line for `debounce_ms`**. It then recognises the next junction. This avoids stopping immediately again on the crossing just used.
- `drive.turn("left")` / `drive.turn("right")` rotates in place at `speed=25` by default. The **front pair** must first both leave the old line for `debounce_ms`, then both reacquire a line. It stops on that candidate, confirms it for `debounce_ms`, and returns `"line"`. Outer readings do not gate completion: axle-mounted sensors may still be on the old line after the turn. If the front spacing/track width cannot produce two simultaneous on-line readings, `require_both_front=False` accepts either front sensor, with coarser alignment. This is line reacquisition, not measured or guaranteed 90-degree rotation.
- Set `left_forward=-1` and/or `right_forward=-1` if an assembled wheel's electrical direction is reversed. Each movement starts with motors off and a `coast_ms=150` pause before changing direction; increase this if the wheels take longer to stop.
- Without a new enabled junction detection, loss of both front readings stops the motors immediately and raises `RuntimeError` if it persists for `lost_line_ms=200`. At a T-junction/dead end, the front pair may lose the track **before** the axle reaches the marker. This version deliberately stops rather than advancing blindly; that geometry needs a separately calibrated, bounded approach policy. Increasing `lost_line_ms` alone does not advance the stopped robot.
- Overall forward/turn timeouts default to 10000/5000 ms. `stop_requested` is optional and can use the collision switch. Timeout, cancellation, sensor errors and `KeyboardInterrupt` all attempt to shut down both motors before propagating the error; there is no automatic retry or turn after failure.

`drive.get_diagnostics()` returns a snapshot of the latest cached intermediate values, including after an exception:

```python
try:
    result = drive.forward(300, stop_at_junction=True)
finally:
    print(drive.get_diagnostics())
```

The snapshot includes state/stop reason, tracker decisions and configured polarity, junction re-arming, raw distance callback value/validity, target/travel/error in millimetres, timing, thresholds, steering correction, and requested versus limited/direction-mapped wheel commands in signed PWM percent. Positive mapped commands mean electrical `Forward`, not necessarily physical forward motion. The nested `pid` snapshot holds the last PID calculation's own error, timestep and P/I/D terms (PWM percent in this application); it is not recomputed at a stopping threshold or during diagnostic reads. `PID.get_diagnostics()` also works independently. `PIDDrive` continues to call the original boolean `get_line()` interface and does not request or re-read raw GPIO levels for logging. The sensor bench separately uses `get_line(diagnostics=True)` to obtain raw/converted values from a single sample.

Diagnostics reuse samples/control results and do not print automatically. The loop updates a cached record instead of building a stream of snapshots; the caller chooses when to copy or print it. Wheel commands are not measured speed or angle; a failed stop command remains unknown (`None`) rather than being reported as a successful stop.

Desktop checks use simulated feedback and the existing hardware wrappers, not a connected Pico. Distance feedback, motor directions, minimum usable PWM, sensor polarity/spacing, junction geometry, debounce/coast timing and actual stopping distance still need low-speed bench verification before a track run.

## How to contribute
Make sure you `git pull` beforehand to avoid merge conflict if someone else is working together.

Make your changes locally, then:
```bash
git add file1 file2 file3
git commit -m "Commit title" -m "Commit description"
git push origin main
```
## Roles
- Electronics:
- Mechanical:
- Software:

## Important Dates
- 16/11 Mon: Line following test
- 23/11 Mon: Grab test
- 26/11 Thurs: First competition
- 02/12 Weds: Final competition

Coursework deadlines:
- 17/11 Tues: Peer assessment 1
- 01/12 Tues: Final presentation
- 07/12 Mon: Technical documentations, peer assessment 2
---