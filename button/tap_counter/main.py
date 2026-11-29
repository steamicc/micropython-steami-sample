"""Tap counter: the taps of the seven buttons, live on the screen, for 20 s.

A 3-2-1 countdown, then 20 seconds during which the screen shows how many
times each button (A, B, MENU, UP, DOWN, LEFT, RIGHT) was tapped and the
seconds left. At the end the screen shows the totals; a press on MENU starts
again. The serial console prints each tap and the totals.

It checks that every short tap is counted: get_presses() returns all the
presses made since its last call, where was_pressed() would merge several
taps into one. Drawing a frame is slow, so the screen is redrawn only when a
count changes or once per second, and the buttons are read in between.

No LED and no buzzer: only the screen and the console.

Hardware:
    - Buttons A, B and MENU, and the D-pad (MCP23009E expander)
    - Round screen, chosen by steami for the board release:
      SSD1327 128x128 on V1a/V1b, GC9A01 240x240 on V1c
"""

from time import sleep_ms, ticks_diff, ticks_ms

from steami import Buttons, Screen
from steami_screen import GRAY, GREEN, LIGHT, WHITE, YELLOW

NAMES = ("A", "B", "MENU", "UP", "DOWN", "LEFT", "RIGHT")
COUNTDOWN = 3       # seconds of the 3-2-1 countdown
WINDOW_MS = 20000   # length of the counting window
POLL_MS = 5         # pause between two reads of the buttons
ROW_CHARS = 10      # "RIGHT" and its count on one row: "RIGHT   12"

# The screen first: its frame needs one large block of RAM.
screen = Screen()
screen.begin()

buttons = Buttons()
if not buttons.begin():
    print("D-pad unavailable:", buttons.error())


def draw_countdown(n):
    screen.clear()
    screen.title("TAP COUNTER")
    screen.value(n, label="Ready?", color=YELLOW, scale=3)
    screen.subtitle("Tap for {} s".format(WINDOW_MS // 1000))
    screen.show()


def draw_counts(title, counts, footer, footer_color):
    # One row per button, its name on the left and its count on the right,
    # in a column centred on the screen. A button tapped at least once is
    # drawn brighter.
    screen.clear()
    screen.title(title)
    x = (screen.width - ROW_CHARS * 8) // 2  # 8 px per character, both screens
    y = screen.u(30)
    step = screen.text_height() + screen.u(2)
    for i, name in enumerate(NAMES):
        row = "{:<5}{:>5}".format(name, counts[i])
        screen.text(row, (x, y + i * step), WHITE if counts[i] else GRAY)
    screen.subtitle(footer, color=footer_color)
    screen.show()


def forget_taps():
    # get_presses() returns the presses since its last call: read once to drop
    # the taps made before the window.
    for name in NAMES:
        buttons.get_presses(name)


def read_taps(counts):
    # Add the taps of each button since the last read. Returns True if a
    # count changed.
    changed = False
    for i, name in enumerate(NAMES):
        n = buttons.get_presses(name)
        if n:
            counts[i] += n
            changed = True
            print("{} +{} (total {})".format(name, n, counts[i]))
    return changed


def count_taps():
    # Read every button until the end of the window, redraw when a count
    # changed or when the seconds left changed. Returns the counts.
    counts = [0] * len(NAMES)
    forget_taps()
    start = ticks_ms()
    shown_left = None
    changed = True
    while True:
        elapsed = ticks_diff(ticks_ms(), start)
        if elapsed >= WINDOW_MS:
            # A last read: taps made during the last redraw or pause are
            # still in the window.
            read_taps(counts)
            return counts
        if read_taps(counts):
            changed = True
        left = (WINDOW_MS - elapsed + 999) // 1000  # whole seconds, rounded up
        if changed or left != shown_left:
            draw_counts("{} s left".format(left), counts, "Tap away!", LIGHT)
            shown_left = left
            changed = False
        sleep_ms(POLL_MS)


def print_totals(counts):
    print("Totals:")
    for i, name in enumerate(NAMES):
        print("  {:<5} {}".format(name, counts[i]))
    print("  all   {}".format(sum(counts)))


while True:
    print("Get ready...")
    for n in range(COUNTDOWN, 0, -1):
        t0 = ticks_ms()
        draw_countdown(n)
        print(n)
        while ticks_diff(ticks_ms(), t0) < 1000:
            sleep_ms(10)
    print("Go! Tap the buttons for {} s.".format(WINDOW_MS // 1000))
    counts = count_taps()
    print_totals(counts)
    draw_counts("TOTAL {}".format(sum(counts)), counts, "Press MENU", GREEN)
    print("Press MENU to start again.")
    # wait_for_press() drops the presses made before the call.
    while buttons.wait_for_press() != "MENU":
        pass
