# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/isolation-maquette/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import importlib
import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'isolation-maquette'
HEADER = 'serie;temps_s;dedans_c;dehors_c'
TICKS_PERIOD = 1 << 30  # ticks_ms() of MicroPython wraps there
MAX_LINE = 14  # characters per line: whole on 240 px and 128 px with the real steami_screen
LONG_OK = ('A : sans fichier',)  # question page of releve.py: whole on 240 px only
MAX_BYTES = 16000  # the real limit of releve.py
MAX_MAIN = 12288  # half of the RAM disk of the button of the wiki that runs the program
NAN = float('nan')
FOREVER = 1 << 40


class Stop(Exception):
    """Ends the simulated program."""


class World:
    """`modules`: identifier -> (temperature at a time, [(from, to) on the bus])."""

    def __init__(self, a=(), b=(), modules=None, limit_ms=100000, start=0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        self.presses = {'A': sorted(a), 'B': sorted(b)}
        self.held = set()
        self.modules = {'aa': at(45.0), 'bb': at(20.0)} if modules is None else modules
        self.limit_ms = limit_ms
        self.write_ms = 0
        self.read_ms = 0
        self.pages = []  # (time, texts)
        self.lines = []
        self.disk = True
        self.disk_fails_after = None  # sector reads before the errors
        self.fails = []  # (from, to): the writes are refused
        self.asleep = 0  # longest time without a read of A
        self.reads = []
        self.holders = {}

    def data(self):
        return ''.join(line + '\n' for line in self.lines)

    def rows(self):
        return [line for line in self.data().split('\n')[1:] if line]

    def page_at(self, ms):
        return [texts for when, texts in self.pages if when <= ms][-1]

    def plugged(self):
        return sorted(
            name
            for name, (_, spans) in self.modules.items()
            if any(a <= self.now < b for a, b in spans)
        )


def at(value, *spans):
    """A module with this temperature (number or function of the time), plugged in these spans."""
    return (value if callable(value) else lambda now: value), spans or ((0, FOREVER),)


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
                return name in world.held

            def was_pressed(self, name):
                if name == 'A':
                    if self.read_at is not None:
                        world.asleep = max(world.asleep, world.now - self.read_at)
                    self.read_at = world.now
                presses = world.presses[name]
                pressed = False
                while presses and presses[0] <= world.now:
                    presses.pop(0)
                    pressed = True
                return pressed

        class Screen:
            def begin(self):
                return True

            def clear(self):
                self.cur = []

            def title(self, text):
                assert len(text) <= MAX_LINE, text
                self.cur.append(text)

            def value(self, text, unit=None, label=None):
                self.cur.append(
                    (label + ' ' if label else '') + text + (' ' + unit if unit else '')
                )

            def subtitle(self, *texts):
                for text in texts:
                    assert len(text) <= MAX_LINE or text in LONG_OK, text
                self.cur.extend(texts)

            def show(self):
                world.pages.append((world.now, self.cur))

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('ISOLE', 'CSV')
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

        class EnvSensor:
            """Takes and gives back its module as Bus.claim() and Module._bind() of jacdac.py do."""

            def __init__(self, number=0):
                self.number = number
                self.module = None
                self.bound_once = False

            def bind(self):
                plugged = world.plugged()
                if self.module in plugged:
                    return True
                free = [name for name in plugged if name not in world.holders]
                pick = None
                if self.module is None and not self.bound_once and self.number < len(plugged):
                    pick = plugged[self.number] if plugged[self.number] in free else None
                if pick is None and free:
                    pick = free[0]
                if self.module is not None:
                    world.holders.pop(self.module, None)
                self.module = pick
                if pick is None:
                    return False
                world.holders[pick] = self
                self.bound_once = True
                return True

            def temperature(self):
                world.reads.append(world.now)
                value = world.modules[self.module][0](world.now) if self.bind() else NAN
                world.now += world.read_ms
                return value

            def device_id(self):
                return self.module if self.bind() else None

        sectors = 0

        def read_sector(n):
            nonlocal sectors
            sectors += 1
            if world.disk_fails_after is not None and sectors > world.disk_fails_after:
                raise OSError
            return world.data().encode()[n * 256 : (n + 1) * 256].ljust(256, b'\xff')

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        flash = types.SimpleNamespace(read_sector=read_sector)
        steami.Steami = types.SimpleNamespace(daplink_flash=lambda: flash if world.disk else None)
        jacdac = types.ModuleType('jacdac')
        jacdac.EnvSensor = EnvSensor
        for name, module in (('time', clock), ('steami', steami), ('jacdac', jacdac)):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        importlib.import_module('releve')  # the real one
        with pytest.raises(Stop):
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


def times(world, series='1'):
    return [int(row.split(';')[1]) for row in world.rows() if row.split(';')[0] == series]


def test_the_program_is_small_enough_for_the_button_of_the_wiki() -> None:
    assert (FOLDER / 'main.py').stat().st_size <= MAX_MAIN


def test_nothing_is_recorded_before_a(run) -> None:
    world = run(World())
    assert world.lines == [HEADER]
    assert world.pages[-1][1] == [
        'Isolation',
        'Dedans 45.0 °C',
        'Dehors 20.0',
        'B : échanger',
        'A : démarrer',
    ]


def test_one_line_every_ten_seconds_from_the_start(run) -> None:
    world = run(World(a=[5000], limit_ms=36000))
    assert world.rows() == ['1;0;45.0;20.0', '1;10;45.0;20.0', '1;20;45.0;20.0', '1;30;45.0;20.0']
    assert world.page_at(28500) == ['Série 1', 'Dedans 45.0 °C', 'Écart 25.0 °C', '22 s']


def test_the_deadlines_do_not_drift_with_slow_writes(run) -> None:
    world = World(a=[1000], limit_ms=30 * 60000 + 2000)
    world.write_ms = 700
    run(world)
    assert times(world) == list(range(0, 1801, 10))


def test_a_stops_the_series_and_starts_the_next_one(run) -> None:
    world = run(World(a=[1000, 25000, 60000], limit_ms=75000))
    assert [row.split(';')[:2] for row in world.rows()] == [
        ['1', '0'],
        ['1', '10'],
        ['1', '20'],
        ['2', '0'],
        ['2', '10'],
    ]
    assert world.page_at(26000)[0] == 'Isolation'
    assert world.page_at(61000)[0] == 'Série 2'


def test_a_series_without_a_line_does_not_use_a_number(run) -> None:
    modules = {'aa': at(45.0, (20000, FOREVER))}
    world = run(World(a=[1000, 4000, 30000], modules=modules, limit_ms=35000))
    assert world.rows() == ['1;0;45.0;']


@pytest.mark.parametrize(
    'seconds,text',
    [(42, '42 s'), (754, '12 min 34 s'), (3600, '1 h 00 min'), (36000, '10 h 00 min')],
)
def test_the_duration_on_the_screen(run, seconds, text) -> None:
    world = run(World(a=[0, 1000], limit_ms=1000 + seconds * 1000 + 200))
    assert any(texts[-1] == text for _, texts in world.pages)


def test_one_module_alone_is_inside_and_the_outside_cell_is_empty(run) -> None:
    world = run(World(a=[5000], modules={'bb': at(45.0)}, limit_ms=16000))
    assert world.page_at(4000) == ['Isolation', 'Dedans 45.0 °C', 'Dehors --', 'A : démarrer']
    assert world.pages[-1][1] == ['Série 1', 'Dedans 45.0 °C', 'Dehors --', '10 s']
    assert world.rows() == ['1;0;45.0;', '1;10;45.0;']


def test_b_with_one_module_changes_nothing(run) -> None:
    world = run(World(b=[3000], modules={'bb': at(45.0)}, limit_ms=9000))
    assert world.pages[-1][1][1] == 'Dedans 45.0 °C'


def test_b_exchanges_the_two_modules_at_rest(run) -> None:
    world = run(World(a=[5000], b=[3000], limit_ms=8000))
    assert world.page_at(3100)[1:3] == ['Dedans 20.0 °C', 'Dehors 45.0']  # at once
    assert world.rows() == ['1;0;20.0;45.0']


def test_b_during_a_series_does_nothing_even_after_its_end(run) -> None:
    world = run(World(a=[1000, 25000], b=[12000], limit_ms=40000))
    assert {row.split(';', 2)[2] for row in world.rows()} == {'45.0;20.0'}
    assert world.pages[-1][1][1] == 'Dedans 45.0 °C'


def test_no_module_at_all(run) -> None:
    world = run(World(a=[5000], modules={}, limit_ms=60000))
    assert world.page_at(4000) == ['Isolation', 'Dedans --', 'Dehors --', 'A : démarrer']
    assert world.pages[-1][1][:3] == ['Série 1', 'Dedans --', 'Dehors --']
    assert world.lines == [HEADER]
    assert world.asleep <= 50


def test_the_inside_module_unplugged_writes_no_line_and_comes_back(run) -> None:
    modules = {'aa': at(45.0, (0, 14000), (43000, FOREVER)), 'bb': at(20.0)}
    world = run(World(a=[1000], modules=modules, limit_ms=62000))
    assert times(world) == [0, 10, 42, 50, 60]  # 42: still tried for the measure of 40 s
    assert world.page_at(30000)[1:3] == ['Dedans --', 'Dehors 20.0']
    assert {row.split(';', 2)[2] for row in world.rows()} == {'45.0;20.0'}


def test_the_outside_module_unplugged_leaves_its_cell_empty(run) -> None:
    modules = {'aa': at(45.0), 'bb': at(20.0, (0, 14000), (43000, FOREVER))}
    world = run(World(a=[1000], modules=modules, limit_ms=62000))
    assert times(world) == [0, 10, 20, 30, 40, 50, 60]
    cells = [row.split(';')[3] for row in world.rows()]
    assert cells == ['20.0', '20.0', '', '', '', '20.0', '20.0']


@pytest.mark.parametrize('first', ['aa', 'bb'])
@pytest.mark.parametrize('swapped', [False, True])
def test_both_unplugged_then_plugged_in_any_order_keep_their_places(run, first, swapped) -> None:
    back = {'aa': 40000, 'bb': 40000, first: 25000}
    modules = {
        'aa': at(45.0, (0, 12000), (back['aa'], FOREVER)),
        'bb': at(20.0, (0, 12000), (back['bb'], FOREVER)),
    }
    world = run(World(a=[5000], b=[3000] if swapped else [], modules=modules, limit_ms=80000))
    inside, outside = ('20.0', '45.0') if swapped else ('45.0', '20.0')
    assert len(world.rows()) >= 5
    for row in world.rows():
        cells = row.split(';')
        assert cells[2] == inside and cells[3] in (outside, '')
    assert world.rows()[-1].endswith(f'{inside};{outside}')


def test_the_only_module_unplugged_comes_back_inside(run) -> None:
    # The second object can take it, when it comes back between the reads of the two.
    for back in range(22000, 24000, 20):
        modules = {'aa': at(45.0, (0, 14010), (back, FOREVER))}
        world = World(a=[1000], modules=modules, limit_ms=42000)
        world.read_ms = 40
        run(world)
        assert all(row.endswith(';45.0;') for row in world.rows())
        assert times(world)[-1] >= 30


def test_a_module_that_answers_zero_is_still_asleep(run) -> None:
    modules = {'aa': at(lambda now: 0.0 if 10500 <= now < 12500 else 45.0), 'bb': at(20.0)}
    world = run(World(a=[1000], modules=modules, limit_ms=22000))
    assert all(row.endswith(';45.0;20.0') for row in world.rows())
    assert times(world) == [0, 12, 20]  # tried again, with its real time


def test_the_first_answer_of_a_module_still_asleep_is_ignored(run) -> None:
    modules = {'aa': at(lambda now: 0.0 if now < 11500 else 45.0, (10500, FOREVER))}
    world = run(World(a=[1000], modules=modules, limit_ms=22000))
    assert world.rows() == ['1;12;45.0;', '1;20;45.0;']


@pytest.mark.parametrize('inside,outside', [(15.0, 0.0), (0.0, -5.0), (0.0, 0.0)])
def test_a_real_zero_is_a_temperature(run, inside, outside) -> None:
    world = run(World(a=[5000], modules={'aa': at(inside), 'bb': at(outside)}, limit_ms=16000))
    assert world.page_at(4000)[1:3] == [f'Dedans {inside} °C', f'Dehors {outside}']
    assert world.rows() == [f'1;0;{inside};{outside}', f'1;10;{inside};{outside}']


def test_the_first_zero_near_zero_is_kept(run) -> None:
    modules = {'aa': at(15.0), 'bb': at(lambda now: 0.0 if now % 4000 < 2000 else 0.1)}
    world = run(World(a=[5000], modules=modules, limit_ms=36000))
    assert {row.split(';')[3] for row in world.rows()} <= {'0.0', '0.1'}


def test_a_sudden_zero_is_kept_at_the_next_read(run) -> None:
    modules = {
        'aa': at(15.0),
        'bb': at(lambda now: 20.0 if now < 12000 else 0.0, (0, 9000), (12000, FOREVER)),
    }
    world = run(World(a=[1000], modules=modules, limit_ms=32000))
    assert [row.split(';')[3] for row in world.rows()] == ['20.0', '', '0.0', '0.0']


@pytest.mark.parametrize('silent_ms,second', [(1500, 12), (3500, 14), (5600, 16), (6500, 20)])
def test_a_late_measure_has_its_real_time(run, silent_ms, second) -> None:
    modules = {'aa': at(45.0, (0, 10500), (11000 + silent_ms, FOREVER))}
    world = run(World(a=[1000], modules=modules, limit_ms=32000))
    assert times(world) == sorted({0, second, 20, 30})


def test_a_missed_read_is_given_up_after_a_few_seconds(run) -> None:
    modules = {'aa': at(lambda now: NAN if 10500 <= now < 19000 else 45.0)}
    world = run(World(a=[1000], modules=modules, limit_ms=32000))
    assert times(world) == [0, 20, 30]


def test_negative_temperatures_and_gaps(run) -> None:
    world = run(World(a=[5000], modules={'aa': at(-12.34), 'bb': at(-10.0)}, limit_ms=8000))
    assert world.page_at(4000)[1:3] == ['Dedans -12.3 °C', 'Dehors -10.0']
    assert world.pages[-1][1][2] == 'Écart -2.3 °C'
    assert world.rows() == ['1;0;-12.3;-10.0']


def test_a_small_negative_value_is_not_minus_zero(run) -> None:
    world = run(World(a=[5000], modules={'aa': at(-0.03), 'bb': at(-0.01)}, limit_ms=8000))
    assert world.page_at(4000)[1:3] == ['Dedans 0.0 °C', 'Dehors 0.0']
    assert world.pages[-1][1][2] == 'Écart 0.0 °C'
    assert world.rows() == ['1;0;0.0;0.0']


def test_the_series_number_goes_on_after_a_restart(run) -> None:
    world = World(a=[1000], limit_ms=12000)
    # Long enough to end in another sector; the last line was cut by the loss of power.
    world.lines = [HEADER, *[f'{1 + k // 40};{k * 10};45.0;20.0' for k in range(100)], '4;9']
    run(world)
    assert world.rows()[-2:] == ['4;0;45.0;20.0', '4;10;45.0;20.0']
    assert '\n\n4;0;' in world.data()  # the blank line between two starts


@pytest.mark.parametrize('count', range(1, 60))
def test_the_last_number_is_found_wherever_the_file_ends(run, count) -> None:
    world = World(a=[1000], limit_ms=2000)
    world.lines = [HEADER, *[f'{k + 1};0;45.0;' for k in range(count)]]
    run(world)
    assert world.rows()[-1].startswith(f'{count + 1};0;')


def test_the_last_number_is_found_in_a_file_of_five_whole_series(run) -> None:
    world = World(a=[1000], limit_ms=2000)
    world.lines = [HEADER]
    for series in range(1, 6):
        world.lines += ['', *[f'{series};{t};45.0;20.0' for t in range(0, 1801, 10)]]
    assert len(world.data()) > 14800
    run(world)
    assert world.rows()[-1] == '6;0;45.0;20.0'


def test_the_last_number_not_readable_starts_at_one(run) -> None:
    world = World(a=[1000], limit_ms=2000)
    world.lines = [HEADER, '7;0;45.0;20.0']
    world.disk_fails_after = 9  # the reads of releve.py
    run(world)
    assert world.rows()[-1].startswith('1;0;')


def test_b_held_at_the_start_erases_the_file(run) -> None:
    world = World(a=[5000], b=[0], limit_ms=8000)
    world.held = {'B'}
    world.lines = [HEADER, '7;0;45.0;20.0']
    run(world)
    assert world.rows() == ['1;0;45.0;20.0']  # and that press exchanged nothing


def test_the_press_that_answers_the_recorder_does_not_start(run) -> None:
    world = World(a=[0], limit_ms=30000)
    world.lines = ['autre;fichier']
    run(world)
    assert world.lines == ['autre;fichier']
    assert world.pages[-1][1][0] == 'Sans fichier'
    assert world.pages[-1][1][-1] == 'A : démarrer'


def test_without_disk_the_measures_go_on_in_the_console(run, capsys) -> None:
    world = World(a=[5000], limit_ms=16000)
    world.disk = False
    run(world)
    assert world.pages[-1][1][0] == 'Sans fichier'
    assert '1;10;45.0;20.0' in capsys.readouterr().out


def test_a_refused_write_is_said_and_tried_again_at_the_next_measure(run) -> None:
    world = World(a=[1000], limit_ms=32000)
    world.fails = [(10000, 12000)]
    run(world)
    assert times(world) == [0, 20, 30]
    assert world.page_at(14000)[0] == 'Sans fichier'
    assert world.pages[-1][1][0] == 'Série 1'


def test_a_full_file_is_said_and_the_series_goes_on_in_the_console(run, capsys) -> None:
    world = World(a=[1000, 180000], limit_ms=185000)
    world.lines = [HEADER]
    while len(world.data()) <= MAX_BYTES - 170:
        world.lines.append('3;1800;45.0;20.0')
    run(world)
    assert MAX_BYTES - 16 < len(world.data()) <= MAX_BYTES
    assert world.page_at(175000)[0] == 'Fichier plein'
    assert world.pages[-1][1][0] == 'Fichier plein'
    assert '4;170;45.0;20.0' in capsys.readouterr().out


@pytest.mark.parametrize('cells,count', [('45.0;20.0', 5), ('45.0;', 7)])
def test_the_series_of_half_an_hour_that_fit_in_one_file(cells, count) -> None:
    def size(series):
        lines = sum(len(f'1;{t};{cells}\n') for t in range(0, 1801, 10))
        return len(HEADER) + 1 + series * (lines + 1)

    assert size(count) <= MAX_BYTES < size(count + 1)


def test_the_time_goes_on_when_ticks_ms_wraps(run) -> None:
    world = run(World(a=[1000], limit_ms=42000, start=TICKS_PERIOD - 15000))
    assert times(world) == [0, 10, 20, 30, 40]


def test_a_is_read_often_and_the_page_is_drawn_only_when_it_changes(run) -> None:
    world = run(World(a=[1000, 30000], limit_ms=60000))
    assert world.asleep <= 50
    assert all(a[1] != b[1] for a, b in zip(world.pages, world.pages[1:]))
    assert len(world.reads) <= 2 * 45  # two modules, a read every two seconds and per deadline
