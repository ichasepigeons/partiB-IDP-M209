from sensor_tests import run_sensor_test

pins = __import__("def")

SENSOR_CONFIG = {
    "trackers": (
        {"name": "outer_left", "pin": pins.LT1, "line_level": 1, "pull": "up"},
        {"name": "front_left", "pin": pins.LT2, "line_level": 1, "pull": "up"},
        {"name": "front_right", "pin": pins.LT3, "line_level": 1, "pull": "up"},
        {"name": "outer_right", "pin": pins.LT4, "line_level": 1, "pull": "up"},
    ),
    "crashers": (
        {"name": "crasher_left", "pin": pins.CRASHER1, "active_level": 0, "pull": "up"},
        {"name": "crasher_right", "pin": pins.CRASHER2, "active_level": 0, "pull": "up"},
    ),
    "gravity": {
        "i2c_id": pins.GRAVITY_I2C_ID,
        "sda": pins.GRAVITY_SDA,
        "scl": pins.GRAVITY_SCL,
        "freq": pins.GRAVITY_I2C_FREQ,
        "address": pins.GRAVITY_ADDRESS,
        "test_min_mm": 30,
        "test_max_mm": 2000,
    },
}

SAMPLES = 40
INTERVAL_MS = 250
TEST_NAMES = (
    "crasher_left",
    "crasher_right",
    "outer_left",
    "front_left",
    "front_right",
    "outer_right",
    "trackers",
    "i2c",
    "gravity",
)


def test_func(sensor="crasher_left", samples=SAMPLES, interval_ms=INTERVAL_MS, verbose=True):
    return run_sensor_test(
        sensor,
        SENSOR_CONFIG,
        samples=samples,
        interval_ms=interval_ms,
        verbose=verbose,
    )


def show_wiring():
    print("Sensor signals -> protection/interface board -> PicoBot GPIO")
    for config in SENSOR_CONFIG["trackers"]:
        print("{}: GP{}, line_level={}, pull={}".format(
            config["name"], config["pin"], config["line_level"], config["pull"]
        ))
    for config in SENSOR_CONFIG["crashers"]:
        print("{}: GP{}, active_level={}, pull={}".format(
            config["name"], config["pin"], config["active_level"], config["pull"]
        ))
    config = SENSOR_CONFIG["gravity"]
    print("VL53L0X: I2C{}, SDA GP{}, SCL GP{}, {} Hz, address 0x{:02x}".format(
        config["i2c_id"], config["sda"], config["scl"], config["freq"], config["address"]
    ))


def main():
    print("PicoBot sensor bench: no motor or servo commands.")
    print("Power OFF before rewiring. Use 3.3 V sensors and protected I/O.")
    print("Polarity is provisional; compare raw_level with the real surface/switch.")
    show_wiring()
    try:
        while True:
            print("\nChoose one test; only that device/group will be initialised:")
            for index, name in enumerate(TEST_NAMES):
                print("{}: {}".format(index + 1, name))
            command = input("Test number/name, or q to return to REPL: ").strip().lower()
            if command in ("q", "quit", "exit"):
                return
            if command.isdigit():
                index = int(command) - 1
                command = TEST_NAMES[index] if 0 <= index < len(TEST_NAMES) else ""
            if command not in TEST_NAMES:
                print("Unknown test. No hardware was initialised.")
                continue
            if command.startswith("crasher_"):
                print("Press and release this switch several times during sampling.")
            elif command in ("i2c", "gravity"):
                print("Expected I2C address: 0x{:02x}".format(SENSOR_CONFIG["gravity"]["address"]))
                if command == "gravity":
                    print("Move a flat target 100-500 mm away from the sensor.")
            else:
                print("Move black and white surfaces under the selected tracker(s).")
            if command != "i2c":
                print("{} samples, {} ms delay between reads. Ctrl+C exits to REPL.".format(
                    SAMPLES, INTERVAL_MS
                ))
            test_func(command)
    except (KeyboardInterrupt, EOFError):
        print("\nSensor bench stopped; returning to REPL.")


if __name__ == "__main__":
    main()
