## Robot code (`Codes/`)

Robot code lives in `Codes/`. `functions.py` provides the five hardware wrappers below and the two-motor helpers `rotate`, `timer_rotate` and `timer_forward` for MicroPython on the PicoBot. See [Codes/README.md](Codes/README.md#movement-helpers) for their arguments and examples. Importing it does not initialise hardware or run any test loops. Motor and servo objects start with PWM disabled until a movement method is called.

GPIO assignments are centralised in [`Codes/def.py`](Codes/def.py); see the [pin-definition guide](Codes/README.md#pin-definitions-in-defpy). Values are GP numbers, not physical header-pin numbers. Since `def` is a Python keyword, load the file with `pins = __import__("def")`, then use its constants instead of literal GPIO numbers. Change the assignments there and restart the program after rewiring.

`Codes/main.py` starts both motors at 50% after 0.5 seconds. It passes the motors and tracker inputs on GP19 and GP18 to `follow_line()` in `Codes/pid.py`. Upload `main.py`, `motor.py` and `pid.py` together.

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
