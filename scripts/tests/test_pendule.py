# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/pendule/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import ast
import math
import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'pendule'
HEADER = 'essai;passages;periode_s'

MAX_LINE = 14  # characters per title or subtitle line, as in test_temps_reaction.py
LONG_OK = ('A : sans fichier',)  # page « Autre fichier » of releve.py


def check_width(kind, text):
    assert len(str(text)) <= MAX_LINE or text in LONG_OK, (
        f'{kind} too long for the screen: {text!r}'
    )


SEARCH_MS = 600  # the first call to a module looks for the Jacdac bus (DISCOVERY_MS)


class Stop(Exception):
    """Ends the simulated program."""


class World:
    """`magnet`: times of the magnet arrivals; `presses`: times of the presses of A (all in ms)."""

    def __init__(self, magnet=(), presses=(100,), limit_ms=60000, unplugged=()):
        self.now = -SEARCH_MS  # the bus search, at start-up, ends at about 0
        self.searched = False
        self.magnet = list(magnet)
        self.presses = list(presses)
        self.limit_ms = limit_ms
        self.unplugged = unplugged  # (start, end) periods without the module
        self.pages = []
        self.lines = []
        self.disk = True
        self.disk_fails = False
        self.write_ms = 300  # measured on the bench for a line of 39 characters
        self.show_ms = 100  # show() alone takes about 74 ms on a V1c

    def connected(self):
        return not any(start <= self.now < end for start, end in self.unplugged)

    def search(self):
        if not self.searched:
            self.searched = True
            self.tick(SEARCH_MS)

    def tick(self, ms):
        self.now += ms
        if self.now > self.limit_ms:
            raise Stop


@pytest.fixture
def run(monkeypatch):
    def go(world):
        clock = types.ModuleType('time')
        clock.sleep_ms = world.tick
        clock.ticks_ms = lambda: world.now
        clock.ticks_diff = lambda a, b: a - b
        clock.ticks_add = lambda a, b: a + b

        class Buttons:
            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                world.tick(1)
                came = name == 'A' and any(t <= world.now for t in world.presses)
                if came:  # a latch: several presses since the last call count as one
                    world.presses = [t for t in world.presses if t > world.now]
                return came

        class MagnetSensor:
            def is_connected(self):
                world.search()
                return world.connected()

            def was_detected(self):
                world.search()
                came = any(t <= world.now for t in world.magnet)
                world.magnet = [t for t in world.magnet if t > world.now]
                return came and world.connected()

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
                assert len(texts) <= 2
                for t in texts:
                    check_width('subtitle', t)
                self.cur.extend(str(t) for t in texts)

            def show(self):
                world.pages.append((world.now, list(self.cur)))
                world.tick(world.show_ms)

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                world.name = f'{name}.{ext}'
                return world.disk

            def write_line(self, text):
                if world.lines:  # the header, at start-up, costs nothing here
                    world.tick(world.write_ms)
                if not world.disk or world.disk_fails:
                    return False
                world.lines.append(text)
                return True

            def clear(self):
                world.lines.clear()
                return True

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        steami.Steami = types.SimpleNamespace(
            daplink_flash=lambda: types.SimpleNamespace(
                read_sector=lambda n: b''.join(x.encode() + b'\n' for x in world.lines)[
                    n * 256 : (n + 1) * 256
                ].ljust(256, b'\xff')
            )
        )
        jacdac = types.ModuleType('jacdac')
        jacdac.MagnetSensor = MagnetSensor
        for name, module in (('time', clock), ('steami', steami), ('jacdac', jacdac)):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        with pytest.raises(Stop):  # the program never ends by itself
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


def pure(name):
    """The function `name` of main.py alone, with the settings of the file, without running it."""
    tree = ast.parse((FOLDER / 'main.py').read_text(encoding='utf-8'))
    tree.body = [
        node
        for node in tree.body
        if (isinstance(node, ast.FunctionDef) and node.name == name)
        or (isinstance(node, ast.Assign) and node.targets[0].id.isupper())
    ]
    space = {'ticks_diff': lambda a, b: a - b}
    exec(compile(tree, 'main.py', 'exec'), space)
    return space[name]


def rows(world):
    return [line.strip().split(';') for line in world.lines[1:]]


def pages(world):
    return [page for _, page in world.pages]


def texts(world):
    return [t for page in pages(world) for t in page]


def swings(start, count, half=700, offset=0):
    """Passages of a pendulum; with an offset magnet, the intervals are in turn longer, shorter."""
    return [start + i * half + (offset if i % 2 else 0) for i in range(count)]


def test_the_period_is_the_duration_over_the_number_of_periods() -> None:
    period = pure('periode')
    assert period(1000, 21000, 21) == pytest.approx(2.0)
    assert period(0, 14000, 21) == pytest.approx(1.4)
    assert period(500, 1900, 3) == pytest.approx(1.4)


def test_a_series_counts_21_passages_and_records_the_period(run) -> None:
    world = run(World(swings(2000, 40)))
    assert world.name == 'PENDULE.CSV'
    assert world.lines[0] == HEADER
    ((trial, passages, period),) = rows(world)
    assert (trial, passages) == ('1', '21')
    assert float(period) == pytest.approx(1.4, abs=0.005)
    assert ['Pendule', f'{period} s', 'essai 1', 'A : démarrer'] in pages(world)


def test_an_offset_magnet_does_not_change_the_period(run) -> None:
    world = run(World(swings(2000, 40, offset=150)))
    assert float(rows(world)[0][2]) == pytest.approx(1.4, abs=0.005)


def test_the_count_is_shown_as_the_series_goes(run) -> None:
    world = run(World(swings(2000, 21)))
    # The page of 20 is not drawn: drawing it could delay the reading of the last passage.
    for count in [*range(20), 21]:
        assert ['Pendule', f'{count}/21', 'passages', 'A : arrêter'] in pages(world)


def real_swings(start, period, offset=0.0, zone=0.02, decay_s=0.0, count=60):
    """Arrivals of a damped pendulum over a magnet zone, around `offset` (1: first amplitude).

    The module tells the arrival in the zone: on one side, then on the other.
    """
    times = []
    before = 1.0
    for ms in range(1, count * period):
        angle = math.cos(2 * math.pi * ms / period)
        x = angle * (math.exp(-ms / 1000 / decay_s) if decay_s else 1)
        if abs(x - offset) <= zone < abs(before - offset):
            times.append(start + ms)
        before = x
    return times[:count]


@pytest.mark.parametrize('period', [800, 1000, 1400, 2000, 2500])
@pytest.mark.parametrize('offset', [0.0, 0.3, 0.9, 0.96])  # 0.96: passages 70 ms apart at 0.8 s
def test_the_display_never_delays_the_dates_of_the_period(run, period, offset) -> None:
    for phase in range(0, period, period // 16):
        world = run(World(real_swings(phase - period, period, offset)))
        ((_, _, shown),) = rows(world)
        # Two dates read by a loop of 3 ms, over 10 periods: less than 1 ms, rounding included.
        assert float(shown) == pytest.approx(period / 1000, abs=0.0011), phase


@pytest.mark.parametrize('period', [800, 1400, 2500])
@pytest.mark.parametrize(('offset', 'decay_s'), [(0.0, 20), (0.2, 30), (0.4, 60), (0.6, 100)])
def test_an_offset_magnet_and_the_damping_do_not_cancel_the_series(
    run, period, offset, decay_s
) -> None:
    world = run(World(real_swings(1000, period, offset, decay_s=decay_s)))
    assert not [t for t in texts(world) if t == 'Passage manqué']
    assert float(rows(world)[0][2]) == pytest.approx(period / 1000, rel=0.01)


@pytest.mark.parametrize('offset', [-360, 360])
def test_two_passages_closer_than_a_page_do_not_cancel_the_series(run, offset) -> None:
    world = run(World(swings(1000, 40, half=400, offset=offset)))  # in turn 40 and 760 ms
    assert float(rows(world)[0][2]) == pytest.approx(0.8, abs=0.0011)


def test_the_first_press_does_not_wait_for_the_search_of_the_bus(run) -> None:
    world = run(World([], limit_ms=2000))
    assert [t for t, page in world.pages if '0/21' in page][0] < 110


def test_a_magnet_passing_while_the_first_page_is_drawn_is_not_the_first_passage(run) -> None:
    for late in range(5, 100, 10):  # the press is read at about 100 ms, then the page is drawn
        world = run(World(swings(100 + late, 40)))
        assert float(rows(world)[0][2]) == pytest.approx(1.4, abs=0.0011)


def test_a_magnet_passing_while_the_page_is_drawn_after_a_return(run) -> None:
    for late in range(0, 700, 50):
        world = run(World(swings(1000 + late, 60), unplugged=[(5000, 9000)]))
        assert float(rows(world)[0][2]) == pytest.approx(1.4, abs=0.0011)


@pytest.mark.parametrize('offset', [0, 150, -150])
@pytest.mark.parametrize('missing', range(1, 21))
def test_a_missed_passage_cancels_the_series(run, offset, missing) -> None:
    magnet = swings(2000, 22, offset=offset)
    del magnet[missing]
    world = run(World(magnet))
    assert rows(world) == []
    assert ['Pendule', '--', 'Passage manqué', 'A : démarrer'] in pages(world)


@pytest.mark.parametrize('delay', [40, 120, 300])
@pytest.mark.parametrize('double', range(20))
def test_a_passage_told_twice_cancels_the_series(run, delay, double) -> None:
    magnet = swings(2000, 22)
    world = run(World(sorted([*magnet, magnet[double] + delay])))
    assert rows(world) == []
    assert ['Pendule', '--', 'Passage manqué', 'A : démarrer'] in pages(world)


def test_a_short_unplugging_cancels_the_series(run) -> None:
    # The library does not see it: the passages of these 1.5 s are only missing.
    magnet = [t for t in swings(2000, 40) if not 9000 <= t < 10500]
    world = run(World(magnet, limit_ms=17000))
    assert rows(world) == []
    assert 'Passage manqué' in texts(world)


def test_a_press_during_the_writing_does_not_start_a_series(run) -> None:
    world = run(World(swings(2000, 21), presses=[100, 16150]))
    assert len(rows(world)) == 1
    assert pages(world)[-1][2:] == ['essai 1', 'A : démarrer']


def test_a_passage_before_the_start_is_not_counted(run) -> None:
    world = run(World([50, *swings(9000, 21)]))
    assert float(rows(world)[0][2]) == pytest.approx(1.4, abs=0.005)


def test_the_first_passage_may_be_late(run) -> None:
    world = run(World(swings(20000, 21)))
    assert len(rows(world)) == 1


def test_no_passage_for_five_seconds_cancels_the_series(run) -> None:
    world = run(World(swings(2000, 20)))  # one passage is missing
    assert rows(world) == []
    last = 2000 + 19 * 700
    cancelled = [t for t, page in world.pages if 'Série annulée' in page]
    assert last + 5000 <= cancelled[0] < last + 5100
    assert pages(world)[-1] == ['Pendule', '--', 'Série annulée', 'A : démarrer']


def test_a_stops_a_series_and_the_next_one_starts_from_zero(run) -> None:
    world = run(World(swings(1000, 60), presses=[100, 5000, 6000]))
    assert ['Pendule', '--', 'Série arrêtée', 'A : démarrer'] in pages(world)
    ((trial, passages, period),) = rows(world)
    assert (trial, passages) == ('1', '21')
    assert float(period) == pytest.approx(1.4, abs=0.005)


def test_a_press_before_the_first_passage_stops_the_series(run) -> None:
    world = run(World([], presses=[100, 5000]))
    stopped = [t for t, page in world.pages if 'Série arrêtée' in page]
    assert 5000 <= stopped[0] < 5020


def test_two_series_are_numbered(run) -> None:
    world = run(World(swings(1000, 80), presses=[100, 20000]))
    assert [r[0] for r in rows(world)] == ['1', '2']


def test_an_unplugged_module_restarts_the_series_when_it_is_back(run) -> None:
    world = run(World(swings(1000, 60), unplugged=[(5000, 9000)]))
    assert ['Pendule', '--', 'Capteur absent', 'A : arrêter'] in pages(world)
    ((_, passages, period),) = rows(world)
    assert passages == '21'
    assert float(period) == pytest.approx(1.4, abs=0.005)
    assert 'nan' not in ''.join(world.lines)


def test_a_stops_the_wait_for_the_module(run) -> None:
    world = run(World([], presses=[100, 5000], unplugged=[(0, 99999)]))
    stopped = [t for t, page in world.pages if 'Série arrêtée' in page]
    assert 5000 <= stopped[0] < 5050
    assert rows(world) == []


@pytest.mark.parametrize('fault', ['disk', 'disk_fails'])
def test_without_a_file_the_screen_says_so_and_the_series_go_on(run, capsys, fault) -> None:
    world = World(swings(3000, 80), presses=[2900, 25000])
    if fault == 'disk':
        world.disk = False
    else:
        world.lines = [HEADER]  # the file is there, only the measures are refused
        world.disk_fails = True
    run(world)
    results = [p for p in pages(world) if p[2:] == ['sans fichier', 'A : démarrer']]
    assert len(results) == 2
    assert all(p[1].endswith(' s') for p in results)
    out = capsys.readouterr().out
    assert '1;21;1.' in out
    assert '2;21;1.' in out


def test_a_file_that_gets_full_is_told_and_the_series_go_on(run, capsys) -> None:
    world = World(swings(1000, 600, half=400), presses=range(100, 200000, 18000), limit_ms=200000)
    world.lines = [HEADER, 'x' * (15890 - len(HEADER) - 2)]  # room for a few series only
    run(world)
    results = [p for p in pages(world) if p[-1] == 'A : démarrer' and p[1].endswith(' s')]
    assert results[0][2] == 'essai 1'
    assert results[-1][2] == 'fichier plein'
    assert len(''.join(line + '\n' for line in world.lines)) <= 16000
    assert f'\n{len(results)};21;0.8' in capsys.readouterr().out


def test_a_full_file_at_the_start_is_told(run) -> None:
    world = World(swings(3000, 40), presses=[100, 1000])
    world.lines = [HEADER, 'x' * 15950]
    run(world)
    assert len(world.lines) == 2
    assert 'fichier plein' in texts(world)
