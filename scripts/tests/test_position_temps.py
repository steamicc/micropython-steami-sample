# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/position-temps/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import math
import random
import runpy
import sys
import types
from array import array
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'position-temps'
HEADER = 'temps_ms;distance_mm'
START = 'A : démarrer'
PERIOD_MS = 38  # of the sensor after set_fast()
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
    def __init__(self, position, events=(1000,), limit_ms=60000, start=0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        # Distance in mm from the time in ms; -1: nothing seen, None: the chip does not answer.
        self.position = position
        self.events = sorted(events)  # presses of A, ms
        self.limit_ms = limit_ms
        self.fast = True  # what set_fast() returns
        self.fast_calls = 0
        self.mute_ms = 1  # what a read costs when the chip does not answer
        self.mute_reads = 0
        self.refused = set()  # reads refused at once, by the number of measures before them
        self.lost_setup = False  # the chip answers set_fast(), but gives no more measure
        self.measured = 0  # time of the measure kept by the chip
        self.reads = []
        self.pages = []
        self.data = b''
        self.writes = 0
        self.fail_after = None  # writes accepted before a refusal
        self.disk = True
        self.width = 240

    def rows(self):
        lines = self.data.decode().split('\n')
        return [tuple(map(int, line.split(';'))) for line in lines if line and line != HEADER]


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
                pressed = False
                while name == 'A' and world.events and world.events[0] <= world.now:
                    world.events.pop(0)
                    pressed = True
                return pressed

        class Distance:
            def set_fast(self):
                world.fast_calls += 1
                return world.fast and (world.lost_setup or world.position(world.now) is not None)

            def read(self):
                """The measure that waits in the chip, else the next one, as the driver does."""
                refused = len(world.reads) in world.refused
                world.refused.discard(len(world.reads))
                if not world.fast or refused or world.position(world.now) is None:
                    world.now += world.mute_ms
                    world.mute_reads += 1
                    return -1
                if world.measured is None:
                    sleep_ms(PERIOD_MS - world.now % PERIOD_MS)
                    world.measured = world.now
                mm = world.position(world.measured) or -1
                world.reads.append((world.measured, world.now))
                world.measured = None
                return mm

        class Screen:
            width = world.width

            def begin(self):
                return True

            def clear(self):
                self.cur = []

            def title(self, text):
                check_width('title', text)
                self.cur.append(str(text))

            def value(self, text, unit=None, y_offset=0):
                assert y_offset == (-10 if self.cur[0] == 'Position' else 0)  # clear of the title
                assert len(unit or '') <= 15  # the widest line of the round screen on 128 px
                self.cur.append(str(text) + (' ' + unit if unit else ''))

            def subtitle(self, *texts):
                assert len(texts) <= 3
                for text in texts:
                    check_width('subtitle', text)
                self.cur.extend(texts)

            def show(self):
                world.now += 80
                world.measured = world.now - world.now % PERIOD_MS  # nobody reads meanwhile
                world.pages.append(self.cur)

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('POSITION', 'CSV')
                return world.disk

            def write_line(self, text):
                world.now += 150 * (1 + len(text.encode()) // 30)
                if world.fail_after is not None and world.writes >= world.fail_after:
                    return False
                world.writes += 1
                world.data += text.encode() + b'\n'
                return True

            def clear(self):
                world.data = b''
                return True

        def read_sector(n):
            return world.data[n * 256 : n * 256 + 256].ljust(256, b'\xff')

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Distance = Distance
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


@pytest.fixture(scope='module')
def functions():
    """The settings and the pure functions of the program, without the board."""
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    scope = {}
    exec(source[source.index('DUREE_S =') : source.index('# Réservés une fois')], scope)
    exec(source[source.index('def lisser') : source.index('def afficher')], scope)
    return types.SimpleNamespace(**scope)


def sample(position, seconds, noise=0, lost=0, hole=(0, 0), seed=1):
    """Times (ms) and distances (mm) as the program keeps them."""
    rng = random.Random(seed)
    times, distances = array('i'), array('i')
    t = rng.random() * PERIOD_MS
    while t < seconds * 1000:
        if rng.random() >= lost and not hole[0] < t < hole[1]:
            times.append(round(t))
            distances.append(round(position(t) + rng.gauss(0, noise)))
        t += PERIOD_MS + rng.choice((0, 0, 0, 1))
    return times, distances, len(times)


def uniform(speed, length, begin=1500, origin=300):
    """A position at rest, then moving at `speed` (mm/s) along `length` mm, then at rest."""

    def position(ms):
        way = min(length, max(0, abs(speed) * (ms - begin) / 1000))
        return round(origin + (way if speed > 0 else -way))

    return position


def leaving(ms):
    """200 mm/s during 3 s, again every 25 s: a full series for each press of A."""
    return uniform(200, 600, begin=2000)(ms % 25000)


def speed_of(result):
    """The speed (mm/s) that a student finds again from the two points of the curve."""
    _, _, t1, x1, t2, x2 = result
    assert t2 > t1
    return 1000 * abs(x2 - x1) / (t2 - t1)


def middle_speed(position, seconds=5):
    """The true mean speed (mm/s) between 20 and 80 % of the way of a motion without noise."""
    first, last = position(0), position(seconds * 1000)
    times = [
        next(ms for ms in range(seconds * 1000) if (position(ms) - first) / (last - first) >= part)
        for part in (0.2, 0.8)
    ]
    return 600 * abs(last - first) / (times[1] - times[0])


def moving(shape, length, seconds, begin=1000):
    """At rest, then `length` mm (negative: towards the board) in `seconds` s, then at rest."""

    def position(ms):
        u = min(1, max(0, (ms - begin) / 1000 / seconds))
        return (1250 if length < 0 else 300) + length * shape(u)

    return position


def steady(u):
    return u


def from_rest(u):
    return u * u


def to_rest(u):
    return u * (2 - u)


def smooth(u):
    return (1 - math.cos(math.pi * u)) / 2


def pushed(u):
    """The usual model of a move of the hand."""
    return u**3 * (10 - 15 * u + 6 * u * u)


def check_errors(errors, middle=0.02, worst=0.06):
    errors = sorted(abs(error) for error in errors)
    assert errors[len(errors) // 2] <= middle
    assert errors[-1] <= worst


def no_speed(result, answer):
    return result[0] == answer and result[2:] == (0, 0, 0, 0)


@pytest.mark.parametrize(
    'length, seconds', [(150, 1.5), (150, 3), (300, 1), (300, 3), (600, 1), (900, 1), (900, 3)]
)
@pytest.mark.parametrize('lost', [0, 0.1])
def test_a_uniform_motion_gives_its_speed(functions, length, seconds, lost) -> None:
    errors = []
    for seed in range(60):
        way = -length if seed % 2 else length
        position = moving(steady, way, seconds, 800 + 11 * seed)
        result = functions.analyser(*sample(position, 5, 2, lost, seed=seed))
        assert result[0] == ("s'approche" if way < 0 else "s'éloigne")
        assert result[1] == pytest.approx(way, abs=6)
        assert (result[5] - result[3]) == pytest.approx(0.6 * way, abs=5)
        errors.append(speed_of(result) * seconds / length - 1)
    check_errors(errors, worst=0.06 if length >= 300 else 0.1)


@pytest.mark.parametrize('wrong', [-300, -100, 100, 300])
@pytest.mark.parametrize('length, seconds', [(300, 1), (600, 2), (-900, 1)])
def test_one_wrong_measure_anywhere_changes_nothing(functions, wrong, length, seconds) -> None:
    errors = []
    for seed in range(3):
        position = moving(steady, length, seconds, 1000 + 11 * seed)
        times, distances, n = sample(position, 5, 2, seed=seed)
        for i in range(n):
            series = distances[:]
            series[i] += wrong
            result = functions.analyser(times, series, n)
            assert result[1] == pytest.approx(length, rel=0.02)
            errors.append(speed_of(result) * seconds / abs(length) - 1)
    check_errors(errors)


@pytest.mark.parametrize('pause', [0.5, 1, 2])
@pytest.mark.parametrize('part', [0.05, 0.1, 0.15, 0.85, 0.9, 0.95])
@pytest.mark.parametrize('length', [300, 600])
def test_a_pause_near_an_end_does_not_count(functions, pause, part, length) -> None:
    speed = 300
    stop = 800 + part * length / speed * 1000

    def position(ms):
        if ms > stop:
            ms = max(stop, ms - pause * 1000)
        return moving(steady, length, length / speed, 800)(ms)

    errors = []
    for seed in range(20):
        result = functions.analyser(*sample(position, 5, 2, seed=seed))
        assert result[1] == pytest.approx(length, abs=6)
        errors.append(speed_of(result) / speed - 1)
    check_errors(errors)


def test_a_pause_in_the_middle_counts(functions) -> None:
    def position(ms):
        return moving(steady, 600, 2)(ms if ms < 2000 else max(2000, ms - 1000))

    for seed in range(20):
        result = functions.analyser(*sample(position, 5, 2, seed=seed))
        assert speed_of(result) == pytest.approx(360 / 2.2, rel=0.03)


@pytest.mark.parametrize('shape', [from_rest, to_rest, smooth, pushed])
@pytest.mark.parametrize('length, seconds', [(300, 1), (-300, 1.5), (500, 1.5), (-900, 2)])
def test_the_speed_is_the_one_of_the_middle_of_the_way(functions, shape, length, seconds) -> None:
    truth = middle_speed(moving(shape, length, seconds))
    errors = []
    for seed in range(60):
        position = moving(shape, length, seconds, 800 + 11 * seed)
        result = functions.analyser(*sample(position, 5, 2, seed=seed))
        errors.append(speed_of(result) / truth - 1)
    check_errors(errors)


@pytest.mark.parametrize('speed', [50, 150, 400])
def test_a_motion_already_started_and_not_finished_gives_its_speed(functions, speed) -> None:
    for seed in range(20):
        seconds = 900 / speed if speed > 200 else 5
        series = sample(uniform(speed, 5000, begin=-500), seconds, 2, seed=seed)
        result = functions.analyser(*series)
        assert result[0] == "s'éloigne"
        assert speed_of(result) == pytest.approx(speed, rel=0.06)


@pytest.mark.parametrize('begin', range(700, 2300, 100))
def test_a_hole_of_300_ms_does_not_spoil_the_speed(functions, begin) -> None:
    for seed in range(5):
        position = moving(steady, 600, 1.5)
        hole = (begin, begin + 262)  # two measures at most 300 ms from each other
        result = functions.analyser(*sample(position, 5, 2, hole=hole, seed=seed))
        assert speed_of(result) == pytest.approx(400, rel=0.06)


@pytest.mark.parametrize('level, speed', [(0.2, 300), (0.5, 360 / 1.867), (0.8, 300)])
def test_a_small_step_back_counts_only_in_the_middle(functions, level, speed) -> None:
    """The curve goes through the level three times: 40 mm back, with two short stops, then on.

    From the last time at 20 % to the first time at 80 %.
    """
    way = 600 * level
    turn = 1000 + (way + 20) / 0.3
    corners = [(1000, 0), (turn, way + 20), (turn + 200, way + 20), (turn + 333, way - 20)]
    corners += [(turn + 533, way - 20), (turn + 533 + (620 - way) / 0.3, 600), (9999, 600)]

    def position(ms):
        t0, x0 = 0, 0
        for t1, x1 in corners:
            if ms <= t1:
                return 300 + x0 + (x1 - x0) * (ms - t0) / (t1 - t0)
            t0, x0 = t1, x1

    for seed in range(20):
        result = functions.analyser(*sample(position, 5, 2, seed=seed))
        assert speed_of(result) == pytest.approx(speed, rel=0.05)


@pytest.mark.parametrize('low, high', [(300, 340), (300, 380), (300, 700), (1, 1300)])
def test_random_measures_give_no_speed(functions, low, high) -> None:
    rng = random.Random(1)
    times = array('i', range(0, 38 * 130, 38))
    for _ in range(1500):
        n = rng.randint(10, 130)
        distances = array('i', (rng.randint(low, high) for _ in range(n)))
        result = functions.analyser(times, distances, n)
        assert result[0] in ('Immobile', 'Aller-retour', 'Trop agité', 'Trop rapide'), result
        assert no_speed(result, result[0])


def test_any_series_gives_an_answer_within_its_duration(functions) -> None:
    """Steps, holes, wrong measures and equal times: no exception, two points of the series."""
    rng = random.Random(2)
    for _ in range(5000):
        times, distances = array('i'), array('i')
        t, mm = 0, rng.randint(1, 1300)
        n = rng.randint(10, 60)
        for _ in range(n):
            times.append(t)
            distances.append(mm)
            t += rng.choice((0, 1, 38, 38, 38, 290))
            mm = min(1300, max(1, mm + rng.choice((0, 0, 5, 20, -5, 40, 600, -600))))
        answer, _, t1, _, t2, _ = functions.analyser(times, distances, n)
        if answer.startswith("s'"):
            assert 0 <= t1 < t2 <= times[-1]
        else:
            assert t1 == t2 == 0


def test_without_motion_there_is_no_speed(functions) -> None:
    for seed in range(100):
        still = sample(lambda ms: 700, 5, 5, seed=seed)
        assert no_speed(functions.analyser(*still), 'Immobile')
    assert no_speed(functions.analyser(*sample(uniform(100, 40), 5)), 'Immobile')


@pytest.mark.parametrize('back', [80, 300])
def test_a_round_trip_gives_no_speed(functions, back) -> None:
    def position(ms):
        if ms < 2500:
            return uniform(300, 300)(ms)
        return uniform(-300, back, begin=2500, origin=600)(ms)

    for seed in range(20):
        assert no_speed(functions.analyser(*sample(position, 5, 2, seed=seed)), 'Aller-retour')


def test_two_wrong_measures_do_not_make_a_motion(functions) -> None:
    times, distances, n = sample(lambda ms: 700, 5, 1)
    distances[40] = 1200
    distances[41] = 90
    distances[0] = 1200
    assert no_speed(functions.analyser(times, distances, n), 'Immobile')


@pytest.mark.parametrize('noise', [0, 2])
def test_a_jump_is_too_fast(functions, noise) -> None:
    """A hand taken away from the sensor, for instance."""
    for seed in range(20):
        jump = sample(lambda ms: 300 if ms < 2000 else 900, 5, noise, seed=seed)
        assert no_speed(functions.analyser(*jump), 'Trop rapide')


@pytest.mark.parametrize('noise', [0, 2])
@pytest.mark.parametrize('jump', ['hand first', 'wall last', 'hand and wall'])
def test_a_jump_added_to_a_true_motion_gives_no_speed(functions, jump, noise) -> None:
    """The hand that pressed A, or the wall behind the mobile: no wrong speed without a word."""
    for seed in range(40):
        hand = 200 + 10 * seed if 'hand' in jump else 0
        wall = 3000 + 30 * seed if 'wall' in jump else 9999

        def position(ms, hand=hand, wall=wall):
            if ms < hand:
                return 100
            return 1200 if ms >= wall else 300 + min(300, max(0, ms - 1000) * 0.2)

        assert no_speed(functions.analyser(*sample(position, 5, noise, seed=seed)), 'Trop rapide')


def test_a_quick_motion_is_not_taken_for_a_jump(functions) -> None:
    """One meter and a half per second, more than the way asks for."""
    for seed in range(40):
        series = sample(moving(steady, 900, 0.6, 1000 + 7 * seed), 5, 2, seed=seed)
        assert functions.analyser(*series)[0] == "s'éloigne"


def test_too_few_measures_in_the_middle_give_no_speed(functions) -> None:
    for seed in range(20):
        series = sample(moving(steady, 300, 0.15, 1000 + 7 * seed), 5, 2, seed=seed)
        assert no_speed(functions.analyser(*series), 'Trop rapide')


def test_a_clock_that_does_not_move_gives_no_speed(functions) -> None:
    away = array('i', range(300, 900, 20))
    assert no_speed(functions.analyser(array('i', [7] * 30), away, 30), 'Trop rapide')


@pytest.mark.parametrize('n', [10, 11, 12])
def test_the_shortest_series_can_be_analysed(functions, n) -> None:
    times = array('i', range(0, 38 * n, 38))
    away = array('i', range(300, 300 + 20 * n, 20))
    assert functions.analyser(times, away, n)[0] in ("s'éloigne", 'Trop rapide')
    away[4] = 1200
    away[6] = 1
    functions.analyser(times, away, n)


def points_of(page):
    """The two points of a result page: (x1, x2, t1, t2)."""
    ways, times = page[2], page[3]
    assert ways.endswith(' mm') and times.endswith(' ms')
    return [int(x) for x in ways[:-3].split(' à ') + times[:-3].split(' à ')]


def test_the_title_is_shorter_on_a_small_screen(run) -> None:
    world = World(leaving)
    world.width = 128
    run(world)
    titles = {page[0] for page in world.pages}
    assert 'Position' in titles
    assert 'Position-temps' not in titles


def test_a_series_gives_the_speed_and_the_file(run, capsys) -> None:
    world = run(World(leaving))
    page = world.pages[-1]
    assert (page[0], page[4]) == ('Position-temps', START)
    assert page[1].endswith(" cm/s s'éloigne")
    assert float(page[1].split()[0]) == pytest.approx(20, rel=0.02)
    # The calculation can be done again with the two points shown.
    x1, x2, t1, t2 = points_of(page)
    assert (x1, x2) == (pytest.approx(420, abs=3), pytest.approx(780, abs=3))
    assert page[1].split()[0] == f'{100 * (x2 - x1) / (t2 - t1):.1f}'
    console = capsys.readouterr().out
    assert f'{x1} mm à {t1} ms' in console and f'{x2} mm à {t2} ms' in console
    assert '20 %' in console and '80 %' in console
    # And the two points are on the curve of the file.
    rows = world.rows()
    for mm, ms in ((x1, t1), (x2, t2)):
        assert min(abs(row[0] - ms) + abs(row[1] - mm) for row in rows) < PERIOD_MS
    assert world.data.startswith(HEADER.encode() + b'\n0;')
    assert 125 <= len(rows) <= 132


def test_the_program_fits_the_try_button() -> None:
    """24 576 bytes on /ram for main.py and releve.py, in blocks of 512 bytes."""
    sizes = [(FOLDER / name).stat().st_size for name in ('main.py', 'releve.py')]
    assert sum(-(-size // 512) * 512 for size in sizes) <= 24576


def test_a_target_out_of_range_gives_no_speed_but_keeps_the_points(run) -> None:
    """It goes past the range, and nothing is seen until the end."""
    world = run(World(lambda ms: -1 if ms > 3500 else leaving(ms)))
    assert world.pages[-1][1:3] == ['--', 'Trop loin']
    assert 50 < len(world.rows()) < 80


def test_no_measure_during_a_while_in_the_middle_is_told_too(run) -> None:
    world = run(World(lambda ms: -1 if 3000 < ms < 3500 else leaving(ms)))
    assert world.pages[-1][1:3] == ['--', 'Trop loin']


def test_nothing_is_measured_before_a(run) -> None:
    world = run(World(leaving, events=()))
    assert world.reads == []
    assert world.fast_calls == 1
    assert world.pages[-1] == ['Position-temps', '--', START]


def test_the_measure_that_waited_in_the_chip_is_thrown_away(run) -> None:
    world = run(World(leaving, events=(5000,)))
    taken, read = world.reads[0]
    assert read > taken  # an old one, on purpose
    assert all(read == taken for taken, read in world.reads[1:])
    assert len(world.rows()) == len(world.reads) - 2  # and the one after the end


def test_the_times_come_from_the_clock_and_start_at_0(run) -> None:
    world = World(leaving)

    def slow(ms):
        if len(world.reads) == 20:
            world.now += 100  # one slow read
        return leaving(ms)

    world.position = slow
    run(world)
    times = [row[0] for row in world.rows()]
    assert times[0] == 0
    steps = [b - a for a, b in zip(times, times[1:])]
    assert max(steps) >= 100 and sorted(steps)[len(steps) // 2] == PERIOD_MS
    assert times[-1] < 5 * 1000


def test_no_page_and_no_write_during_the_measure(run) -> None:
    world = run(World(leaving))
    gaps = [b[1] - a[1] for a, b in zip(world.reads[1:], world.reads[2:])]
    assert set(gaps) == {PERIOD_MS}
    assert ['Position-temps', '...', 'Mesure', 'A : arrêter'] in world.pages


def test_a_stops_the_measure_and_keeps_what_was_measured(run) -> None:
    world = run(World(leaving, events=(1000, 5000)))
    times = [row[0] for row in world.rows()]
    assert 3500 < times[-1] < 4000
    assert world.pages[-1][1] != '--'


def test_a_press_during_the_writing_does_not_start_another_series(run) -> None:
    world = run(World(leaving, events=(1000, 5 * 1000 + 2500)))
    assert [row[0] for row in world.rows()].count(0) == 1
    assert world.pages[-1][1] != '--'


def test_a_series_stopped_at_once_is_not_written(run) -> None:
    world = run(World(leaving, events=(1000, 1200)))
    assert world.rows() == []
    assert world.pages[-1] == ['Position-temps', '--', 'Série courte', START]


def test_lost_measures_give_no_point_and_are_counted_when_many(run) -> None:
    def some(ms):
        return -1 if ms // PERIOD_MS % 5 == 0 else leaving(ms)

    world = run(World(some))
    assert all(mm > 0 for _, mm in world.rows())
    lost = sum(some(taken) < 0 for taken, _ in world.reads[1:])
    assert set(world.pages[-1]) & {f'{lost} perdues', f'{lost - 1} perdues'}


def test_a_few_lost_measures_are_not_told(run) -> None:
    world = run(World(lambda ms: -1 if ms // PERIOD_MS % 20 == 0 else leaving(ms)))
    assert not any('perdues' in line for page in world.pages for line in page)


def test_nothing_in_sight_is_told_and_not_written(run) -> None:
    world = run(World(lambda ms: -1 if ms < 25000 else leaving(ms), events=(1000, 26000)))
    assert any(page[1:3] == ['--', 'Trop loin'] for page in world.pages)
    assert [row[0] for row in world.rows()].count(0) == 1  # the second series only
    assert world.pages[-1][1] != '--'


def test_without_sensor_nothing_is_measured_and_a_tries_again(run) -> None:
    world = World(leaving, events=(1000, 3000))
    world.fast = False
    run(world)
    assert world.reads == [] and world.rows() == []
    assert world.fast_calls == 3
    assert world.pages[-1] == ['Position-temps', '--', 'Pas de capteur', START]


def test_the_file_and_the_losses_come_before_the_calculation(run, capsys) -> None:
    """Three lines at most: the console still gives the calculation."""
    world = World(lambda ms: -1 if ms // PERIOD_MS % 5 == 0 else leaving(ms), events=(3000,))
    world.disk = False
    page = run(world).pages[-1]
    assert page[1].endswith(" cm/s s'éloigne")
    assert page[2] == 'sans fichier' and page[3].endswith(' perdues')
    assert ' mm à ' in capsys.readouterr().out


@pytest.mark.parametrize('mute_ms', [1, 50, 2100])  # refused at once, bus stuck, chip lost
def test_a_sensor_that_stops_answering_is_not_a_target_out_of_range(run, mute_ms) -> None:
    world = World(lambda ms: None if 3500 < ms < 20000 else leaving(ms), events=(1000, 26000))
    world.mute_ms = mute_ms
    run(world)
    results = [page for page in world.pages if START in page][1:]
    assert results[0][1:3] == ['--', 'Pas de capteur']
    for line in results[0]:
        assert 'perdues' not in line or int(line.split()[0]) <= 5000 // PERIOD_MS
    assert ' cm/s ' in results[-1][1]  # the next series
    assert [row[0] for row in world.rows()].count(0) == 2  # the points already taken are kept


def test_a_sensor_that_answers_but_measures_no_more_is_told(run) -> None:
    world = World(lambda ms: None if ms > 3500 else leaving(ms))
    world.mute_ms = 2100  # the driver gives up after 2 s
    world.lost_setup = True
    run(world)
    assert world.pages[-1][1:3] == ['--', 'Pas de capteur']
    assert world.mute_reads == 1


def test_a_short_silence_of_the_sensor_is_told_too(run) -> None:
    world = run(World(lambda ms: None if 3000 < ms < 3400 else leaving(ms)))
    assert world.pages[-1][1:3] == ['--', 'Pas de capteur']
    assert world.mute_reads < 10


def test_one_refused_read_does_not_stop_the_series(run) -> None:
    world = run(World(lambda ms: None if 3000 < ms < 3015 else leaving(ms)))
    assert world.mute_reads > 0
    assert ' cm/s ' in world.pages[-1][1]


def test_refused_reads_far_from_each_other_do_not_stop_the_series(run) -> None:
    world = World(leaving)
    world.refused = {20, 40, 60, 80, 100}
    run(world)
    assert world.mute_reads == 5
    assert ' cm/s ' in world.pages[-1][1]
    assert world.rows()[-1][0] > 4800


def test_without_disk_the_result_is_shown_and_the_screen_says_it(run, capsys) -> None:
    world = World(leaving, events=(3000,))
    world.disk = False
    run(world)
    assert world.data == b''
    assert world.pages[-1][1] != '--'
    assert world.pages[-1][4] == 'sans fichier'
    assert len(capsys.readouterr().out.split('\n')) > 5 * 26


def test_a_refused_write_is_told_and_the_next_series_tries_again(run) -> None:
    world = World(leaving, events=(1000, 26000))
    world.fail_after = 3

    def position(ms):
        if ms > 26000:
            world.fail_after = None
        return leaving(ms)

    world.position = position
    run(world)
    assert any(page[1] != '--' and 'incomplet' in page for page in world.pages)
    assert world.pages[-1][1] != '--' and world.pages[-1][4] == START
    assert world.rows()[-1][0] > (5 - 1) * 1000


def test_a_full_file_is_told_and_the_program_goes_on(run) -> None:
    events = tuple(1000 + 25000 * k for k in range(13 + 2))
    world = run(World(leaving, events=events, limit_ms=events[-1] + 24000))
    results = [page for page in world.pages if ' cm/s ' in page[1]]
    assert len(results) == 13 + 2
    # The number of whole series the docstring gives.
    assert [('fichier plein' in page) for page in results] == [False] * 13 + [True] * 2
    assert 15400 < len(world.data) <= 16000


def test_the_series_follow_each_other_with_the_time_back_to_0(run) -> None:
    world = run(World(leaving, events=(1000, 26000)))
    times = [row[0] for row in world.rows()]
    assert times.count(0) == 2
    assert times[0] == 0


def test_the_times_are_right_when_ticks_ms_wraps(run) -> None:
    times = [row[0] for row in run(World(leaving, start=TICKS_PERIOD - 3000)).rows()]
    assert times == [row[0] for row in run(World(leaving)).rows()]
