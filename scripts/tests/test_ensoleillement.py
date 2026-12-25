# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/ensoleillement/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import importlib
import re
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
LONG_OK = ('A : sans fichier',)  # question pages of releve.py: whole on 240 px only
MAX_BYTES = 16000  # the real limit of releve.py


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
        self.retries = []  # (time, full) of each Recorder.retry()
        self.reads = []  # times of the reads of the module
        self.searched = None  # pages drawn before the first use of the Jacdac bus

    def data(self):
        return ''.join(line + '\n' for line in self.lines)

    def rows(self):
        return [line.split(';') for line in self.data().split('\n')[1:] if line]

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
                if world.searched is None:
                    world.searched = len(world.pages)
                world.reads.append(world.now)
                return world.light(world.now)

        def read_sector(n):
            return world.data().encode()[n * 256 : (n + 1) * 256].ljust(256, b'\xff')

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
        recorder = importlib.import_module('releve').Recorder  # the real one
        retry = recorder.retry

        def counted(self):
            world.retries.append((world.now, self.full))
            return retry(self)

        monkeypatch.setattr(recorder, 'retry', counted)
        with pytest.raises(Stop):
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


def times(world):
    return [int(row[0]) for row in world.rows()]


@pytest.fixture
def pure():
    """The next deadline, without the loop of the program."""
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    start = source.index('def prochaine_echeance')
    end = source.index('\n\n\n', start)
    scope = {'PERIODE_S': 120}
    exec(source[start:end], scope)
    return scope['prochaine_echeance']


def dark(*spans):
    """No answer of the module between these times, 50 % otherwise."""
    return lambda now: float('nan') if any(a <= now < b for a, b in spans) else 50.0


def test_the_next_deadline_is_the_next_whole_period(pure) -> None:
    assert pure(0) == 120000
    assert pure(119999) == 120000
    assert pure(120000) == 240000
    assert pure(120350) == 240000
    assert pure(300000) == 360000


def test_the_longest_lines_of_40_hours_fit_in_one_file() -> None:
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    period = int(re.search(r'^PERIODE_S = (\d+)', source, re.M).group(1))
    lines = (MAX_BYTES - len(HEADER + '\n')) // len('100000;100.0\n')
    assert lines == 1229
    assert 40 * 3600 <= lines * period < 41 * 3600


def test_nothing_is_recorded_before_a(run) -> None:
    world = run(World())
    assert world.lines == [HEADER]
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'A : démarrer']


def test_the_jacdac_bus_is_searched_before_the_first_page(run) -> None:
    assert run(World()).searched == 0


def test_the_first_measure_is_immediate_then_one_every_two_minutes(run) -> None:
    world = run(World(events=[5000], light=lambda now: 12.34, limit_ms=400000))
    assert times(world) == [0, 120, 240, 360]
    assert world.rows()[0] == ['0', '12.3']
    assert world.page_at(30000) == ['Soleil', '12.3 %', '1 mesure', 'A : pause']


def test_the_deadlines_do_not_drift_with_slow_writes(run) -> None:
    world = World(events=[1000], limit_ms=3 * 3600000)
    world.write_ms = 700
    run(world)
    assert times(world) == [120 * k for k in range(90)]


def test_a_pause_stops_the_file_and_keeps_the_real_time(run) -> None:
    world = run(World(events=[1000, 141000, 400000], limit_ms=650000))
    # 0 and 120, pause at 140 s, resumed at 399 s: 480 and 600, on the same grid.
    assert times(world) == [0, 120, 480, 600]
    assert world.page_at(200000) == ['Soleil', '50.0 %', 'en pause', 'A : reprendre']
    assert world.page_at(410000) == ['Soleil', '50.0 %', '2 mesures', 'A : pause']


def test_the_sensor_unplugged_shows_dashes_writes_no_line_and_comes_back(run) -> None:
    world = run(World(events=[1000], light=dark((100000, 300000)), limit_ms=400000))
    assert times(world) == [0, 360]  # 120 and 240 are missing
    assert not any('nan' in line for line in world.lines)
    assert world.page_at(200000)[1] == '--'
    assert world.page_at(305000)[1] == '50.0 %'


def test_a_read_missed_at_the_deadline_is_tried_again_and_keeps_its_real_time(run) -> None:
    world = run(World(events=[1000], light=dark((120500, 123500)), limit_ms=400000))
    first, late, *others = times(world)
    assert first == 0
    assert 122 <= late <= 124
    assert others == [240, 360]  # the next deadlines have not moved
    # One try per second: more would load the bus and delay A.
    assert len([at for at in world.reads if 121000 <= at < 124000]) <= 4


def test_after_a_few_seconds_the_missed_measure_is_given_up(run) -> None:
    world = run(World(events=[1000], light=dark((120500, 130000)), limit_ms=400000))
    assert times(world) == [0, 240, 360]


def test_the_first_measure_is_tried_again_too(run) -> None:
    world = run(World(events=[1000], light=dark((0, 3000)), limit_ms=200000))
    first, second = times(world)
    assert 1 <= first <= 3
    assert second == 120


def test_a_pause_drops_the_missed_measure(run) -> None:
    world = World(events=[1000, 122000, 123000], limit_ms=300000)

    def slow_light(now):
        world.now += 7  # a read takes time: the one per second drifts from the deadlines
        return dark((120500, 123500))(now)

    world.light = slow_light
    assert times(run(world)) == [0, 240]
    assert any(241000 <= at <= 241040 for at in world.reads)  # on time, not at the next second


def test_without_disk_the_screen_says_it_and_the_measures_go_on(run, capsys) -> None:
    world = World(events=[5000], limit_ms=130000)
    world.disk = False
    run(world)
    assert world.page_at(4000) == ['Soleil', '50.0 %', 'sans fichier', 'A : démarrer']
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'sans fichier', 'A : pause']
    assert '120;50.0' in capsys.readouterr().out


def test_a_refused_write_is_said_and_tried_again_at_the_next_measure(run) -> None:
    world = World(events=[1000], limit_ms=400000)
    world.fails = [(115000, 130000)]
    run(world)
    assert times(world) == [0, 240, 360]
    assert world.lines[2].startswith('\n')  # the refused line may be written in part
    assert 'sans fichier' in world.page_at(200000)
    assert '3 mesures' in world.page_at(390000)


def test_a_new_try_is_made_once_per_deadline_at_most(run) -> None:
    world = World(events=[1000], light=dark((240500, 243500)), limit_ms=600000)
    world.fails = [(115000, 600000)]
    run(world)
    periods = [(at - 1000) // 120000 for at, _ in world.retries]
    assert periods == sorted(set(periods))
    assert times(world) == [0]


def nearly_full():
    lines = [HEADER]
    while len(''.join(x + '\n' for x in lines)) <= 15880:
        lines.append('43200;50.0')
    return lines


def test_a_full_file_is_told_apart_and_never_tried_again(run, capsys) -> None:
    world = World(events=[1000, 2400000], limit_ms=2500000)
    world.lines = nearly_full()
    before = len(world.lines)
    run(world)
    out = capsys.readouterr().out
    written = world.lines[before:]
    assert 5 < len(written) < 15
    assert MAX_BYTES - 12 < len(world.data()) <= MAX_BYTES
    assert '2280;50.0' in out  # the measures go on in the console
    assert not any(full for _, full in world.retries)
    assert world.page_at(2300000) == ['Soleil', '50.0 %', 'fichier plein', 'A : pause']
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'fichier plein', 'A : reprendre']


def test_a_file_already_full_at_start_is_told_before_a(run) -> None:
    world = World(events=[0], limit_ms=5000)
    world.lines = [*nearly_full(), '43200;50.0', '43200;50.0']
    run(world)
    assert world.pages[-1][1] == ['Soleil', '50.0 %', 'fichier plein', 'A : démarrer']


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
    assert times(world) == [0, 120]


def test_a_is_read_often_and_the_page_is_drawn_only_when_it_changes(run) -> None:
    world = run(World(events=[1000], limit_ms=100000))
    assert world.asleep <= 50
    assert all(a[1] != b[1] for a, b in zip(world.pages, world.pages[1:]))
