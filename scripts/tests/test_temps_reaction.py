# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/temps-reaction/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'temps-reaction'


class Stop(Exception):
    """Ends the simulated program."""


class World:
    def __init__(self, plan, events=(), limit_ms=200000, interrupt_at=None):
        self.now = 0
        self.plan = list(plan)  # per trial: ('early', ms after start) | ('react', ms) | ('none',)
        self.events = list(events)  # (time, button name)
        self.limit_ms = limit_ms
        self.interrupt_at = interrupt_at
        self.signal_at = None
        self.press_at = None
        self.led = False
        self.led_log = []
        self.tones = []
        self.pages = []
        self.lines = []
        self.disk = True
        self.disk_fails = False

    def schedule(self, start_ms):
        """Called when a trial starts waiting (randint): arms the press of this trial."""
        self.signal_at = None
        self.press_at = None
        item = self.plan.pop(0) if self.plan else ('none',)
        if item[0] == 'early':
            self.press_at = start_ms + item[1]
        self.reaction = item[1] if item[0] == 'react' else None

    def signal(self):
        self.signal_at = self.now
        if self.reaction is not None:
            self.press_at = self.now + self.reaction


@pytest.fixture
def run(monkeypatch):
    def go(world):
        clock = types.ModuleType('time')

        def sleep_ms(ms):
            world.now += ms
            if world.interrupt_at is not None and world.now >= world.interrupt_at:
                raise KeyboardInterrupt
            if world.now > world.limit_ms:
                raise Stop

        clock.sleep_ms = sleep_ms
        clock.ticks_ms = lambda: world.now
        clock.ticks_diff = lambda a, b: a - b
        rnd = types.ModuleType('random')

        def randint(a, b):
            world.schedule(world.now)
            return 2000

        rnd.randint = randint

        class Buttons:
            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                world.now += 1  # a read costs a little
                for event in world.events:
                    if event[1] == name and event[0] <= world.now:
                        world.events.remove(event)
                        return True
                if name == 'A' and world.press_at is not None and world.now >= world.press_at:
                    world.press_at = None
                    return True
                return False

        class Led:
            GREEN = 'GREEN'

            def on(self, color):
                world.led = True
                world.led_log.append(('on', world.now))
                world.signal()

            def off(self, color=None):
                world.led = False
                world.led_log.append(('off', world.now))

        class Screen:
            def __init__(self):
                self.cur = []

            def begin(self):
                return True

            def clear(self):
                self.cur = []

            def title(self, text):
                self.cur.append(str(text))

            def value(self, text, unit=None):
                self.cur.append(str(text) + (' ' + unit if unit else ''))

            def subtitle(self, *texts):
                self.cur.extend(str(t) for t in texts)

            def show(self):
                world.pages.append(list(self.cur))

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                return world.disk

            def write_line(self, text):
                if not world.disk or world.disk_fails:
                    return False
                world.lines.append(text)
                return True

            def is_empty(self):
                return not world.lines

            def clear(self):
                world.lines.clear()
                return True

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Led = Led
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        steami.Steami = types.SimpleNamespace(
            daplink_flash=lambda: types.SimpleNamespace(
                read_sector=lambda n: b''.join(x.encode() + b'\n' for x in world.lines).ljust(
                    256, b'\xff'
                )[:256]
            )
        )

        def tone(freq, ms=0):
            world.tones.append((freq, ms, world.now))
            world.signal()

        steami.tone = tone
        for name, module in (('time', clock), ('random', rnd), ('steami', steami)):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        try:
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        except Stop:
            pass
        except KeyboardInterrupt:
            pass
        return world

    return go


def csv_rows(world):
    return [line.split(';') for line in world.lines[1:]]


def text(world):
    return [t for page in world.pages for t in page]


def test_a_series_of_five_records_five_trials_and_shows_the_mean(run) -> None:
    world = run(World([('react', 250)] * 5, events=[(50, 'A')]))
    assert world.lines[0] == 'essai;signal;distraction;temps_ms'
    rows = csv_rows(world)
    assert [r[0] for r in rows] == ['1', '2', '3', '4', '5']
    assert all(r[1:3] == ['son', 'non'] for r in rows)
    assert all(245 <= int(r[3]) <= 260 for r in rows)
    assert any(t.startswith('moy.') for t in text(world))
    assert len(world.tones) == 5
    assert world.tones[0][:2] == (880, 200)


def test_a_press_before_the_signal_is_too_early_and_the_trial_is_redone(run) -> None:
    world = run(World([('early', 500)] + [('react', 250)] * 5, events=[(50, 'A')]))
    assert 'Trop tôt' in text(world)
    assert len(csv_rows(world)) == 5
    assert len(world.tones) == 5  # the early trial gave no signal


def test_a_reaction_under_100_ms_is_too_early_and_not_recorded(run) -> None:
    world = run(World([('react', 60)] + [('react', 250)] * 5, events=[(50, 'A')]))
    assert 'Trop tôt' in text(world)
    rows = csv_rows(world)
    assert len(rows) == 5
    assert all(int(r[3]) >= 100 for r in rows)


def test_no_press_in_three_seconds_is_no_answer_and_redone(run) -> None:
    world = run(World([('none',)] + [('react', 250)] * 5, events=[(50, 'A')]))
    assert 'Pas de réponse' in text(world)
    assert len(csv_rows(world)) == 5


def test_the_press_that_starts_the_series_is_not_an_answer(run) -> None:
    world = run(World([('react', 250)] * 5, events=[(50, 'A'), (51, 'A')]))
    assert len(csv_rows(world)) == 5
    assert 'Trop tôt' not in text(world)


def test_the_settings_are_frozen_during_the_series(run) -> None:
    events = [(50, 'A'), (3000, 'RIGHT'), (3100, 'UP')]
    world = run(World([('react', 250)] * 5, events=events))
    rows = csv_rows(world)
    assert all(r[1:3] == ['son', 'non'] for r in rows)


def test_right_and_up_change_the_signal_and_the_distraction_at_rest(run) -> None:
    events = [(10, 'RIGHT'), (20, 'UP'), (50, 'A')]
    world = run(World([('react', 250)] * 5, events=events))
    rows = csv_rows(world)
    assert all(r[1:3] == ['lumiere', 'oui'] for r in rows)
    assert world.tones == []


def test_the_led_is_off_after_200_ms_without_delaying_the_read(run) -> None:
    events = [(10, 'LEFT'), (50, 'A')]
    world = run(World([('react', 350)] * 5, events=events))
    ons = [t for kind, t in world.led_log if kind == 'on']
    first_off = [t for kind, t in world.led_log if kind == 'off' and t >= ons[0]][0]
    assert 200 <= first_off - ons[0] < 230
    assert world.led is False
    assert all(300 <= int(r[3]) <= 400 for r in csv_rows(world))


def test_the_led_is_off_on_keyboard_interrupt_while_lit(run) -> None:
    events = [(10, 'LEFT'), (50, 'A')]
    world = run(World([('none',)], events=events, interrupt_at=2150))
    assert any(kind == 'on' for kind, _ in world.led_log)
    assert world.led is False


def test_without_disk_the_result_page_says_so(run) -> None:
    world = World([('react', 250)] * 5, events=[(50, 'A')])
    world.disk = False
    run(world)
    assert 'Pas de disque' in text(world)
    assert world.lines == []


def test_a_failing_write_says_so_on_the_result_page(run) -> None:
    world = World([('react', 250)] * 5, events=[(50, 'A')])
    world.disk_fails = True
    run(world)
    # the header is refused too: the recorder is not ready from the start
    assert 'Pas de disque' in text(world)
