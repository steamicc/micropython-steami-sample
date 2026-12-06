# Buzzer self-test

The board listens to its own buzzer. It plays 2000, 3000 and 4000 Hz, and
for each tone measures the strongest frequency heard by the microphone,
next to the buzzer on the board. A tone passes when the measured frequency
is within 1 % of the played one. It checks that both the buzzer and the
microphone work, without any other equipment.

## Hardware

- 1 STeaMi board, any release (V1a, V1b or V1c)
- Firmware v0.44.0 or later (see [`sound/README.md`](../README.md))

## Run

```bash
cd sound/buzzer_self_test
mpremote mount . run main.py
```

The test lasts a few seconds and runs once: run it again to repeat it, or
press RESET when it is installed as `main.py` on the board. Keep the room
quiet while it runs.

## Output

The serial console prints the background level, one line per tone and a
summary:

```
Background level: <level> dB SPL
Played 2000 Hz, heard <frequency> Hz (<level> dB SPL): PASS
Played 3000 Hz, heard <frequency> Hz (<level> dB SPL): PASS
Played 4000 Hz, heard <frequency> Hz (<level> dB SPL): PASS
Result: 3/3 tones recognised - SELF-TEST PASSED
```

The screen shows the tone being played, then `PASS` or `FAIL` with the
number of tones recognised.

A failed tone says why:

| Line ends with | Meaning |
| --- | --- |
| `FAIL (too quiet)` | every measure was below 50 dB SPL: the buzzer did not sound, or the microphone hears nothing |
| `FAIL (harmonic x2)` | the microphone heard a multiple of the played frequency (see below) |
| `FAIL` | another frequency: a loud noise in the room, or a fault |

## How it works

- **Tone**: `steami.tone(f)` plays a square wave on the buzzer until
  `steami.no_tone()`.
- **Measure**: after 100 ms for the sound to settle, `mic.frequency()` is
  called three times (32 ms of sound each) and the median is kept, so one
  disturbed measure does not fail the tone.
- **Tolerance**: the microphone clock comes from the crystal of the board,
  so 1 % leaves a wide margin.
- **Range**: the buzzer is a small piezo that resonates near 3 kHz. Below
  2 kHz, one of its harmonics comes out louder than the tone itself (1000 Hz
  is heard at 3000 Hz), so the test stays between 2000 and 4000 Hz.
- **Screen first**: the screen is created and started before the
  microphone (see [`sound/README.md`](../README.md)).
