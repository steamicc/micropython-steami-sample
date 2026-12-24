# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/acceleration-corps/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import math
import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'acceleration-corps'
HEADER = 'temps_ms;ax_g;ay_g;az_g;norme_g'
NAN = float('nan')
FLAT = (0.0, 0.0, -1.0)
TICKS_PERIOD = 1 << 30  # ticks_ms() of MicroPython wraps there

MAX_LINE = 14  # characters per title or subtitle line: whole on 240 px and 128 px (checked with
# the real steami_screen); a longer text is cut by the round screen.
LONG_OK = ('A : sans fichier',)  # question pages of releve.py: whole on 240 px only
MAX_BYTES = 8000  # the real limit of releve.py


def check_width(kind, text):
    assert len(str(text)) <= MAX_LINE or text in LONG_OK, (
        f'{kind} too long for the screen: {text!r}'
    )


class Stop(Exception):
    """Ends the simulated program."""


class World:
    def __init__(self, events=(), force=lambda ms: FLAT, limit_ms=30000, start=0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        self.events = sorted(events)  # presses of A, ms
        self.force = force  # (x, y, z) in g, from the time in ms
        self.limit_ms = limit_ms
        self.read_ms = 3
        self.write_ms = 0
        self.fail_after = None  # writes accepted before a refusal
        self.reads = []
        self.pages = []
        self.writes = []
        self.disk = True

    def data(self):
        return ''.join(text + '\n' for text in self.writes)

    def rows(self):
        lines = self.data().split('\n')
        return [line.split(';') for line in lines if line and line != HEADER]


@pytest.fixture
def run(monkeypatch):
    def go(world):
        clock = types.ModuleType('time')

        def sleep_ms(ms):
            assert ms >= 0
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
            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                if name != 'A':
                    return False
                pressed = False
                while world.events and world.events[0] <= world.now:
                    world.events.pop(0)
                    pressed = True
                return pressed

        class Accelerometer:
            def begin(self):
                return True

            def read(self):
                world.reads.append(world.now)
                force = world.force(world.now)
                world.now += world.read_ms
                return force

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
                world.pages.append(self.cur)

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('ACCEL', 'CSV')
                return world.disk

            def write_line(self, text):
                world.now += world.write_ms
                if world.fail_after is not None and len(world.writes) >= world.fail_after:
                    return False
                world.writes.append(text)
                return True

            def clear(self):
                world.writes.clear()
                return True

        def read_sector(n):
            return world.data().encode()[n * 256 : (n + 1) * 256].ljust(256, b'\xff')

        steami = types.ModuleType('steami')
        steami.Accelerometer = Accelerometer
        steami.Buttons = Buttons
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        flash = types.SimpleNamespace(read_sector=read_sector)
        steami.Steami = types.SimpleNamespace(daplink_flash=lambda: flash if world.disk else None)
        for name, module in (('time', clock), ('steami', steami)):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        with pytest.raises(Stop):
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


@pytest.fixture
def functions():
    """The pure functions of the program, without its loop."""
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    start = source.index('def norme')
    end = source.index('\n\n\ndef mesurer', start)
    scope = {'sqrt': math.sqrt, 'LIMITE_G': 7.9}
    exec(source[start:end], scope)
    return types.SimpleNamespace(**scope)


def test_the_norm_of_known_vectors(functions) -> None:
    assert functions.norme(0, 0, -1) == 1
    assert functions.norme(2, 3, 6) == 7
    assert functions.norme(0, 0, 0) == 0
    assert functions.norme(NAN, 0, 0) != functions.norme(NAN, 0, 0)


def test_the_summary_gives_the_maximum_and_tells_the_limit_of_one_axis(functions) -> None:
    resume = functions.resumer
    assert resume([0, 2, 0], [0, 3, 0], [-1, 6, 0]) == (7, False)
    # A norm above 8 g is not the limit: it takes one axis there, on either side.
    assert resume([5], [5], [5]) == (pytest.approx(8.66, abs=0.01), False)
    assert resume([0, -7.95], [0, 0], [1, 0])[1] is True
    assert resume([0], [0], [7.95])[1] is True


def test_the_summary_skips_nan_and_says_when_there_is_nothing(functions) -> None:
    assert functions.resumer([NAN, 0], [NAN, 0], [NAN, 2]) == (2, False)
    assert functions.resumer([NAN], [NAN], [NAN]) == (None, False)


def test_nothing_is_measured_before_a(run) -> None:
    world = run(World())
    assert world.reads == []
    assert world.pages[-1] == ['Accélération', '--', 'A : démarrer']


def test_a_records_100_measures_at_50_hz(run) -> None:
    world = run(World(events=[1000]))
    rows = world.rows()
    assert world.writes[0] == HEADER
    assert len(rows) == 100
    assert [int(r[0]) for r in rows] == [20 * k for k in range(100)]
    assert rows[0][1:] == ['0.00', '0.00', '-1.00', '1.00']
    assert world.pages[-1] == ['Accélération', '1.00 g', 'maximum', 'A : démarrer']


def test_no_write_during_the_acquisition(run) -> None:
    world = World(events=[1000])
    world.write_ms = 300
    run(world)
    gaps = [b - a for a, b in zip(world.reads, world.reads[1:])]
    assert set(gaps) == {20}
    assert len(world.writes) < 40  # blocks, not one write per line


def test_the_maximum_of_the_norm_is_shown(run) -> None:
    world = run(World(events=[0, 1000], force=lambda ms: (0, 0, 3.5) if ms > 2000 else FLAT))
    assert world.pages[-1][1] == '3.50 g'


def test_a_late_read_keeps_its_real_time_and_does_not_shift_the_next_ones(run) -> None:
    world = World(events=[1000])

    def force(ms):
        if len(world.reads) == 11:
            world.now += 50  # one slow read
        return FLAT

    world.force = force
    run(world)
    stamps = [int(r[0]) for r in world.rows()]
    assert len(stamps) == 100
    assert stamps[10] == 200
    assert stamps[11] > 220  # said as it is
    assert stamps[20:] == [20 * k for k in range(20, 100)]


def test_a_value_at_the_end_of_the_range_is_told(run) -> None:
    world = run(World(events=[1000], force=lambda ms: (-7.99, 0, 0)))
    assert world.pages[-1] == [
        'Accélération',
        '7.99 g',
        'maximum',
        'limite 8 g !',
        'A : démarrer',
    ]


def test_without_disk_the_result_is_shown_and_the_screen_says_it(run, capsys) -> None:
    world = World(events=[3000])
    world.disk = False
    run(world)
    assert world.writes == []
    assert world.pages[-1] == ['Accélération', '1.00 g', 'sans fichier', 'A : démarrer']
    assert '1980;0.00;0.00;-1.00;1.00' in capsys.readouterr().out


def test_a_write_refused_on_the_way_is_told_as_an_incomplete_file(run) -> None:
    world = World(events=[1000])
    world.fail_after = 5
    run(world)
    assert 0 < len(world.rows()) < 100
    assert world.pages[-1] == ['Accélération', '1.00 g', 'incomplet', 'A : démarrer']


def test_after_a_refusal_the_next_series_is_written_again(run) -> None:
    world = World(events=[1000, 10000], limit_ms=30000)
    world.fail_after = 5
    normal = world.force

    def force(ms):
        if ms > 9000:
            world.fail_after = None
        return normal(ms)

    world.force = force
    run(world)
    assert len(world.rows()) > 100
    assert world.writes[5].startswith('\n')
    assert world.pages[-1][2] == 'maximum'


def test_missing_values_give_no_line(run) -> None:
    nan = (NAN, NAN, NAN)
    world = run(World(events=[1000], force=lambda ms: nan if 2000 < ms < 2500 else FLAT))
    rows = world.rows()
    assert 70 < len(rows) < 80
    assert not any('nan' in r for r in rows)
    manque = f'manque {100 - len(rows)}/100'
    assert world.pages[-1] == ['Accélération', '1.00 g', manque, 'A : démarrer']


def test_one_missing_value_is_enough_to_tell_it(run) -> None:
    world = World(events=[1000])
    world.force = lambda ms: (NAN, NAN, NAN) if len(world.reads) == 50 else FLAT
    run(world)
    assert len(world.rows()) == 99
    assert 'manque 1/100' in world.pages[-1]


def test_missing_values_a_file_problem_and_the_limit_are_all_told(run) -> None:
    world = World(events=[3000])
    world.force = lambda ms: (NAN, NAN, NAN) if len(world.reads) > 75 else (7.99, 0, 0)
    world.disk = False
    run(world)
    assert world.pages[-1] == [
        'Accélération',
        '7.99 g',
        'sans fichier',
        'manque 25/100',
        'limite 8 g !',
    ]


def test_the_maximum_comes_from_the_values_before_rounding(run) -> None:
    world = run(World(events=[1000], force=lambda ms: (3.004, 4.004, 0)))
    assert world.rows()[0][1:] == ['3.00', '4.00', '0.00', '5.01']  # 5.00 from rounded values
    assert world.pages[-1][1] == '5.01 g'


def test_the_screen_says_that_a_does_nothing_during_the_measure(run) -> None:
    world = World(events=[1000])
    seen = []
    world.force = lambda ms: seen.append(world.pages[-1]) or FLAT
    run(world)
    assert set(map(tuple, seen)) == {('Accélération', '...', 'Mesure...', 'A sans effet')}


def test_without_any_value_nothing_is_written_and_the_next_series_can_work(run) -> None:
    nan = (NAN, NAN, NAN)
    world = World(events=[1000, 10000], force=lambda ms: nan if ms < 9000 else FLAT)
    run(world)
    assert ['Accélération', '--', 'pas de mesure', 'A : démarrer'] in world.pages
    assert len(world.rows()) == 100


def test_a_press_during_the_series_does_not_start_another_one(run) -> None:
    world = World(events=[1000, 2000, 6000], limit_ms=60000)
    world.write_ms = 300
    run(world)
    assert len(world.reads) == 100


def test_two_series_are_both_in_the_file(run) -> None:
    world = run(World(events=[1000, 10000]))
    stamps = [int(r[0]) for r in world.rows()]
    assert len(stamps) == 200
    assert stamps[100] == 0


def test_three_usual_series_fit_in_one_file_and_the_fourth_is_told(run) -> None:
    # Two negative values per line, more than a hand usually gives with three free axes.
    world = World(
        events=[1000, 10000, 20000, 30000, 40000],
        force=lambda ms: (-0.12, 0.34, -1.02),
        limit_ms=60000,
    )
    run(world)
    rows = world.rows()
    assert 300 < len(rows) < 400
    assert MAX_BYTES - 30 < len(world.data()) <= MAX_BYTES
    ends = [page[2:] for page in world.pages if page[-1] == 'A : démarrer']
    assert ends == [
        ['A : démarrer'],
        ['maximum', 'A : démarrer'],
        ['maximum', 'A : démarrer'],
        ['maximum', 'A : démarrer'],
        ['fichier plein', 'A : démarrer'],
        ['fichier plein', 'A : démarrer'],
    ]


def test_two_series_fit_even_with_the_longest_lines(run) -> None:
    world = World(events=[1000, 10000, 20000], force=lambda ms: (-7.5, -7.5, -7.5), limit_ms=30000)
    run(world)
    assert [int(r[0]) for r in world.rows()][100:200] == [20 * k for k in range(100)]
    assert 200 < len(world.rows()) < 300
    assert 'fichier plein' in world.pages[-1]


def test_a_file_already_full_at_start_is_told_before_a(run) -> None:
    world = World(events=[0], limit_ms=5000)
    world.writes = [HEADER] + ['1980;-0.12;0.34;-1.02;1.08'] * 294
    run(world)
    assert world.pages[-1] == ['Accélération', '--', 'fichier plein', 'A : démarrer']


def test_the_times_are_right_when_ticks_ms_wraps(run) -> None:
    world = run(World(events=[1000], start=TICKS_PERIOD - 3000))
    assert [int(r[0]) for r in world.rows()] == [20 * k for k in range(100)]
