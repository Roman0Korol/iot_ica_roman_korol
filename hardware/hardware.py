import os
import threading
import time

from gpiozero import AngularServo, Buzzer, Device, LED, MotionSensor


class SmartMirrorHardware:
    def __init__(self, use_mock: bool = False):
        if use_mock:
            from gpiozero.pins.mock import MockFactory, MockPWMPin

            Device.pin_factory = MockFactory(pin_class=MockPWMPin)

        self.servo_on_angle = float(os.getenv("SERVO_ON_ANGLE", "15"))
        self.servo_off_angle = float(os.getenv("SERVO_OFF_ANGLE", "15"))
        self.servo_rest_angle = float(os.getenv("SERVO_REST_ANGLE", "6"))
        self.servo_hold = float(os.getenv("SERVO_HOLD_SECONDS", "0.45"))
        self.servo_retract = float(os.getenv("SERVO_RETRACT_SECONDS", "0.35"))

        self.pir = MotionSensor(23)
        self.buzzer = Buzzer(24, active_high=False, initial_value=False)
        self.led = LED(25)

        self.servo_on = AngularServo(
            12,
            min_angle=-90,
            max_angle=90,
            initial_angle=None,
            min_pulse_width=0.6 / 1000,
            max_pulse_width=2.4 / 1000,
        )
        self.servo_off = AngularServo(
            13,
            min_angle=-90,
            max_angle=90,
            initial_angle=None,
            min_pulse_width=0.6 / 1000,
            max_pulse_width=2.4 / 1000,
        )
        self.servo_lock = threading.Lock()

    def beep(self, repeat: int = 2):
        for _ in range(repeat):
            self.buzzer.on()
            time.sleep(0.12)
            self.buzzer.off()
            time.sleep(0.08)

    def press_switch(self, action: str) -> str:
        if action == "on":
            target, other = self.servo_on, self.servo_off
            angle, name = self.servo_on_angle, "servo_on"
        elif action == "off":
            target, other = self.servo_off, self.servo_on
            angle, name = self.servo_off_angle, "servo_off"
        else:
            raise ValueError(f"Unsupported switch action: {action}")

        with self.servo_lock:
            try:
                other.detach()
                target.angle = angle
                time.sleep(self.servo_hold)
                target.angle = self.servo_rest_angle
                time.sleep(self.servo_retract)
            finally:
                target.detach()
                other.detach()

        return name

    def close(self):
        self.led.off()
        self.buzzer.off()
        self.servo_on.detach()
        self.servo_off.detach()
        for dev in (self.servo_on, self.servo_off, self.led, self.buzzer, self.pir):
            dev.close()
