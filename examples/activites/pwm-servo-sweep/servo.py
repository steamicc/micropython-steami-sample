"""
Software servo for the STeaMi board, the MicroPython counterpart of the Arduino
Servo library: it drives a hobby servo from any pin, with or without a timer
channel.

Timer 2 runs at 50 Hz. Its update interrupt raises the pin at the start of each
20 ms period, and an output-compare interrupt on channel 1 lowers it after the
pulse width (1000 us at -90 degrees, 1500 us at 0, 2000 us at +90). Timer 1 is
left to the buzzer (steami.tone). Interrupt latency adds a few microseconds of
jitter, well below what a hobby servo resolves.

Usage:
    from servo import Servo
    servo = Servo("P0")
    servo.angle(45)        # or servo.write_us(1750)
    servo.detach()         # stop the pulses: the servo goes limp
"""

from pyb import Pin, Timer

FREQ_HZ = 50  # the standard servo frame: one pulse every 20 ms
PERIOD_US = 1_000_000 // FREQ_HZ
MIN_US = 1000
MAX_US = 2000


def angle_to_us(angle):
    """Pulse width in microseconds for an angle from -90 to +90 degrees."""
    angle = max(-90, min(90, angle))
    return 1500 + angle * 500 // 90


class Servo:
    def __init__(self, pin, timer_id=2):
        self._pin = Pin(pin, Pin.OUT_PP, value=0)
        self._timer_id = timer_id
        self._timer = None
        self._channel = None
        self._ticks_per_us = 0
        self._compare = 0

    # Interrupt handlers: no allocation, no float.
    def _rise(self, _timer):
        self._pin.value(1)
        # A new width takes effect here, at the start of a period: changing the
        # compare value mid-pulse could miss the falling edge for a whole frame.
        self._channel.compare(self._compare)

    def _fall(self, _timer):
        self._pin.value(0)

    def write_us(self, pulse_us):
        """Set the pulse width, clamped to 1000-2000 us. Starts the pulses on first use."""
        pulse_us = max(MIN_US, min(MAX_US, int(pulse_us)))
        if self._timer is None:
            # The first compare value needs the timer's tick rate.
            self._timer = Timer(self._timer_id, freq=FREQ_HZ)
            self._ticks_per_us = (self._timer.period() + 1) / PERIOD_US
            self._compare = int(pulse_us * self._ticks_per_us)
            self._channel = self._timer.channel(
                1, Timer.OC_TIMING, compare=self._compare, callback=self._fall
            )
            self._timer.callback(self._rise)
        else:
            self._compare = int(pulse_us * self._ticks_per_us)

    def angle(self, angle):
        """Move to an angle from -90 to +90 degrees."""
        self.write_us(angle_to_us(angle))

    def detach(self):
        """Stop the pulses and release the timer: the servo no longer holds its position."""
        if self._timer is not None:
            self._timer.callback(None)
            self._timer.deinit()
            self._timer = None
            self._channel = None
        self._pin.value(0)
