# M209 robot software

The competition controller runs on a Raspberry Pi Pico under MicroPython. `main.py` is the program entry point. `robot.py` contains the `Robot` class and the hardware interfaces for motion, ranging, magnetic polarity detection, and signals. [Program source](main.py) · [Robot and hardware source](robot.py)

## Program entry point

> `main.py` startup, button handling, and route selection.

## Robot class

> document the robot class.

## Task procedures

> document the competition_1 and competition_2 procedures.

### Full competition flowchart

> flow chart as required by the task pdf on moodle.

## Hardware classes and methods

Pin numbers in this section are the GPIO assignments in the final competition.

### Servo

`Servo` sends position commands to the lift and gripper servos over 50 Hz pulse-width modulation (PWM). The lift uses GP15 and the gripper uses GP13.

| Interface | Behaviour |
| --- | --- |
| `Servo(ServoPin)` | Opens the PWM output and sets its frequency to 50 Hz. |
| `set_angle(angle)` | Clamps the commanded angle to 0–90° and converts it to a 16-bit duty value using the class's linear angle-to-duty mapping. Clamping is strongly recommended as overturning the servos are likely to break the chassis|

### Motor

Each `Motor` controls one drive wheel through a direction pin and a 1 kHz PWM output. The left motor uses GP4 for direction and GP5 for PWM. The right motor uses GP7 for direction and GP6 for PWM. The `speed` parameter is a requested duty percentage clamped to 0–100%.

| Interface | Behaviour |
| --- | --- |
| `Motor(dirPin, PWMPin)` | Configures the direction and PWM outputs and starts with zero duty. |
| `Forward(speed=100)` | Sets the direction pin low and applies the requested duty. |
| `Reverse(speed=100)` | Sets the direction pin high and applies the requested duty. |
| `off()` | Sets the PWM duty to zero. |

### DistanceSensor

`DistanceSensor` wraps the VL53L0X time-of-flight driver and returns distances in millimetres. The competition configuration uses I²C0 at 100 kHz with SDA on GP8, SCL on GP9, and the sensor at address `0x29`. [VL53L0X driver](libs/VL53L0X/VL53L0X.py)

| Interface | Behaviour |
| --- | --- |
| `DistanceSensor(sda_pin, scl_pin, address=0x29, *, bus_id=0)` | Scans the bus for the configured address and applies the pre-range and final-range pulse settings. Raises `RuntimeError` if the address is absent or pulse-period calibration fails. |
| `start()` | Starts continuous ranging for repeated measurements. |
| `read()` | Returns the next range reading in millimetres. Triggers a single measurement if continuous ranging is idle. The driver can raise `TimeoutError` while waiting for the sensor. |
| `stop()` | Ends continuous ranging. |

### HallSensor

`HallSensor` classifies the difference between the current analogue reading and a magnet-free baseline. In the competition code, `+1` denotes north, `-1` denotes south, and `0` denotes no detected pole.

- **Hysteresis.** A new pole is detected when the magnitude of the signal deviation exceeds `threshold_on`. A lower `threshold_off` keeps the pole detected while the deviation has the same sign and its magnitude stays above that lower threshold. This reduces switching near the detection point.
- **Sampling.** `samples` sets the number of ADC readings per filtered result, and `sample_delay_ms` sets the delay between samples. The competition defaults are nine readings and a 3 ms delay. Increasing either setting makes each filtered read and the startup calibration take longer.
- **ADC input and scale.** `pin` selects the analogue input and defaults to GP28. `vref` sets the voltage-to-ADC-count conversion for both thresholds and defaults to 3.3 V.

| Interface | Behaviour |
| --- | --- |
| `HallSensor(...)` | Opens the configured ADC input, converts the voltage thresholds to ADC counts, and stores the sampling settings. |
| `read_filtered()` | Sorts one group of ADC samples and returns the middle value, or the upper middle value for an even sample count. |
| `calibrate()` | Gives the operator two seconds to remove magnets, then averages 30 filtered readings to establish the baseline and resets the stored polarity. Returns the baseline in ADC counts. |
| `read()` | Subtracts the baseline from a filtered reading and returns the resulting polarity code. Raises `RuntimeError` if calibration has yet to run. |
| `_classify(delta)` | Evaluates the change in ADC counts. It checks whether the previous pole still meets the retention threshold before testing for a pole at the detection threshold. |

### LEDController

`LEDController` drives the red polarity indicator on GP22, the yellow status indicator on GP26, and the green polarity indicator on GP27. The outputs default to active-high.

| Interface | Behaviour |
| --- | --- |
| `LEDController(active_high=True)` | Sets the active and inactive output levels and initialises all three LEDs to off. |
| `red_on()` and `red_off()` | Switch the red LED on or off. |
| `green_on()` and `green_off()` | Switch the green LED on or off. |
| `yellow_on()` and `yellow_off()` | Cancel blinking and set the yellow LED to the requested steady state. |
| `blink_yellow()` | Starts with yellow on, then toggles it every 500 ms for a one-second cycle. Repeated calls while blinking use the existing timer. |
| `show_polarity(polarity)` | Clears the red and green outputs, then lights red for `+1` or green for `-1`. A value of `0` leaves both off. |
| `all_off()` | Cancels yellow blinking and switches off all three LEDs. |
| `status()` | Returns the three GPIO levels, the active level, and whether yellow blinking is enabled. |
| `_stop_blink()` | Clears the blinking state and stops the timer when blinking is active. |
| `_toggle_yellow(timer)` | Handles a timer tick by toggling yellow while blinking is active. |

### IRSensor

`IRSensor` reads the traffic light through a digital infrared receiver on GP14. The receiver output stays high (`1`) while the light is red and drops low (`0`) when it turns green.

| Interface | Behaviour |
| --- | --- |
| `IRSensor(pin)` | Configures the receiver pin as a digital input with pull-up. |
| `wait_light(timeout_ms=10000)` | Waits up to `timeout_ms` for the red signal, then starts a fresh window of the same length to look for green. Returns `1` when it samples the green signal in the second window, or `0` if that window expires. |

If the signal stays low from the start, the first window runs to its timeout and the second accepts the low level immediately. This prevents a fault in IR sensor affecting the other tasks.
