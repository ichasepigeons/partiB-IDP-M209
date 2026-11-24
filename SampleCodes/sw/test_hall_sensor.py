
from machine import ADC, Pin
from time import sleep_ms

# ==============================
# Configuration
# ==============================

# Example only. Verify ADC pin on PicoBot.
SENSOR_PIN = 26

# Assumed ADC full-scale/reference voltage
VREF = 3.3

# Detection thresholds, in volts
THRESHOLD_ON = 0.2
THRESHOLD_OFF = 0.2

# Sampling
SAMPLES = 9
SAMPLE_DELAY_MS = 3
LOOP_DELAY_MS = 10

R_led_pin = 28  # Pin 28 = GP28 (labelled 34 on the jumper)
Rled = Pin(R_led_pin, Pin.OUT)

G_led_pin = 27
Gled = Pin(G_led_pin, Pin.OUT)


sensor = ADC(Pin(SENSOR_PIN))

# Convert threshold voltages to ADC counts
ON_COUNTS = int(THRESHOLD_ON / VREF * 65535)
OFF_COUNTS = int(THRESHOLD_OFF / VREF * 65535)


# ==============================
# ADC sampling and filtering
# ==============================

def read_filtered():
    values = []

    for _ in range(SAMPLES):
        values.append(sensor.read_u16())
        sleep_ms(SAMPLE_DELAY_MS)

    values.sort()

    # Median filter
    return values[len(values) // 2]


# ==============================
# Zero-field calibration
# ==============================

def calibrate():
    print("Remove magnets from sensor.")
    sleep_ms(2000)

    readings = []

    for _ in range(30):
        readings.append(read_filtered())

    baseline = sum(readings) / len(readings)

    print("Baseline ADC:", baseline)
    print("Calibration complete.")

    return baseline


# ==============================
# Magnetic field detection
# ==============================

baseline = calibrate()
state = "NO_MAGNET"

def classify_magnet(delta, previous_state):
    # If a field is already detected,
    # use a lower release threshold.
    if previous_state == "POSITIVE":
        if delta > OFF_COUNTS:
            return "POSITIVE"

    elif previous_state == "NEGATIVE":
        if delta < -OFF_COUNTS:
            return "NEGATIVE"

    # Enter a new detected state
    if delta > ON_COUNTS:
        return "POSITIVE"

    elif delta < -ON_COUNTS:
        return "NEGATIVE"

    return "NO_MAGNET"


# ==============================
# Main loop
# ==============================

while True:
    raw = read_filtered()

    delta = raw - baseline
    voltage = raw / 65535 * VREF
    delta_voltage = delta / 65535 * VREF

    new_state = classify_magnet(delta, state)

    if new_state != state:
        state = new_state
        print("STATE CHANGED:", state)
    if state == "POSITIVE":
        Rled.value(1)
        Gled.value(0)
    elif state == "NEGATIVE":
        Rled.value(0)
        Gled.value(1)
    else:
        Rled.value(0)
        Gled.value(0)

    print(
        "Voltage:", round(voltage, 3),
        "Delta:", round(delta_voltage, 3),
        "State:", state
    )

    sleep_ms(LOOP_DELAY_MS)
