from machine import Pin, PWM

from utime import sleep

class Motor:
    def __init__(self, dirPin, PWMPin):
        self.mDir = Pin(dirPin, Pin.OUT)  # set motor direction pin
        self.pwm = PWM(Pin(PWMPin))  # set motor pwm pin
        self.pwm.freq(1000)  # set PWM frequency
        self.pwm.duty_u16(0)  # set duty cycle - 0=off
        
    def off(self):
        self.pwm.duty_u16(0)
        
    def Forward(self, speed=50):
        self.mDir.value(0)                     # forward = 0 reverse = 1 motor
        self.pwm.duty_u16(int(65535 * speed / 100))  # speed range 0-100 motor

    def Reverse(self, speed=50):
        self.mDir.value(1)
        self.pwm.duty_u16(int(65535 * speed / 100))

def test_input_poll():
    "Simple poll of input"
    motor1 = Motor(dirPin=4, PWMPin=5)
    motor2 = Motor(dirPin=7, PWMPin=6)
    input1_pin = 19  # Pin 18 = GP18 (labelled 24 on the jumper)
    input2_pin = 18
    input1 = Pin(input1_pin, Pin.IN, Pin.PULL_UP) # Think carefully whether you need pull up or pull down
    input2 = Pin(input2_pin, Pin.IN, Pin.PULL_UP)
    # input1.irq(handler=input_irq)
    # input2.irq(handler=input_irq)
    accum_err = 0.0

    k_i = 1.0
    k_p = 5.0

    accum_err = 0.0

    sleep(0.5)
    motor1.Forward(speed=50)
    motor2.Forward(speed=50)

    while True:
        # Poll the value
        value1 = input1.value()
        value2 = input2.value()
        value1 *= -1
        value2 *= -1
        err = value2 - value1
        # accum_err += err

        u = k_i * accum_err + k_p * err

        speed1 = int(50 - u)
        speed2 = int(50 + u)
        motor1.Forward(speed = speed1)
        motor2.Forward(speed = speed2)

        print(f"{value1}, {value2}, {u}, {speed1}, {speed2}")
        # sleep(0.2)


def input_irq(p):
    "Interrupt handler"
    # print(p)
    value = p.value()
    print(f"Input changed, value={value}")


def test_input_irq():
    "More advanced, interrupt based input handling"
    input_pin = 18  # Pin 18 = GP18 (labelled 24 on the jumper)
    input = Pin(input_pin, Pin.IN, Pin.PULL_UP) # Think carefully whether you need pull up or pull down
    input.irq(handler=input_irq) # Register irq, you could also consider rising and falling edges c.f. https://docs.micropython.org/en/latest/library/machine.Pin.html

    while True:
        pass # irq handling does the rest in this instance


if __name__ == "__main__":
    test_input_poll()
    # test_input_irq()