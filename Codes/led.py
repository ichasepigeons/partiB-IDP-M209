from machine import Pin, Timer


RED_LED_PIN = 22
YELLOW_LED_PIN = 26
GREEN_LED_PIN = 27


class LEDController:
    """GPIO indicators. Set active_high=False for active-low optocoupler inputs."""

    def __init__(self, active_high=True):
        self._on = int(active_high)
        self._off = 1 - self._on
        self._red = Pin(RED_LED_PIN, Pin.OUT, value=self._off)
        self._yellow = Pin(YELLOW_LED_PIN, Pin.OUT, value=self._off)
        self._green = Pin(GREEN_LED_PIN, Pin.OUT, value=self._off)
        self._timer = Timer()
        self._blinking = False

    def red_on(self):
        self._red.value(self._on)

    def red_off(self):
        self._red.value(self._off)

    def yellow_on(self):
        self._stop_blink()
        self._yellow.value(self._on)

    def yellow_off(self):
        self._stop_blink()
        self._yellow.value(self._off)

    def green_on(self):
        self._green.value(self._on)

    def green_off(self):
        self._green.value(self._off)

    def _stop_blink(self):
        if self._blinking:
            self._blinking = False
            self._timer.deinit()

    def _toggle_yellow(self, timer):
        if self._blinking:
            self._yellow.toggle()

    def blink_yellow(self):
        if self._blinking:
            return
        self._yellow.value(self._on)
        self._blinking = True
        self._timer.init(period=500, mode=Timer.PERIODIC, callback=self._toggle_yellow)

    def show_polarity(self, polarity):
        self.red_off()
        self.green_off()
        if polarity == 1:
            self.red_on()
        elif polarity == -1:
            self.green_on()

    def all_off(self):
        self.yellow_off()
        self.red_off()
        self.green_off()

    def status(self):
        """Current GPIO output levels and timer state, available from the REPL."""
        return {
            "red_gpio": self._red.value(),
            "yellow_gpio": self._yellow.value(),
            "green_gpio": self._green.value(),
            "active_level": self._on,
            "yellow_blinking": self._blinking,
        }
