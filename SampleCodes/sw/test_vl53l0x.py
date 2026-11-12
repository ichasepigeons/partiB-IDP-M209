from machine import Pin, I2C
from libs.VL53L0X.VL53L0X import VL53L0X
from utime import sleep

def test_vl53l0x():
    # I2C0: SDA = GP8, SCL = GP9. Use 100 kHz while troubleshooting.
    i2c_bus = I2C(id=0, sda=Pin(8), scl=Pin(9), freq=100000)
    sleep(0.1)
    devices = i2c_bus.scan()
    print("I2C devices:", [hex(address) for address in devices])
    # MicroPython uses 7-bit addresses: VL53L0X defaults to 0x29 (41).
    if 0x29 not in devices:
        raise RuntimeError(
            "No device at VL53L0X address 0x29. Check SDA=GP8, SCL=GP9, "
            "sensor power, common GND, and that XSHUT is not held low."
        )
    
    # Setup vl53l0 object
    vl53l0 = VL53L0X(i2c_bus)
    vl53l0.set_Vcsel_pulse_period(vl53l0.vcsel_period_type[0], 18)
    vl53l0.set_Vcsel_pulse_period(vl53l0.vcsel_period_type[1], 14)


    while True:
        print("Starting vl53l0...")

        # Start device
        vl53l0.start()

        # Read ten samples
        for _ in range(10):
            distance = vl53l0.read()
            print(f"Distance = {distance}mm")  # Check calibration!
            sleep(0.5)
        
        # Stop device
        vl53l0.stop()


if __name__ == "__main__":
    test_vl53l0x()
