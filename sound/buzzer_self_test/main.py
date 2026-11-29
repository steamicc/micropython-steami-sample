"""Buzzer self-test: the board listens to its own buzzer.

The program plays 2000, 3000 and 4000 Hz on the buzzer with steami.tone(),
and for each tone measures the strongest frequency heard by the microphone,
next to the buzzer on the board. A tone passes when the measured frequency
is within 1 % of the played one. It checks that both the buzzer and the
microphone work, and shows how a frequency is measured.

The tones stay between 2000 and 4000 Hz, the useful range of the buzzer:
it is a small piezo that resonates near 3 kHz. For a lower tone, one of its
harmonics comes out louder than the tone itself (1000 Hz is heard at
3000 Hz). When the measured frequency is a multiple of the played one, the
program says which harmonic it heard.

The test runs once; installed as main.py, it runs again at each RESET.

Hardware:
    - Buzzer on the SPEAKER pin (steami.tone)
    - IMP34DT05 PDM microphone (every release)
    - Round screen, chosen by steami for the board release:
      SSD1327 128x128 on V1a/V1b, GC9A01 240x240 on V1c
"""

from time import sleep_ms

from steami import Microphone, Screen, no_tone, tone
from steami_screen import GREEN, RED, WHITE

TONES_HZ = (2000, 3000, 4000)
TOLERANCE = 0.01  # 1 %
MEASURES = 3      # per tone, the median is kept
SETTLE_MS = 100   # let the sound settle before measuring
SILENCE_MS = 150  # between two tones
WINDOW_MS = 50    # level window, for the dB SPL printed with each tone
NAN = float("nan")

# The screen first: its frame needs one large block of RAM, which the
# microphone buffers (about 6600 bytes) would otherwise split.
screen = Screen()
screen.begin()

mic = Microphone()


def show(lines, text=None, color=WHITE, unit=None):
    screen.clear()
    screen.title("BUZZER TEST")
    if text is not None:
        screen.value(text, unit=unit, color=color)
    screen.subtitle(*lines)
    screen.show()


def median(values):
    """Median of the measures that are not nan; nan when there is none."""
    ordered = sorted(v for v in values if v == v)
    if not ordered:
        return NAN
    return ordered[len(ordered) // 2]


def heard_harmonic(played, heard):
    """The harmonic number (2, 3...) when heard is a multiple of played, else 0."""
    if not heard > 0:  # nan
        return 0
    n = round(heard / played)
    if n >= 2 and abs(heard - n * played) <= TOLERANCE * n * played:
        return n
    return 0


def test_tone(played):
    """Play one tone, measure it, print and return True when it passes."""
    show(("Playing",), str(played), unit="Hz")
    tone(played)
    sleep_ms(SETTLE_MS)
    measures = [mic.frequency() for _ in range(MEASURES)]
    db = mic.read()
    no_tone()

    heard = median(measures)  # nan when every measure was too quiet
    ok = abs(heard - played) <= TOLERANCE * played  # False for nan
    if ok:
        verdict = "PASS"
    elif heard != heard:
        verdict = "FAIL (too quiet)"
    else:
        n = heard_harmonic(played, heard)
        verdict = "FAIL (harmonic x{})".format(n) if n else "FAIL"
    print("Played {} Hz, heard {:.1f} Hz ({:.0f} dB SPL): {}".format(played, heard, db, verdict))
    sleep_ms(SILENCE_MS)
    return ok


if not mic.begin():
    print("No microphone:", mic.error())
    show(("No microphone", mic.error()))
else:
    mic.set_window(WINDOW_MS)
    sleep_ms(200)
    print("Background level: {:.1f} dB SPL".format(mic.read()))

    passed = 0
    for played in TONES_HZ:
        if test_tone(played):
            passed += 1

    result = "PASSED" if passed == len(TONES_HZ) else "FAILED"
    print("Result: {}/{} tones recognised - SELF-TEST {}".format(passed, len(TONES_HZ), result))
    lines = ("{}/{} tones".format(passed, len(TONES_HZ)), "RESET: again")
    if passed == len(TONES_HZ):
        show(lines, "PASS", GREEN)
    else:
        show(lines, "FAIL", RED)
