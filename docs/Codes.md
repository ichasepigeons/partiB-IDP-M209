# Software handoff

The [competition software guide](../Codes/README.md) documents the current code and includes the competition flowchart. [`main.py`](../Codes/main.py) starts `competition_2()` after a button press. [`robot.py`](../Codes/robot.py) implements the route, motor and servo commands, line following, the infrared receiver, distance readings, Hall polarity and LEDs.

The two files are the focus of the software report. For the current entry point on the Pico, also keep [`state.py`](../Codes/state.py) and [the VL53L0X driver](../Codes/libs/VL53L0X/VL53L0X.py) in their existing paths. The entry point imports `state`, and `robot.py` imports the ranging driver.

## LED checks

`Robot.__init__()` initializes `robot.led` with `LEDController`. Red, yellow and green map to GP22, GP26 and GP27 and start off when the controller is initialized. For an isolated LED check on the Pico, `from robot import LEDController` then `led = LEDController()` initializes the outputs without constructing a `Robot` or running Hall calibration. Use `led.red_on()` and `led.red_off()` to check the red lamp. The competition entry point uses a 100 ms yellow toggle during startup and the controller's 500 ms toggle interval during the run.

## Report and validation

- The two-page software hand-in is available as [Word](../software/M209%20Software%20Documentation.docx) and [PDF](../software/M209%20Software%20Documentation.pdf).
- The [LaTeX source](../Codes/README.tex) and [draft PDF](../Codes/IDP_software.pdf) are the separate first draft added in `c26eef3`.
- The older grab-test guide describes the pre-competition entry point and remains available in Git history. Source inspection here confirms the software entry point and interfaces. It does not verify this checkout on hardware.
