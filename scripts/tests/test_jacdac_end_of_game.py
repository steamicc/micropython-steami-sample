# SPDX-License-Identifier: GPL-3.0-or-later
"""At the end of a game, the Jacdac demos ask for the knob again when it is unplugged.

The whole program runs, on a fake screen, fake modules and a clock moved by sleep_ms().
"""

import random
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

EXAMPLES = Path(__file__).parents[2] / 'examples/communication'
ASK = 'Brancher : | Bouton rotatif'
LIMIT_MS = 120_000  # of a game that does not end


class Stop(Exception):
    """Ends the program."""


class Player:
    """Turns, presses, and looks at the screen; the modules and the clock ask it."""

    def __init__(self, end, step, presses):
        self.end = end  # what the last screen of a game says
        self.step = step  # clicks turned between two readings
        self.presses = presses  # while playing
        self.now = 0
        self.plugged = True
        self.clicks = 0
        self.turned = False  # since the last press
        self.pages = []  # what the screen showed, one text per show()
        self.acts = []  # (when, what to do) after the end of the first game

    def ended(self):
        return bool(self.pages) and self.end in self.pages[-1]

    def sleep_ms(self, ms):
        self.now += ms
        if self.now > LIMIT_MS:
            raise Stop
        while self.acts and self.now >= self.acts[0][0]:
            self.acts.pop(0)[1]()

    def show(self, page):
        self.pages.append(page)
        if self.end in page and not self.acts:
            self.on_end()

    def position(self):
        if not self.plugged:
            return float('nan')
        self.clicks += self.step
        self.turned = True
        return float(self.clicks)

    def was_pressed(self):
        turned, self.turned = self.turned, False
        return turned and self.plugged and self.presses and not self.ended()


def run(monkeypatch, example, player):
    class Screen:
        width = 240

        def begin(self):
            self.lines = []

        clear = begin

        def show(self):
            player.show(' | '.join(self.lines))

        def _write(self, *texts, **options):
            self.lines += [str(text) for text in texts if isinstance(text, str)]

        title = subtitle = text = value = gauge = face = _write

    class Module:
        def is_connected(self):
            return True

        def _ignore(self, *args):
            pass

        fill = clear = set_pixel = show = _ignore

        def was_detected(self):
            return True

    class RotaryButton(Module):
        def is_connected(self):
            return player.plugged

        def position(self):
            return player.position()

        def was_pressed(self):
            return player.was_pressed()

    def fake(name, **content):
        module = ModuleType(name)
        vars(module).update(content)
        monkeypatch.setitem(sys.modules, name, module)

    fake('steami', Screen=Screen, tone=lambda *args: None)
    fake('steami_screen', **dict.fromkeys(('GREEN', 'LIGHT', 'RED', 'WHITE', 'YELLOW'), 0))
    fake('jacdac', RotaryButton=RotaryButton, RgbRing=Module, MagnetSensor=Module)
    monkeypatch.setattr(time, 'sleep_ms', player.sleep_ms, raising=False)
    monkeypatch.setattr(time, 'ticks_ms', lambda: player.now, raising=False)
    monkeypatch.setattr(time, 'ticks_add', lambda a, b: a + b, raising=False)
    monkeypatch.setattr(time, 'ticks_diff', lambda a, b: a - b, raising=False)
    # The lowest of all: the code 0 0 0, and the red quarter in the sequence of simon.
    monkeypatch.setattr(random, 'randint', lambda low, high: low)
    monkeypatch.setattr(random, 'randrange', lambda stop: 0)
    path = EXAMPLES / example / 'main.py'
    with pytest.raises(Stop):
        exec(compile(path.read_text(encoding='utf-8'), str(path), 'exec'), {})  # noqa: S102


GAMES = {
    'jacdac-coffre-fort': ('OUVERT !', 0, True),
    'jacdac-simon': ('Perdu ! Appuyer', 5, True),  # another quarter than the red one
    'jacdac-un-deux-trois-soleil': ('GAGNÉ !', 5, False),
}


@pytest.fixture(params=GAMES)
def game(request):
    return request.param, Player(*GAMES[request.param])


def stop():
    raise Stop


def test_the_knob_unplugged_at_the_end_is_asked_for(monkeypatch, game):
    example, player = game
    seen = {}

    def unplug():
        player.plugged = False
        seen['before'] = player.pages[-1]

    def plug():
        seen['unplugged'] = player.pages[-1]
        player.plugged = True

    def look():
        seen['after'] = player.pages[-1]
        raise Stop

    def on_end():
        start = player.now
        player.acts = [(start + 5000, unplug), (start + 6000, plug), (start + 7000, look)]

    player.on_end = on_end
    run(monkeypatch, example, player)
    assert ASK in seen['unplugged']
    assert seen['after'] == seen['before']  # the end of the game is back


def test_a_press_at_the_end_starts_again(monkeypatch, game):
    example, player = game

    def press():
        player.was_pressed = lambda: True
        player.pages.append('pressed')

    def on_end():
        player.acts = [(player.now + 5000, press), (player.now + 8000, stop)]

    player.on_end = on_end
    run(monkeypatch, example, player)
    after = player.pages[player.pages.index('pressed') + 1 :]
    assert after and not any(ASK in page for page in after)


def test_nothing_is_drawn_again_while_the_knob_is_there(monkeypatch, game):
    example, player = game
    player.on_end = lambda: setattr(player, 'acts', [(player.now + 5000, stop)])
    run(monkeypatch, example, player)
    assert sum(player.end in page for page in player.pages) == 1
