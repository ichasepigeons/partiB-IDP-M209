from machine import I2C, Pin
from utime import sleep_ms, ticks_diff, ticks_ms

from functions import Crasher, Gravity, Tracker


_RESERVED_OUTPUTS = (0, 1, 2, 3, 4, 5, 6, 7, 13, 15)


def _emit(verbose, record):
    if verbose:
        print(record)


def _pull(value):
    if value is None:
        return None
    if value == "up":
        return Pin.PULL_UP
    if value == "down":
        return Pin.PULL_DOWN
    raise ValueError("pull must be 'up', 'down' or None")


def _validate_config(config):
    digital = config["trackers"] + config["crashers"]
    names = tuple(item["name"] for item in digital)
    if len(names) != len(set(names)) or any(name in ("trackers", "i2c", "gravity") for name in names):
        raise ValueError("Sensor names must be unique and not use a group/test name")
    bus = config["gravity"]
    pins = tuple(item["pin"] for item in digital) + (bus["sda"], bus["scl"])
    for pin in pins:
        if type(pin) is not int or not (0 <= pin <= 22 or 26 <= pin <= 28):
            raise ValueError("Sensor GPIO must be GP0-GP22 or GP26-GP28")
        if pin in _RESERVED_OUTPUTS:
            raise ValueError("GP{} is reserved for PicoBot motors/servos".format(pin))
    if len(pins) != len(set(pins)):
        raise ValueError("Each sensor signal and I2C line must use a different GPIO")
    if bus["i2c_id"] not in (0, 1):
        raise ValueError("i2c_id must be 0 or 1")
    if bus["sda"] % 4 != 2 * bus["i2c_id"] or bus["scl"] % 4 != 2 * bus["i2c_id"] + 1:
        raise ValueError("SDA/SCL GPIOs do not match the configured I2C peripheral")
    if not 0x08 <= bus["address"] <= 0x77:
        raise ValueError("I2C address must be a usable 7-bit address")
    if not 0 <= bus["test_min_mm"] <= bus["test_max_mm"]:
        raise ValueError("Distance test bounds must satisfy 0 <= min <= max")


def _digital_inputs(selected, summary):
    inputs = []
    for kind, config in selected:
        name = config["name"]
        summary["current_sensor"] = name
        summary["sensors"][name] = {
            "gp": config["pin"],
            "pull": config["pull"],
            "samples": 0,
            "low_count": 0,
            "high_count": 0,
            "transitions": 0,
            "last": None,
        }
        if kind == "tracker":
            device = Tracker(config["pin"], line_level=config["line_level"], pull=_pull(config["pull"]))
            reader = device.get_line
        else:
            device = Crasher(config["pin"], active_level=config["active_level"], pull=_pull(config["pull"]))
            reader = device.get_pressed
        inputs.append((config, reader))
    return inputs


def _read_digital(inputs, summary):
    readings = {}
    for config, reader in inputs:
        name = config["name"]
        summary["current_sensor"] = name
        values = reader(diagnostics=True)
        values["gp"] = config["pin"]
        stats = summary["sensors"][name]
        raw = values["raw_level"]
        if stats["last"] is not None and raw != stats["last"]["raw_level"]:
            stats["transitions"] += 1
        stats["samples"] += 1
        stats["low_count"] += int(raw == 0)
        stats["high_count"] += int(raw == 1)
        stats["last"] = values
        readings[name] = values
    return readings


def _read_gravity(device, config, summary):
    summary["current_sensor"] = "gravity"
    raw = device.get_distance()
    summary["last_raw_mm"] = raw
    if type(raw) is not int or raw < 0:
        raise ValueError("VL53L0X distance must be a non-negative integer in millimetres")
    within = config["test_min_mm"] <= raw <= config["test_max_mm"]
    values = {
        "raw_mm": raw,
        "read_ok": True,
        "valid": None,
        "range_status": None,
        "within_test_range": within,
        "test_min_mm": config["test_min_mm"],
        "test_max_mm": config["test_max_mm"],
    }
    stats = summary["sensors"]["gravity"]
    stats["samples"] += 1
    stats["within_test_range_count"] += int(within)
    stats["min_raw_mm"] = raw if stats["min_raw_mm"] is None else min(stats["min_raw_mm"], raw)
    stats["max_raw_mm"] = raw if stats["max_raw_mm"] is None else max(stats["max_raw_mm"], raw)
    stats["last"] = values
    return {"gravity": values}


def run_sensor_test(sensor, config, samples=40, interval_ms=250, verbose=True):
    if samples is not None and (type(samples) is not int or samples < 1):
        raise ValueError("samples must be a positive integer or None for continuous sampling")
    if type(interval_ms) is not int or interval_ms < 1:
        raise ValueError("interval_ms must be a positive integer")
    _validate_config(config)
    available = [("tracker", item) for item in config["trackers"]]
    available += [("crasher", item) for item in config["crashers"]]
    selected = [item for item in available if item[1]["name"] == sensor]
    if sensor == "trackers":
        selected = [item for item in available if item[0] == "tracker"]
    if not selected and sensor not in ("i2c", "gravity"):
        raise ValueError("Unknown sensor test: " + str(sensor))

    started = ticks_ms()
    summary = {
        "event": "summary",
        "test": sensor,
        "reason": "initialising",
        "stage": "initialise",
        "completed_samples": 0,
        "sensors": {},
    }
    _emit(verbose, {
        "event": "start", "test": sensor, "requested_samples": samples, "interval_ms": interval_ms,
    })
    try:
        inputs = None
        device = None
        if selected:
            inputs = _digital_inputs(selected, summary)
        else:
            bus_config = config["gravity"]
            summary["current_sensor"] = sensor
            summary["stage"] = "i2c_initialise"
            bus = I2C(
                bus_config["i2c_id"], sda=Pin(bus_config["sda"]), scl=Pin(bus_config["scl"]),
                freq=bus_config["freq"],
            )
            summary["stage"] = "i2c_scan"
            addresses = bus.scan()
            summary["i2c_id"] = bus_config["i2c_id"]
            summary["sda_gp"] = bus_config["sda"]
            summary["scl_gp"] = bus_config["scl"]
            summary["scan_addresses"] = ["0x{:02x}".format(address) for address in addresses]
            summary["expected_address"] = "0x{:02x}".format(bus_config["address"])
            summary["expected_found"] = bus_config["address"] in addresses
            _emit(verbose, {
                "event": "i2c_scan", "i2c_id": bus_config["i2c_id"],
                "sda_gp": bus_config["sda"], "scl_gp": bus_config["scl"],
                "addresses": summary["scan_addresses"],
                "expected_address": summary["expected_address"], "expected_found": summary["expected_found"],
            })
            if sensor == "i2c":
                summary["reason"] = "scan_complete"
                return summary
            if not summary["expected_found"]:
                raise OSError("VL53L0X not found at " + summary["expected_address"] + "; check power, protection/interface wiring and SDA/SCL")
            summary["stage"] = "gravity_initialise"
            device = Gravity(i2c=bus, address=bus_config["address"])
            summary["sensors"]["gravity"] = {
                "samples": 0, "within_test_range_count": 0,
                "min_raw_mm": None, "max_raw_mm": None, "last": None,
            }
            _emit(verbose, {
                "event": "range_validity", "valid": None,
                "note": "Driver returns raw mm without range status; bounds are a plausibility check, not sensor validation.",
            })

        while samples is None or summary["completed_samples"] < samples:
            summary["stage"] = "read"
            if inputs is not None:
                readings = _read_digital(inputs, summary)
            else:
                readings = _read_gravity(device, config["gravity"], summary)
            summary["completed_samples"] += 1
            _emit(verbose, {
                "event": "sample", "test": sensor, "sample": summary["completed_samples"],
                "elapsed_ms": ticks_diff(ticks_ms(), started), "readings": readings,
            })
            if samples is None or summary["completed_samples"] < samples:
                summary["stage"] = "wait"
                sleep_ms(interval_ms)
        summary["reason"] = "complete"
        return summary
    except KeyboardInterrupt:
        summary["reason"] = "keyboard_interrupt"
        raise
    except Exception as error:
        summary["reason"] = "exception"
        summary["error"] = repr(error)
        raise
    finally:
        summary["elapsed_ms"] = ticks_diff(ticks_ms(), started)
        for stats in summary["sensors"].values():
            if "transitions" in stats:
                stats["response"] = "changed" if stats["transitions"] else "no_change_observed"
        _emit(verbose, summary)
