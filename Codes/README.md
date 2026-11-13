# main.py

Self-contained MicroPython controller for following a white line (`1`) on a black background (`0`). Upload as `main.py` to the Pico.

- `Motor`: forward, reverse and stop using 1 kHz PWM.
- `PID`: PI steering, junction detection and non-blocking turn steps. `K_D` is currently unused.

## States

- `INIT`: initialise motors and trackers, wait 0.5 seconds, enter `NAV`.
- `NAV`: update steering every 10 ms around 50% cruise speed. White detected by the left/right junction sensor selects `TURN_LEFT`/`TURN_RIGHT`; both active defaults left.
- `TURN_LEFT` / `TURN_RIGHT`: rotate in place at 30%. Ignore initial both-white readings; after either main tracker sees black, stop when both see white and return to `NAV`.
- `STOP`: exit the loop. Ctrl+C requests this state; final cleanup stops both motors on exit or error.

`turn_enabled` prevents repeat turns until both junction sensors see black. `turn_seen_black` tracks whether the current turn has passed over black.
