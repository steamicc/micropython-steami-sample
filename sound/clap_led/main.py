"""Clap switch: each hand clap turns the blue LED on or off.

The microphone measures the sound over short 10 ms windows, so a clap (a
loud sound of a few milliseconds) stands out from the background. A window
louder than CLAP_DB counts as a clap. After a clap, the program ignores the
sound for HOLD_OFF_MS, so that the echo of the same clap does not count
twice.

The screen is redrawn only after a clap, during the hold-off: drawing a
frame takes longer than a window, and a clap made while drawing would be
missed.

Hardware:
    - IMP34DT05 PDM microphone (every release)
    - Blue LED (pyb.LED(3))
    - Round screen, chosen by steami for the board release:
      SSD1327 128x128 on V1a/V1b, GC9A01 240x240 on V1c
"""

from time import sleep_ms, ticks_diff, ticks_ms

import pyb
from steami import Microphone, Screen
from steami_screen import BLUE, GRAY

WINDOW_MS = 10     # short windows: a clap fills a good part of one
CLAP_DB = 80       # dB SPL: raise it in a noisy room, lower it for far claps
HOLD_OFF_MS = 300  # ignore the echo of a clap

# The screen first: its frame needs one large block of RAM, which the
# microphone buffers (about 6600 bytes) would otherwise split.
screen = Screen()
screen.begin()

led = pyb.LED(3)  # blue; the board LEDs are on or off (no dimming)
led.off()

mic = Microphone()
if not mic.begin():
    print("No microphone:", mic.error())
    screen.clear()
    screen.title("CLAP SWITCH")
    screen.subtitle("No microphone", mic.error())
    screen.show()
    while True:
        sleep_ms(1000)

mic.set_window(WINDOW_MS)


def draw(on, claps):
    screen.clear()
    screen.title("CLAP SWITCH")
    if on:
        screen.value("ON", color=BLUE)
    else:
        screen.value("OFF", color=GRAY)
    screen.subtitle("Claps: {}".format(claps), "Clap your hands")
    screen.show()


on = False
claps = 0
draw(on, claps)
print("Clap your hands near the board.")

while True:
    if mic.level_ready() and mic.is_loud(CLAP_DB):
        clap_ms = ticks_ms()
        claps += 1
        on = not on
        if on:
            led.on()
        else:
            led.off()
        print("Clap #{}: LED {}".format(claps, "on" if on else "off"))
        draw(on, claps)
        # Wait for the end of the hold-off, then forget the windows of the echo.
        while ticks_diff(ticks_ms(), clap_ms) < HOLD_OFF_MS:
            sleep_ms(10)
        mic.read()
    sleep_ms(1)
