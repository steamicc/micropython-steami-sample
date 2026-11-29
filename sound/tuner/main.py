"""Tuner: the frequency of the sound and the nearest musical note.

frequency() records 512 samples (32 ms) and finds their strongest
frequency with an FFT. The program converts it into the nearest note of
the equal-tempered scale (A4 = 440 Hz) and the gap in cents (100 cents =
one semitone). Whistle, sing a note, or play one near the board.

Below MIN_DB dB SPL, frequency() returns nan: the strongest frequency of a
quiet sound is only noise, and the screen shows "--".

Hardware:
    - IMP34DT05 PDM microphone (every release)
    - Round screen, chosen by steami for the board release:
      SSD1327 128x128 on V1a/V1b, GC9A01 240x240 on V1c
"""

import math
from time import sleep_ms

from steami import Microphone, Screen
from steami_screen import GRAY, GREEN, YELLOW

MIN_DB = 50        # dB SPL: quieter sounds are not measured
A4_HZ = 440.0
IN_TUNE_CENTS = 5  # the note turns green within this gap
PERIOD_MS = 100

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
LN2 = math.log(2)  # math.log2 is not in every MicroPython firmware

# The screen first: its frame needs one large block of RAM, which the
# microphone buffers (about 6600 bytes) would otherwise split.
screen = Screen()
screen.begin()

mic = Microphone()
if not mic.begin():
    print("No microphone:", mic.error())
    screen.clear()
    screen.title("TUNER")
    screen.subtitle("No microphone", mic.error())
    screen.show()
    while True:
        sleep_ms(1000)


def note_of(hz):
    """(name with octave, gap in cents) of the note nearest to hz."""
    # MIDI note number: 69 is A4, one unit per semitone.
    midi = 69 + 12 * math.log(hz / A4_HZ) / LN2
    nearest = round(midi)
    cents = round((midi - nearest) * 100)
    name = NOTE_NAMES[nearest % 12] + str(nearest // 12 - 1)
    return name, cents


def draw(hz):
    screen.clear()
    screen.title("TUNER")
    if hz > 0:  # False for nan
        name, cents = note_of(hz)
        color = GREEN if abs(cents) <= IN_TUNE_CENTS else YELLOW
        screen.value(name, color=color)
        screen.subtitle("{:.1f} Hz".format(hz), "{:+d} cents".format(cents))
    else:
        screen.value("--", color=GRAY)
        screen.subtitle("Play a note")
    screen.show()


print("Make a sound: whistle, sing or play a note.")
while True:
    hz = mic.frequency(MIN_DB)
    if hz > 0:
        name, cents = note_of(hz)
        print("{:.1f} Hz  {} {:+d} cents".format(hz, name, cents))
    draw(hz)
    sleep_ms(PERIOD_MS)
