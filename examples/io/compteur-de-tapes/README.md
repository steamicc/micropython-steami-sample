# Tap counter

Counts the taps of the seven buttons (A, B, MENU, UP, DOWN, LEFT, RIGHT)
for 20 seconds, live on the screen. It lets you check that every short tap
is counted, on every button.

1. The screen shows `TAP COUNTER`, `Ready?` and a 3-2-1 countdown, one
   number per second. Taps made during the countdown are not counted.
2. For 20 seconds, the screen shows the number of taps of each button and
   the seconds left. A button tapped at least once is drawn brighter.
3. At the end, the screen shows the total of each button and of all of them,
   and `Press MENU`: a press on MENU starts again from the countdown.

The serial console prints each tap and the totals. The sample uses no LED
and no buzzer.

## Hardware

- 1 STeaMi board, any release (V1a, V1b or V1c)
- Firmware **v0.38.7 or later**: `Buttons.get_presses()` first ships in
  [v0.38.7](https://github.com/steamicc/micropython-steami-lib/releases/tag/v0.38.7).
  On an older firmware the sample stops with
  `AttributeError: 'Buttons' object has no attribute 'get_presses'`.

## Run

```bash
cd button/tap_counter
mpremote mount . run main.py
```

Wait for the end of the countdown, then tap the buttons.

## Example output

```
Get ready...
3
2
1
Go! Tap the buttons for 20 s.
A +1 (total 1)
A +1 (total 2)
UP +1 (total 1)
MENU +1 (total 1)
Totals:
  A     2
  B     0
  MENU  1
  UP    1
  DOWN  0
  LEFT  0
  RIGHT 0
  all   4
Press MENU to start again.
```

## How it works

- **Counting**: `buttons.get_presses(name)` returns the number of presses
  of that button since its last call, then starts again from 0. Several
  taps made between two reads are all counted. `was_pressed()` would give
  `True` once for all of them.
- **Before the window**: the program calls `get_presses()` once for each
  button just before the 20 seconds, to forget the taps made during the
  countdown.
- **Screen**: drawing a frame is slow, so the screen is redrawn only when a
  count changes or when the seconds left change. In between, the program
  reads the buttons every 5 ms.
- **Restart**: `buttons.wait_for_press()` returns the name of the next
  button pressed and ignores the presses made before the call. The program
  waits until it returns `"MENU"`.
- **Screen first**: the screen is created and started at the start of the
  program, before the buttons: its frame needs one large block of RAM.
- **Both screens**: the rows are placed with `screen.u()` and
  `screen.text_height()`, so the same layout fits the 128 px screen of a
  V1a/V1b and the 240 px screen of a V1c.

## Limits

A, B and MENU are caught by an interrupt: no tap is missed, even while the
screen is drawn. The D-pad (UP, DOWN, LEFT, RIGHT) is on the MCP23009E
expander, which keeps only the first change made since its last read: two
taps of the same D-pad button made during one frame drawing count as one.
See the [`steami` README](https://github.com/steamicc/micropython-steami-lib/tree/main/lib/steami#function-classes)
for the whole `Buttons` API.

## Tuning

| Constant | Default | Change it to |
| --- | --- | --- |
| `WINDOW_MS` | 20000 ms | count for a longer or a shorter time |
| `COUNTDOWN` | 3 s | start the window sooner or later |
