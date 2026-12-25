# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/eolienne-levage/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import ast
import random
import runpy
import sys
import types
from array import array
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'eolienne-levage'
MAX_LINE = 14  # characters per line: whole on 240 px and 128 px, as in test_temps_reaction.py
LONG_OK = ('A : sans fichier',)  # page « Autre fichier » of releve.py: whole on 240 px only


def check_width(kind, text):
    assert len(str(text)) <= MAX_LINE or text in LONG_OK, (
        f'{kind} too long for the screen: {text!r}'
    )


# --- the calculation alone -------------------------------------------------------------------


@pytest.fixture(scope='module')
def calcul():
    """The constants and the functions of main.py, without running the program."""
    tree = ast.parse((FOLDER / 'main.py').read_text(encoding='utf-8'))
    keep = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        or (
            isinstance(node, ast.Assign)
            and node.targets[0].id.isupper()
            and not any(isinstance(n, ast.Call) for n in ast.walk(node))
        )
    ]
    space = {}
    exec(compile(ast.Module(keep, []), 'main.py', 'exec'), space)
    return types.SimpleNamespace(**space)


def test_the_power_of_50_g_lifted_1_m_in_2_s(calcul) -> None:
    assert calcul.puissance_mw(0.05, 1000, 2000) == pytest.approx(245.25)
    assert calcul.puissance_mw(0.1, 500, 10000) == pytest.approx(49.05)


def heights(rest_s, rise_s, top_mm, still_s, step_ms=200):
    times = list(range(0, int((rest_s + rise_s + still_s) * 1000) + 1, step_ms))
    values = [
        round(top_mm * min(1, max(0, (t / 1000 - rest_s) / rise_s))) if rise_s else 0
        for t in times
    ]
    return array('i', times), array('i', values)


def test_the_rise_goes_from_the_end_of_the_rest_to_the_start_of_the_stillness(calcul) -> None:
    times, values = heights(3, 10, 500, 2)
    start, end = calcul.bornes(times, values, len(values))
    assert 2800 <= times[start] <= 3400  # neither the wait before the wind...
    assert 12600 <= times[end] <= 13200  # ... nor the 2 s of stillness
    power = calcul.puissance_mw(0.05, values[end] - values[start], times[end] - times[start])
    assert power == pytest.approx(0.05 * 9.81 * 0.05 * 1000, rel=0.02)


def test_an_isolated_wrong_measure_changes_neither_bound(calcul) -> None:
    times, values = heights(3, 10, 500, 2)
    clean = calcul.bornes(times, values, len(values))
    values[5] = 900
    values[len(values) - 5] = 0
    assert calcul.bornes(times, values, len(values)) == clean


def test_a_mass_back_at_its_start_has_no_rise(calcul) -> None:
    values = array('i', [0, 0, 50, 150, 200, 100, 0, 0, 0, 0, 0, 0])
    times = array('i', range(0, 2400, 200))
    assert calcul.bornes(times, values, len(values)) is None


def test_a_rise_already_done_at_the_first_measure_has_no_bounds(calcul) -> None:
    assert calcul.bornes(array('i', range(0, 2400, 200)), array('i', [100] * 12), 12) is None


def at(times, *points):
    """Heights (mm) at `times` along straight lines between (time in s, height) points."""
    values = array('i')
    for t in times:
        t /= 1000
        value = points[-1][1]
        for (t0, h0), (t1, h1) in zip(points, points[1:]):
            if t < t1:
                value = h0 + (h1 - h0) * max(0, t - t0) / (t1 - t0)
                break
        values.append(round(value))
    return values


def measured(calcul, seconds, *points):
    """(height in mm, duration in ms) of the rise found along `points`, or None."""
    times = array('i', range(0, int(seconds * 1000) + 1, 200))
    values = at(times, *points)
    calcul.orienter(values, len(values))
    found = calcul.bornes(times, values, len(values))
    if found is None:
        return None
    start, end = found
    return values[end] - values[start], times[end] - times[start]


def assert_speed(result, speed, height):
    assert result is not None
    assert result[0] == pytest.approx(height, abs=25)
    assert result[0] / result[1] * 1000 == pytest.approx(speed, rel=0.03)


@pytest.mark.parametrize('sign', [1, -1])
@pytest.mark.parametrize('shift', [11, 15, 29, -11, -15, -29])
def test_a_shift_before_the_rise_is_not_part_of_it(calcul, shift, sign) -> None:
    top = 485 + shift
    # just after the height 0, then 3 s after the start with the wind 9 s later
    early = [(0, 0), (0.2, shift), (6, shift), (15.7, top)]
    late = [(3, 0), (3.2, shift), (12, shift), (21.7, top)]
    for points in early, late:
        points = [(t, sign * h) for t, h in points]
        assert_speed(measured(calcul, points[-1][0] + 2.2, *points), 50, 485)


def test_a_wrong_height_0_below_the_rest_is_corrected(calcul) -> None:
    assert_speed(measured(calcul, 13.2, (0, 100), (1.6, 100), (11, 570)), 50, 470)


def test_a_wrong_height_0_beyond_the_arrival_gives_no_power(calcul) -> None:
    assert measured(calcul, 12.2, (0, 500), (2, 500), (10, 100)) is None


def test_a_hand_removed_at_once_is_not_a_rise(calcul) -> None:
    assert measured(calcul, 3, (0, 0), (0.2, 500)) is None


def test_a_rise_that_starts_at_once_after_a_shift_gives_no_power(calcul) -> None:
    assert measured(calcul, 12.2, (0, 20), (0.4, 20), (10, 500)) is None


def test_a_short_stop_during_the_rise_is_part_of_it(calcul) -> None:
    height, duration = measured(calcul, 16.8, (3, 0), (7, 200), (8.5, 200), (14.5, 500))
    assert height == pytest.approx(490, abs=15)
    assert 11000 <= duration <= 11600


def test_a_mass_that_comes_down_before_it_stops_gives_no_power(calcul) -> None:
    assert measured(calcul, 14.2, (3, 0), (4, 500), (12, 200)) is None
    # a small swing back, under SEUIL_DEPART_MM, is accepted
    assert measured(calcul, 15.4, (3, 0), (13, 500), (13.2, 480)) is not None


def test_the_two_thresholds_go_together(calcul) -> None:
    assert calcul.SEUIL_DEPART_MM > 2 * calcul.TOLERANCE_MM


def test_the_array_beyond_the_measures_is_ignored(calcul) -> None:
    times, values = heights(3, 10, 500, 2)
    more = array('i', [0] * 50)
    assert calcul.bornes(times + more, values + more, len(values)) == calcul.bornes(
        times, values, len(values)
    )


# --- the whole program -----------------------------------------------------------------------


class Stop(Exception):
    """Ends the simulated program."""


class World:
    """The mass is at distance(t) in mm (-1: not seen); one measure is ready every period_ms."""

    def __init__(self, distance, turns=(), presses=(1000,), limit_ms=40000, period_ms=200):
        self.now = 0
        self.distance = distance
        self.turns = list(turns)
        self.presses = list(presses)
        self.limit_ms = limit_ms
        self.period_ms = period_ms
        self.taken = 0
        self.unplugged = []  # (from, to) of the Magnet Sensor
        self.chip = True
        self.never_ready = False
        self.blocked_reads = 0
        self.pages = []  # (time, texts)
        self.lines = []
        self.disk = True
        self.disk_fails = False

    def plugged(self):
        return not any(a <= self.now < b for a, b in self.unplugged)


def program(world, monkeypatch):
    clock = types.ModuleType('time')

    def sleep_ms(ms):
        world.now += ms
        if world.now > world.limit_ms:
            raise Stop

    clock.sleep_ms = sleep_ms
    clock.ticks_ms = lambda: world.now
    clock.ticks_diff = lambda a, b: a - b

    class Buttons:
        def begin(self):
            return True

        def is_pressed(self, name):
            return False

        def was_pressed(self, name):
            world.now += 1
            due = [t for t in world.presses if t <= world.now] if name == 'A' else []
            for t in due:
                world.presses.remove(t)
            return bool(due)

    class Chip:
        def data_ready(self):
            return not world.never_ready and world.now - world.taken >= world.period_ms

    class Distance:
        def begin(self):
            return world.chip

        def read(self):
            if not world.chip:
                return -1
            if world.now - world.taken < world.period_ms or world.never_ready:
                world.blocked_reads += 1
                sleep_ms(200)
            world.taken = world.now
            return world.distance(world.now)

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
            for text in texts:
                check_width('subtitle', text)
            self.cur.extend(texts)

        def show(self):
            world.now += 50
            world.pages.append((world.now, list(self.cur)))

    class UsbFile:
        def set_name(self, name, ext='CSV'):
            assert (name, ext) == ('LEVAGE', 'CSV')
            return world.disk

        def write_line(self, text):
            if not world.disk or world.disk_fails:
                return False
            world.lines.extend(text.split('\n'))
            return True

        def clear(self):
            world.lines.clear()
            return True

    class MagnetSensor:
        def is_connected(self):
            return world.plugged()

        def was_detected(self):
            due = [t for t in world.turns if t <= world.now]
            for t in due:
                world.turns.remove(t)
            return bool(due) and world.plugged()

    steami = types.ModuleType('steami')
    steami.Buttons, steami.Distance, steami.Screen = Buttons, Distance, Screen
    steami.UsbFile = UsbFile

    def content(sector):
        data = ''.join(x + '\n' for x in world.lines).encode()
        return data[256 * sector : 256 * (sector + 1)].ljust(256, b'\xff')

    steami.Steami = types.SimpleNamespace(
        daplink_flash=lambda: types.SimpleNamespace(read_sector=content),
        vl53l1x=lambda: Chip() if world.chip else None,
    )
    jacdac = types.ModuleType('jacdac')
    jacdac.MagnetSensor = MagnetSensor
    for name, module in (('time', clock), ('steami', steami), ('jacdac', jacdac)):
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.delitem(sys.modules, 'releve', raising=False)
    monkeypatch.syspath_prepend(str(FOLDER))
    try:
        runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
    except Stop:
        pass
    return world


@pytest.fixture
def run(monkeypatch):
    return lambda world: program(world, monkeypatch)


def lift(start=5000, end=15000, top=500, first=800, sign=-1):
    """A mass that rises from `start` to `end` (ms); the distance goes from `first`."""

    def distance(now):
        return first + sign * round(top * min(1, max(0, (now - start) / (end - start))))

    return distance


TURNS = range(5100, 15000, 1000)  # 10 turns during the rise


def rows(world):
    return [line.split(';') for line in world.lines[1:] if line]


def texts(world):
    return [text for _, page in world.pages for text in page]


def last(world):
    return world.pages[-1][1]


def milliwatts(page):
    value, unit = page[1].split()
    assert unit == 'mW'
    return float(value)


@pytest.mark.parametrize('first,sign', [(800, -1), (200, 1)])
def test_a_lift_shows_the_power_and_records_the_rise(run, first, sign) -> None:
    world = run(World(lift(first=first, sign=sign), TURNS))
    assert world.lines[0] == 'temps_ms;hauteur_mm;tours'
    data = [[int(x) for x in row] for row in rows(world)]
    assert data[0][1:] == [0, 0]
    assert data[-1][1] == 500
    assert data[-1][2] == 10
    assert [r[0] for r in data] == sorted(r[0] for r in data)
    # 0.05 kg x 9.81 x 0.5 m / 10 s = 24.5 mW
    assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.03)
    assert last(world)[3] in ('9 tours', '10 tours')
    assert world.blocked_reads == 0


def test_the_run_ends_about_two_seconds_after_the_mass_stops(run) -> None:
    world = run(World(lift(), TURNS))
    saved = next(t for t, page in world.pages if 'Enregistrement' in page)
    assert 16500 <= saved <= 17800


def test_a_noisy_sensor_does_not_prevent_the_end(run) -> None:
    noise = random.Random(3)
    clean = lift()
    world = run(World(lambda now: clean(now) + noise.randint(-4, 4), TURNS))
    assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.1)


def test_a_wrong_measure_on_a_bound_does_not_change_the_height(run) -> None:
    clean = lift()
    for bad in range(4600, 5600, 200):  # around the start of the rise
        world = run(World(lambda now: 300 if bad <= now < bad + 200 else clean(now), TURNS))
        assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.05)


def test_two_fast_turns_between_two_distances_both_count(run) -> None:
    turns = range(5100, 15000, 100)  # 10 turns per second, twice as many as distances
    world = run(World(lift(), turns))
    assert int(rows(world)[-1][2]) >= 95


def test_the_rest_does_not_end_the_run_before_the_rise(run) -> None:
    world = run(World(lift(start=20000, end=30000), range(20100, 30000, 1000)))
    assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.03)


def test_no_rise_until_the_longest_time_records_nothing(run) -> None:
    world = run(World(lambda now: 800, limit_ms=80000))
    assert last(world)[1:3] == ['--', 'Pas de montée']
    assert rows(world) == []


def test_a_rise_longer_than_the_longest_time_is_recorded_without_power(run) -> None:
    world = run(World(lift(end=205000, top=2000, first=2500), limit_ms=80000))
    assert last(world)[1:3] == ['--', 'Durée max.']
    assert 0 < int(rows(world)[-1][0]) <= 60300


def test_a_mass_that_falls_back_has_no_power(run) -> None:
    def distance(now):
        return 800 if now < 5000 or now > 6500 else 500

    world = run(World(distance))
    assert last(world)[1:3] == ['--', 'À recommencer']
    assert rows(world)


def test_a_stops_the_run_at_once_and_nothing_is_written(run) -> None:
    world = run(World(lift(), TURNS, presses=[1000, 9000]))
    assert last(world)[1:3] == ['--', 'Arrêté']
    assert world.pages[-1][0] <= 9200
    assert rows(world) == []


def test_a_stops_the_measure_of_the_start_too(run) -> None:
    world = run(World(lambda now: -1, presses=[1000, 1500]))
    assert last(world)[2] == 'Arrêté'
    assert world.pages[-1][0] <= 1700


def test_a_press_during_the_writing_does_not_start_a_run(run) -> None:
    world = World(lift(start=8000, end=18000), TURNS, limit_ms=60000)
    world.presses = [4000, 21500]

    class Slow(list):
        def extend(self, more):
            world.now += 3000
            super().extend(more)

    world.lines = Slow()
    run(world)
    assert last(world)[1].endswith('mW')
    assert not world.presses


def test_without_magnet_module_the_run_does_not_start_then_works_once_plugged(run) -> None:
    world = World(lift(), TURNS, presses=[1000])
    world.unplugged = [(0, 3000)]
    run(world)
    assert last(world)[1:] == ['--', 'Magnet Sensor', 'non branché']
    assert rows(world) == []
    world = World(lift(), TURNS, presses=[1000, 3500])
    world.unplugged = [(0, 3000)]
    run(world)
    assert last(world)[1].endswith('mW')


def test_magnet_module_unplugged_during_the_rise(run) -> None:
    world = World(lift(), TURNS)
    world.unplugged = [(8000, 11000)]
    run(world)
    assert 'nan' not in ''.join(world.lines)
    assert '-1' not in ''.join(world.lines)
    times = [int(row[0]) for row in rows(world)]
    assert max(b - a for a, b in zip(times, times[1:])) >= 2800  # no line meanwhile
    assert 'tours : --' in texts(world)
    assert last(world)[1].endswith('mW')
    assert last(world)[3] == 'tours : --'


def test_without_target_at_the_start_the_run_does_not_start(run) -> None:
    world = run(World(lambda now: -1))
    assert last(world)[1:3] == ['--', 'Pas de cible']
    assert rows(world) == []


def test_without_distance_sensor_the_run_does_not_start(run) -> None:
    world = World(lambda now: 800)
    world.chip = False
    run(world)
    assert last(world)[1:3] == ['--', 'Pas de cible']


def test_a_target_lost_for_a_while_shows_dashes_and_resumes(run) -> None:
    clean = lift()
    world = run(World(lambda now: -1 if 8000 <= now < 10000 else clean(now), TURNS))
    live = [page for t, page in world.pages if 8500 <= t < 10000]
    assert live and all(page[1] == '--' for page in live)
    assert '-1' not in ''.join(world.lines)
    assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.03)


def test_a_chip_that_never_says_ready_is_still_read(run) -> None:
    world = World(lift(start=8000, end=18000), TURNS)
    world.never_ready = True
    run(world)
    assert world.blocked_reads > 0
    assert last(world)[1].endswith('mW')


def shifted(shift, from_ms, start, speed=50, top=485, first=800):
    """At rest at `first`, shifted by `shift` mm at `from_ms`, then a rise at `speed` mm/s."""

    def distance(now):
        height = min(top, max(0, (now - start) * speed / 1000))
        return first - round(height + (shift if now >= from_ms else 0))

    return distance


@pytest.mark.parametrize('shift', [15, -15])
@pytest.mark.parametrize('from_ms,start', [(2600, 9000), (5500, 14500)])
def test_a_shift_before_the_wind_does_not_change_the_power(run, shift, from_ms, start) -> None:
    world = run(World(shifted(shift, from_ms, start), TURNS))
    assert milliwatts(last(world)) == pytest.approx(24.5, rel=0.04)
    data = [[int(x) for x in row] for row in rows(world)]
    assert data[-1][1] == 485 + shift


def test_a_hand_seen_as_the_height_0_gives_no_power(run) -> None:
    # the hand is at 300 mm during « Ne pas bouger », the mass at 800 mm then rises to 400 mm
    def distance(now):
        return 300 if now < 2150 else 800 - round(min(400, max(0, (now - 3000) / 20)))

    world = run(World(distance, TURNS))
    assert last(world)[1:3] == ['--', 'À recommencer']
    assert rows(world)


def test_a_mass_that_comes_down_in_part_has_no_power(run) -> None:
    def distance(now):
        return 800 - round(
            min(500, max(0, (now - 5000) / 2), max(200, 500 - (now - 6000) * 0.0375))
        )

    world = run(World(distance, TURNS))
    assert last(world)[1:3] == ['--', 'À recommencer']


def test_a_full_file_is_said_and_the_program_goes_on(run) -> None:
    second = lift(start=30000, end=40000)
    clean = lift()
    world = World(
        lambda now: clean(now) if now < 22000 else second(now),
        presses=[1000, 26000],
        limit_ms=60000,
    )
    world.lines = ['temps_ms;hauteur_mm;tours'] + ['1;2;3456789'] * 1312  # 15 770 bytes
    run(world)
    results = [page for _, page in world.pages if page[1].endswith(' mW')]
    assert len(results) == 2  # the second run is measured too
    for page in results:
        assert milliwatts(page) == pytest.approx(24.5, rel=0.03)
        assert page[3] == 'fichier plein'
    assert len('\n'.join(world.lines)) < 16000


@pytest.mark.parametrize('disk,fails', [(False, False), (True, True)])
def test_without_file_the_screen_says_so_and_the_power_is_given(run, disk, fails) -> None:
    world = World(lift(), TURNS)
    world.disk, world.disk_fails = disk, fails
    world.presses = [3000]  # after the message of the recorder
    run(world)
    assert last(world)[1].endswith('mW')
    assert last(world)[3] == 'sans fichier'


def test_two_runs_in_a_row(run) -> None:
    first, second = lift(), lift(start=30000, end=40000)

    def distance(now):
        return first(now) if now < 22000 else second(now)

    turns = list(TURNS) + [t + 25000 for t in TURNS]
    world = run(World(distance, turns, presses=[1000, 26000], limit_ms=60000))
    data = rows(world)
    assert [row[0] for row in data].count(data[0][0]) >= 1
    starts = [i for i in range(1, len(data)) if int(data[i][0]) < int(data[i - 1][0])]
    assert len(starts) == 1
    assert data[starts[0]][2] == '0'  # the turns start again from 0
