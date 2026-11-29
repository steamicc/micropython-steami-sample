# Sound examples

These examples use the IMP34DT05 PDM microphone of the board through
`steami.Microphone`, on every release (V1a, V1b and V1c). They need the
STeaMi MicroPython firmware **v0.44.0 or later** from the
[micropython-steami-lib releases](https://github.com/steamicc/micropython-steami-lib/releases):
the microphone driver has a C part, frozen into the firmware, so copying
`.py` files onto an older firmware is not enough. Before v0.43.0,
`from steami import Microphone` stops with `AttributeError: Microphone`;
v0.43.0 has the microphone but does not apply the calibration stored on the
board.

| Example | What it does | What it teaches |
| --- | --- | --- |
| [`sound_meter/`](sound_meter/) | Sound level in dB SPL on a gauge, every 200 ms | Level windows, `level_ready()`, `read()` |
| [`clap_led/`](clap_led/) | Each hand clap turns the blue LED on or off | Short windows, `is_loud()`, ignoring the echo |
| [`tuner/`](tuner/) | Frequency of a note and its name (A4, C#5...) | `frequency()`, notes and cents |
| [`buzzer_self_test/`](buzzer_self_test/) | The board plays 2, 3 and 4 kHz and checks what it hears | `steami.tone()` and `frequency()` together |

Run an example with:

```bash
cd sound/sound_meter
mpremote mount . run main.py
```

## Create the Screen before the Microphone

The microphone takes about 6600 bytes of RAM (DMA buffers, sample ring and
filter), and the screen frame needs one large block (28 800 bytes on a V1c,
8 192 on a V1a/V1b). Create the screen and call `begin()` on it **first** in
the program, then create the microphone:

```python
from steami import Microphone, Screen

screen = Screen()
screen.begin()       # the frame first, while the RAM is in one piece

mic = Microphone()
mic.begin()
```

The other way round, the microphone buffers can split the free RAM, and the
screen (or the microphone) reports `not enough RAM` (E31).

## About the readings

- `read()` is an **estimate** in dB SPL, from the sensitivity of the
  microphone datasheet: from about 30 (a quiet room, the noise of the
  microphone) to 100 (the digital clipping) at the default volume. When the
  board holds a microphone calibration (key `mi`, written by
  `steami_config/examples/calibrate_microphone.py` of micropython-steami-lib
  against a sound level meter), `read()` includes it.
- The level is not A-weighted: a low rumble reads louder than on a sound
  meter in dB(A).
- Each level reading covers one window (`set_window(ms)`, 100 ms by
  default): 200 ms suits a sound meter that redraws the screen, 10 to 20 ms
  catches hand claps.
- `frequency()` records 512 samples (32 ms) and returns the strongest
  frequency, or `nan` when the sound is quieter than its `min_db` (50 dB SPL
  by default).

See the [`steami` README](https://github.com/steamicc/micropython-steami-lib/tree/main/lib/steami#microphone)
for the whole `Microphone` API.
