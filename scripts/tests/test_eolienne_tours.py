# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/eolienne-tours/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import ast
import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'eolienne-tours'
HEADER = 'temps_s;tours_min'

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


def turns(start, stop, period):
    """Passages of one magnet, one every `period` ms."""
    return list(range(start, stop, period))


def speeds(world):
    return [float(r[1]) for r in rows(world)]


def test_the_speed_comes_from_the_interval_between_passages() -> None:
    speed = pure('tours_par_minute')
    assert speed(5, 1200, 5200, 200) == pytest.approx(60.0)
    assert speed(1, 5000, 5000, 1000) == pytest.approx(15.0)


def test_without_a_previous_passage_the_first_one_starts_the_interval() -> None:
    speed = pure('tours_par_minute')
    assert speed(5, 1000, 5000) == pytest.approx(60.0)
    assert speed(2, 1000, 1700) == pytest.approx(60 / 0.7)


def test_no_passage_is_zero_and_one_alone_gives_no_speed() -> None:
    speed = pure('tours_par_minute')
    assert speed(0, None, None) == 0
    assert speed(0, None, None, 500) == 0
    assert speed(1, 1000, 1000) is None


@pytest.mark.parametrize('period', [90, 130, 700, 1000, 3700])
def test_the_speed_is_not_rounded_to_steps_of_twelve(run, period) -> None:
    world = run(World(turns(300, 60000, period)))
    assert world.name == 'EOLIENNE.CSV'
    assert world.lines[0] == HEADER
    assert len(speeds(world)) >= 8
    # The clock of the test reads a passage a few ms late, more visible on a short interval.
    assert speeds(world) == pytest.approx([60000 / period] * len(speeds(world)), rel=0.012)


def test_the_time_column_follows_the_windows_of_five_seconds(run) -> None:
    world = run(World(turns(300, 60000, 700), limit_ms=31000))
    assert [int(r[0]) for r in rows(world)] == [5, 10, 15, 20, 25, 30]


def test_the_first_press_does_not_wait_for_the_search_of_the_bus(run) -> None:
    world = run(World([], limit_ms=2000))
    assert [t for t, page in world.pages if 'mesure...' in page][0] < 110


def test_the_time_column_includes_the_pauses(run) -> None:
    world = run(World(turns(300, 60000, 700), presses=[100, 7000, 20000], limit_ms=26000))
    times = [int(r[0]) for r in rows(world)]
    assert times == [5, 25]


def test_a_stopped_wheel_is_zero(run) -> None:
    world = run(World([], limit_ms=12000))
    assert rows(world) == [['5', '0.0'], ['10', '0.0']]
    assert any(p[1] == '0.0 tours/min' for p in pages(world))


def test_a_passage_during_the_writing_does_not_change_the_speed(run) -> None:
    world = World(turns(300, 60000, 1000))
    world.write_ms = 1500  # always at least one passage while writing, sometimes two
    run(world)
    assert speeds(world) == pytest.approx([60.0] * len(speeds(world)), rel=0.012)


def test_only_a_passage_during_the_writing_is_not_a_stopped_wheel(run) -> None:
    world = run(World([1000, 2000, 5300], limit_ms=11000))
    assert [r[0] for r in rows(world)] == ['5']
    assert ['Éolienne', '--', 'Trop lent', 'A : pause'] in pages(world)


def test_a_writing_longer_than_a_window_starts_a_new_one(run) -> None:
    world = World(turns(300, 60000, 1000))
    world.write_ms = 12000
    run(world)
    assert len(rows(world)) >= 2
    assert speeds(world) == pytest.approx([60.0] * len(speeds(world)), rel=0.012)


def test_a_pauses_and_keeps_the_last_value(run) -> None:
    world = run(World(turns(300, 60000, 1000), presses=[100, 7000], limit_ms=30000))
    assert len(rows(world)) == 1
    when, page = world.pages[-1]
    assert page == ['Éolienne', f'{rows(world)[0][1]} tours/min', 'en pause', 'A : reprendre']
    assert 7000 <= when < 7100


def test_an_unplugged_module_writes_nothing_and_measures_again_when_back(run) -> None:
    world = run(World(turns(300, 60000, 700), unplugged=[(12000, 22000)], limit_ms=40000))
    assert ['Éolienne', '--', 'Capteur absent', 'A : pause'] in pages(world)
    times = [int(r[0]) for r in rows(world)]
    assert not [t for t in times if 12 <= t < 27]
    assert [t for t in times if t >= 27]
    assert speeds(world) == pytest.approx([60 / 0.7] * len(times), rel=0.012)


def test_a_pauses_while_the_module_is_missing(run) -> None:
    world = run(World([], presses=[100, 5000], unplugged=[(0, 99999)], limit_ms=20000))
    paused = [(t, page) for t, page in world.pages if 'en pause' in page]
    assert 5000 <= paused[0][0] < 5050
    assert paused[0][1][1] == '--'
    assert rows(world) == []


@pytest.mark.parametrize('fault', ['disk', 'disk_fails'])
def test_without_a_file_the_screen_says_so_and_the_measures_go_on(run, capsys, fault) -> None:
    world = World(turns(300, 60000, 1000), presses=[2900])
    if fault == 'disk':
        world.disk = False
    else:
        world.lines = [HEADER]  # the file is there, only the measures are refused
        world.disk_fails = True
    run(world)
    shown = [p for p in pages(world) if p[2:] == ['sans fichier', 'A : pause']]
    assert len(shown) >= 5
    assert all(p[1].endswith(' tours/min') for p in shown)
    assert '10;' in capsys.readouterr().out


def test_a_file_that_gets_full_is_told_and_the_measures_go_on(run, capsys) -> None:
    world = World(turns(300, 100000, 1000), limit_ms=100000)
    world.lines = [HEADER, 'x' * (15890 - len(HEADER) - 2)]  # room for a few lines only
    run(world)
    shown = [p for p in pages(world) if p[1].endswith(' tours/min')]
    assert shown[0][2] == '5 s'
    assert shown[-1][2:] == ['fichier plein', 'A : pause']
    assert len(''.join(line + '\n' for line in world.lines)) <= 16000
    assert '\n95;60.0' in capsys.readouterr().out
