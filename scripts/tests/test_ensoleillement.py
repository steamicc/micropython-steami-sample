# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/ensoleillement/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'ensoleillement'
HEADER = 'temps_s;lumiere_pct'
TICKS_PERIOD = 1 << 30  # ticks_ms() of MicroPython wraps there

MAX_LINE = 14  # characters per title or subtitle line: whole on 240 px and 128 px (checked with
# the real steami_screen); a longer text is cut by the round screen.
LONG_OK = ('A : sans fichier',)  # page « Autre fichier » of releve.py: whole on 240 px only


def check_width(kind, text):
    assert len(str(text)) <= MAX_LINE or text in LONG_OK, (
        f'{kind} too long for the screen: {text!r}'
    )


class Stop(Exception):
    """Ends the simulated program."""


class World:
    def __init__(self, events=(), light=lambda now: 50.0, limit_ms=200000, start=0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        self.events = sorted(events)  # presses of A, ms
        self.light = light  # percent at a time, or nan
        self.limit_ms = limit_ms
        self.write_ms = 0
        self.pages = []  # (time, texts)
        self.lines = []
        self.disk = True
        self.fails = []  # (from, to): the writes are refused
        self.asleep = 0  # longest time without a read of A

    def rows(self):
        return [line.strip().split(';') for line in self.lines[1:]]

    def page_at(self, ms):
        return [texts for at, texts in self.pages if at <= ms][-1]


@pytest.fixture
def run(monkeypatch):
    def go(world):
        clock = types.ModuleType('time')

        def sleep_ms(ms):
            world.now += ms
            if world.now > world.limit_ms:
                raise Stop

        def ticks_diff(a, b):
            half = TICKS_PERIOD // 2
            return (a - b + half) % TICKS_PERIOD - half

        clock.sleep_ms = sleep_ms
        clock.ticks_ms = lambda: (world.start + world.now) % TICKS_PERIOD
        clock.ticks_diff = ticks_diff

        class Buttons:
            read_at = None

            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                if name != 'A':
                    return False
                if self.read_at is not None:
                    world.asleep = max(world.asleep, world.now - self.read_at)
                self.read_at = world.now
                pressed = False
                while world.events and world.events[0] <= world.now:
                    world.events.pop(0)
                    pressed = True
                return pressed

        class Screen:
            def begin(self):
                return True

            def clear(self):
                self.cur = []

            def title(self, text):
                check_width('title', text)
                self.cur.append(str(text))

            def value(self, text, unit=None):
                self.cur.append(str(text) + (' ' + unit if unit else ''))

            def subtitle(self, *texts):
                for t in texts:
                    check_width('subtitle', t)
                self.cur.extend(texts)

            def show(self):
                world.pages.append((world.now, self.cur))

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('SOLEIL', 'CSV')
                return world.disk

            def write_line(self, text):
                world.now += world.write_ms
                if any(a <= world.now < b for a, b in world.fails):
                    return False
                world.lines.append(text)
                return True

            def clear(self):
                world.lines.clear()
                return True

        class LightSensor:
            def light_level(self):
                return world.light(world.now)

        def read_sector(n):
            return b''.join(x.encode() + b'\n' for x in world.lines).ljust(256, b'\xff')[:256]

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        flash = types.SimpleNamespace(read_sector=read_sector)
        steami.Steami = types.SimpleNamespace(daplink_flash=lambda: flash if world.disk else None)
        jacdac = types.ModuleType('jacdac')
        jacdac.LightSensor = LightSensor
        for name, module in (('time', clock), ('steami', steami), ('jacdac', jacdac)):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        with pytest.raises(Stop):
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


def times(world):
    return [int(row[0]) for row in world.rows()]


@pytest.fixture
def pure(run, monkeypatch):
    """The functions of the program, without its loop (the clock stops it at once)."""
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    start = source.index('def prochaine_echeance')
    end = source.index('\n\n\n', start)
    scope = {'PERIODE_S': 60}
    exec(source[start:end], scope)
    return scope['prochaine_echeance']


def test_the_next_deadline_is_the_next_whole_period(pure) -> None:
    assert pure(0) == 60000
    assert pure(59999) == 60000
    assert pure(60000) == 120000
    assert pure(60350) == 120000
    assert pure(150000) == 180000


def test_nothing_is_recorded_before_a(run) -> None:
    world = run(World())
    assert world.lines == [HEADER]
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'A : démarrer']


def test_the_first_measure_is_immediate_then_one_every_minute(run) -> None:
    world = run(World(events=[5000], light=lambda now: 12.34, limit_ms=200000))
    assert times(world) == [0, 60, 120, 180]
    assert world.rows()[0] == ['0', '12.3']
    assert world.page_at(30000) == ['Soleil', '12.3 %', '1 mesure', 'A : pause']


def test_the_deadlines_do_not_drift_with_slow_writes(run) -> None:
    world = World(events=[1000], limit_ms=3 * 3600000)
    world.write_ms = 700
    run(world)
    assert times(world) == [60 * k for k in range(180)]


def test_a_pause_stops_the_file_and_keeps_the_real_time(run) -> None:
    world = run(World(events=[1000, 71000, 200000], limit_ms=330000))
    # 0 and 60, pause at 70 s, resumed at 199 s: 240 and 300, on the same minutes.
    assert times(world) == [0, 60, 240, 300]
    assert world.page_at(100000) == ['Soleil', '50.0 %', 'en pause', 'A : reprendre']
    assert world.page_at(210000) == ['Soleil', '50.0 %', '2 mesures', 'A : pause']


def test_the_sensor_unplugged_shows_dashes_writes_no_line_and_comes_back(run) -> None:
    nan = float('nan')
    world = World(
        events=[1000],
        light=lambda now: nan if 50000 < now < 130000 else 40.0,
        limit_ms=200000,
    )
    run(world)
    assert times(world) == [0, 180]  # 60 and 120 are missing
    assert not any('nan' in line for line in world.lines)
    assert world.page_at(100000)[1] == '--'
    assert world.page_at(135000)[1] == '40.0 %'


def test_without_disk_the_screen_says_it_and_the_measures_go_on(run, capsys) -> None:
    world = World(events=[5000], limit_ms=130000)
    world.disk = False
    run(world)
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'sans fichier', 'A : pause']
    assert '60;50.0' in capsys.readouterr().out


def test_a_refused_write_is_said_and_tried_again_at_the_next_measure(run) -> None:
    world = World(events=[1000], limit_ms=200000)
    world.fails = [(55000, 70000)]
    run(world)
    assert times(world) == [0, 120, 180]
    assert world.lines[2].startswith('\n')  # the refused line may be written in part
    assert 'sans fichier' in world.page_at(100000)
    assert '3 mesures' in world.page_at(190000)


def test_the_file_of_another_program_is_never_written_after_the_choice_without_file(run) -> None:
    world = World(events=[0, 5000], limit_ms=130000)
    world.lines.append('autre;fichier')
    run(world)
    assert world.lines == ['autre;fichier']


def test_the_press_that_answers_the_recorder_does_not_start(run) -> None:
    world = World(events=[0], limit_ms=70000)
    world.lines.append('autre;fichier')
    run(world)
    assert world.pages[-1][1][-1] == 'A : démarrer'


def test_the_time_goes_on_when_ticks_ms_wraps(run) -> None:
    world = run(World(events=[1000], limit_ms=200000, start=TICKS_PERIOD - 90000))
    assert times(world) == [0, 60, 120, 180]


def test_a_is_read_often_and_the_page_is_drawn_only_when_it_changes(run) -> None:
    world = run(World(events=[1000], limit_ms=100000))
    assert world.asleep <= 50
    assert all(a[1] != b[1] for a, b in zip(world.pages, world.pages[1:]))
