# Tuner

Measures the frequency of the sound and shows the nearest musical note
(A4, C#5...) with the gap in cents. The note turns green within 5 cents of
the exact pitch. Whistle, sing a note, or play one near the board.

## Hardware

- 1 STeaMi board, any release (V1a, V1b or V1c)
- Firmware v0.44.0 or later (see [`sound/README.md`](../README.md))
- A sound source: voice, whistle, instrument, or a phone tone generator app

## Run

```bash
cd sound/tuner
mpremote mount . run main.py
```

## Screen

| Part | Content |
| --- | --- |
| Centre | nearest note and octave (`A4`), green within 5 cents, yellow otherwise; `--` when the sound is too quiet |
| Bottom | measured frequency in Hz and gap in cents (`+12 cents`: 12 hundredths of a semitone too high) |

## How it works

- **Frequency**: `mic.frequency(MIN_DB)` records 512 samples (32 ms at
  16 kHz) and finds their strongest frequency with an FFT. It returns `nan`
  when the sound is quieter than `MIN_DB` (50 dB SPL): the strongest
  frequency of a quiet sound is only noise.
- **Note**: in the equal-tempered scale each semitone multiplies the
  frequency by 2^(1/12), with A4 = 440 Hz. The MIDI note number
  `69 + 12 * log2(f / 440)` counts semitones from A4 (69); its nearest
  integer gives the note name and octave, and what is left, times 100,
  gives the gap in cents.
- **Screen first**: the screen is created and started before the
  microphone (see [`sound/README.md`](../README.md)).

## What to observe

- A tone generator app at 440 Hz should read `A4`, at 261.6 Hz `C4`.
- A voice is rich in harmonics: the strongest one is not always the
  fundamental, and the note can read one octave (or more) too high.
- The board buzzer is a poor source below 2 kHz: it resonates near 3 kHz,
  and one of its harmonics comes out louder than the tone played (see
  [`buzzer_self_test`](../buzzer_self_test/)).
