"""Sound meter: the sound level in dB SPL on a gauge, every 200 ms.

The microphone measures the sound over windows of 200 ms. Each time a
window completes, the screen shows its level on a gauge from 30 to 100 dB
SPL, the loudest level since the start, and the console prints both.

read() gives an estimate in dB SPL, from about 30 (a quiet room, the noise
of the microphone) to 100 (the digital clipping) at the default volume. It
uses the sensitivity of the datasheet, plus the calibration stored on the
board when there is one. It is not A-weighted: a low rumble reads louder
than on a sound meter in dB(A).

Hardware:
    - IMP34DT05 PDM microphone (every release)
    - Round screen, chosen by steami for the board release:
      SSD1327 128x128 on V1a/V1b, GC9A01 240x240 on V1c
"""

from time import sleep_ms

from steami import Microphone, Screen
from steami_screen import GREEN, RED, YELLOW

WINDOW_MS = 200  # one reading per window
GAUGE_MIN = 30   # dB SPL: about the noise of the microphone
GAUGE_MAX = 100  # dB SPL: the digital clipping at the default volume
LOUD_DB = 60     # gauge colour: green below, yellow from here
VERY_LOUD_DB = 80  # red from here

# The screen first: its frame needs one large block of RAM, which the
# microphone buffers (about 6600 bytes) would otherwise split.
screen = Screen()
screen.begin()

mic = Microphone()
if not mic.begin():
    print("No microphone:", mic.error())
    screen.clear()
    screen.title("SOUND METER")
    screen.subtitle("No microphone", mic.error())
    screen.show()
    while True:
        sleep_ms(1000)

mic.set_window(WINDOW_MS)
print("Microphone:", mic.chip())


def color_of(db):
    if db >= VERY_LOUD_DB:
        return RED
    if db >= LOUD_DB:
        return YELLOW
    return GREEN


def draw(db, loudest):
    screen.clear()
    # gauge() first: the texts are drawn over the arc.
    screen.gauge(db, GAUGE_MIN, GAUGE_MAX, color=color_of(db))
    screen.title("SOUND")
    if db == db:  # False for nan
        screen.value("{:.0f}".format(db), unit="dB SPL")
    else:
        screen.value("--", unit="dB SPL")
    screen.subtitle("max {:.0f}".format(loudest))
    screen.show()


loudest = 0.0
while True:
    if mic.level_ready():
        db = mic.read()
        if db > loudest:  # False for nan
            loudest = db
        print("{:.1f} dB SPL (max {:.1f})".format(db, loudest))
        draw(db, loudest)
    sleep_ms(10)
