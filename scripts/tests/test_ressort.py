# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/ressort/main.py, with a virtual clock and fake board layers."""

from __future__ import annotations

import math
import random
import runpy
import sys
import types
from array import array
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'ressort'
HEADER = 'temps_ms;distance_mm'
START = 'A : démarrer'
PERIOD_MS = 38  # of the sensor after set_fast()
SECONDS = 10  # of a series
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
        self.position = position  # distance in mm (-1: nothing seen), from the time in ms
        self.events = sorted(events)  # presses of A, ms
        self.limit_ms = limit_ms
        self.fast = True  # what set_fast() returns
        self.mute = (0, 0)  # the sensor does not answer between these two times, ms
        self.mute_ms = 2  # time that read() takes to fail then
        self.answers = False  # what set_fast() returns then
        self.fast_calls = 0
        self.measured = 0  # time of the measure kept by the chip
        self.reads = []
        self.pages = []
        self.data = b''
        self.writes = 0
        self.fail_after = None  # writes accepted before a refusal
        self.disk = True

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
                return world.fast and (world.answers or not self.mute())

            def mute(self):
                return world.mute[0] <= world.now < world.mute[1]

            def read(self):
                """The measure that waits in the chip, else the next one, as the driver does."""
                if not world.fast:
                    return -1
                if self.mute():
                    sleep_ms(world.mute_ms)
                    return -1
                if world.measured is None:
                    sleep_ms(PERIOD_MS - world.now % PERIOD_MS)
                    world.measured = world.now
                mm = world.position(world.measured)
                world.reads.append((world.measured, world.now))
                world.measured = None
                return mm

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
                assert (name, ext) == ('RESSORT', 'CSV')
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


def swing(period, size=40, phase=0.0, damping=1e9, drift=0):
    """A mass around 400 mm; `size` in mm, `period` and `damping` in s, `drift` in mm for 8 s."""

    def position(ms):
        t = ms / 1000
        wave = size * math.exp(-t / damping) * math.sin(2 * math.pi * t / period + phase)
        return 400 + wave + drift * t / 8

    return position


def spring(ms):
    return round(swing(0.8)(ms))


def errors(functions, period, runs=40, noise=0, lost=0, **motion):
    """Relative errors of the period, for several phases; None where none is given."""
    found = []
    for seed in range(runs):
        motion['phase'] = seed * 2.4
        series = sample(swing(period, **motion), SECONDS, noise, lost, seed=seed)
        value, _ = functions.periode(*series)
        found.append(None if value is None else abs(value / 1000 / period - 1))
    return found


@pytest.mark.parametrize('period', [0.3, 0.45, 0.7, 1, 1.4, 1.9])
@pytest.mark.parametrize(
    'conditions, most',
    [
        ({}, 0.003),
        ({'noise': 3}, 0.02),
        ({'noise': 3, 'drift': 40}, 0.02),
        ({'noise': 2, 'damping': 5}, 0.04),
        ({'noise': 2, 'lost': 0.05}, 0.02),
    ],
)
def test_the_period_is_found(functions, period, conditions, most) -> None:
    found = errors(functions, period, **conditions)
    assert None not in found
    assert max(found) < most


@pytest.mark.parametrize('damping, refused', [(1e9, 0), (5, 2)])
def test_a_period_of_two_seconds_is_found(functions, damping, refused) -> None:
    """With 3 periods only, a noisy one may look like the pulling of the mass: a rare refusal."""
    found = errors(functions, 2, runs=200, noise=2, damping=damping)
    assert found.count(None) <= refused
    assert max(error for error in found if error is not None) < 0.05


def held(period, hold, size=40):
    """A mass held `size` mm from its rest position, then let go `hold` ms after the start."""

    def position(ms):
        t = max(0, ms - hold) / 1000
        return 400 - size * math.cos(2 * math.pi * t / period)

    return position


@pytest.mark.parametrize('size', [40, -40])
@pytest.mark.parametrize('hold', [500, 1000, 1500, 2000])
@pytest.mark.parametrize('period', [0.3, 0.5, 0.8, 1, 1.5])
def test_a_mass_let_go_after_the_start_gives_the_right_period(functions, period, hold, size):
    for seed in range(40):
        series = sample(held(period, hold + seed * 17, size), SECONDS, 1, seed=seed)
        value, _ = functions.periode(*series)
        assert value == pytest.approx(1000 * period, rel=0.01)


def pulled(period, hold, size=40, rest=300, pull=500):
    """At rest when A is pressed, then pulled by hand to `size` mm, held `hold` ms, let go."""

    def position(ms):
        if ms < rest + pull:
            x = max(0, ms - rest) / pull
            return 400 + size * x * x * (3 - 2 * x)
        t = max(0, ms - rest - pull - hold) / 1000
        return 400 + size * math.cos(2 * math.pi * t / period)

    return position


@pytest.mark.parametrize('noise', [1, 2])
@pytest.mark.parametrize('size', [40, -40])  # board above the mass, then below
@pytest.mark.parametrize('period', [0.5, 0.8, 1, 1.2, 1.5, 1.8, 2])
def test_pulling_the_mass_after_a_does_not_count_as_a_period(functions, period, size, noise):
    found = []
    for seed in range(300):
        rng = random.Random(seed)
        motion = pulled(period, rng.uniform(200, 800), size, rng.uniform(100, 800))
        value, _ = functions.periode(*sample(motion, SECONDS, noise, seed=seed))
        if value is not None:
            found.append(abs(value / 1000 / period - 1))
    assert len(found) >= 280  # a refusal is allowed, but rare
    assert sorted(found)[len(found) * 95 // 100] < 0.01
    assert max(found) < 0.03


def test_only_the_ends_of_a_run_are_trimmed(functions) -> None:
    trim = functions.ebouter
    assert trim([0, 1000, 2000, 3010, 4000]) == [0, 1000, 2000, 3010, 4000]
    assert trim([0, 1200, 2200, 3200, 4200]) == [1200, 2200, 3200, 4200]
    assert trim([0, 1000, 2000, 3000, 3850]) == [0, 1000, 2000, 3000]
    assert trim([0, 1300, 2500, 3500, 4500, 5500, 6300]) == [2500, 3500, 4500, 5500]
    assert trim([0, 1000, 2000, 3200, 4200, 5200]) == [0, 1000, 2000, 3200, 4200, 5200]


def test_too_few_periods_after_the_trimming_give_no_period(functions) -> None:
    """The pulling, then two periods and a half: three in a row, but one of them is wrong."""
    motion = pulled(2, 600)
    assert functions.periode(*sample(motion, 7.5)) == (None, 0)


def without(series, first, count):
    """The series without `count` measures from the index `first`."""
    times, distances, n = series
    keep = [i for i in range(n) if not first <= i < first + count]
    return (
        array('i', [times[i] for i in keep]),
        array('i', [distances[i] for i in keep]),
        len(keep),
    )


@pytest.mark.parametrize('period', [0.3, 0.4, 0.5, 0.8, 1.2, 2])
def test_no_place_of_a_hole_stops_the_program(functions, period) -> None:
    """Every length and place of a hole; those that leave one measure after or before included."""
    series = sample(swing(period, phase=period), SECONDS, 1)
    n = series[2]
    for count in (1, 2, 5, 6, 8, 11, 14, 20, 27, 40, 60, 100, 180, n - 12):
        places = set(range(0, n - count, 7)) | {0, 1, 2, 3} | {n - count - k for k in range(4)}
        for first in places:
            value, _ = functions.periode(*without(series, first, count))
            assert value is None or value == pytest.approx(1000 * period, rel=0.03)


def test_a_single_measure_after_a_long_hole_does_not_change_the_period(functions) -> None:
    """The mass is seen for 5 s, lost for 0.8 s, then seen once."""
    times, distances, n = sample(swing(0.5), 5)
    times.append(times[-1] + 800)
    distances.append(400)
    value, _ = functions.periode(times, distances, n + 1)
    assert value == pytest.approx(500, rel=0.01)


def test_random_holes_never_stop_the_program(functions) -> None:
    rng = random.Random(4)
    for seed in range(1500):
        period = rng.uniform(0.3, 2)
        series = sample(
            swing(period, phase=rng.random() * 7),
            rng.uniform(1, 10),
            rng.choice((0, 2, 5)),
            seed=seed,
        )
        for _ in range(rng.randrange(1, 9)):
            if series[2] > 40:
                series = without(series, rng.randrange(series[2]), rng.randrange(1, 30))
        value, _ = functions.periode(*series)
        assert value is None or value > 0


def test_an_empty_moment_has_no_mean(functions) -> None:
    times, distances, n = sample(swing(0.5), 2)
    assert functions.moyenne(times, distances, n, 5000, 6000) is None
    assert functions.palier(times, distances, n, 1500, 2000) is None
    assert functions.palier(times, distances, n, 5000, 500) is None


def test_any_values_never_stop_the_program(functions) -> None:
    rng = random.Random(5)
    for _ in range(1500):
        n = rng.randrange(1, 60)
        times = array('i', [0] * n)
        for i in range(1, n):
            times[i] = times[i - 1] + rng.choice((1, 38, 38, 38, 38, 300, 3000))
        distances = array('i', [rng.choice((1, 200, 400, 1300)) for _ in range(n)])
        functions.periode(times, distances, n)


def test_the_number_of_periods_is_the_one_seen(functions) -> None:
    value, count = functions.periode(*sample(swing(0.8, phase=0.5), SECONDS))
    assert count in (11, 12)
    assert value == pytest.approx(800, rel=0.003)


def test_noise_alone_is_no_oscillation(functions) -> None:
    for seed in range(200):
        assert functions.periode(*sample(lambda ms: 400, SECONDS, 5, seed=seed)) == (None, 0)


def test_a_strong_noise_alone_rarely_looks_like_an_oscillation(functions) -> None:
    found = [functions.periode(*sample(lambda ms: 400, SECONDS, 8, seed=k)) for k in range(300)]
    assert sum(value is not None for value, _ in found) <= 6


def test_two_periods_are_not_enough(functions) -> None:
    assert functions.periode(*sample(swing(4), SECONDS)) == (None, 0)
    assert functions.periode(*sample(swing(0.8), 2)) == (None, 0)


def test_a_mass_that_drifts_away_is_no_oscillation(functions) -> None:
    assert functions.periode(*sample(lambda ms: 300 + ms / 10, SECONDS, 2)) == (None, 0)


def test_a_passage_missed_in_a_hole_is_not_counted_as_a_period(functions) -> None:
    """The mass is not seen for 0.5 s: the periods on one side of the hole are used."""
    for period in (0.3, 0.4, 0.45, 0.7, 1):
        for seed in range(200):
            motion = swing(period, phase=seed * 2.4)
            value, _ = functions.periode(*sample(motion, SECONDS, 1, hole=(3000, 3500), seed=seed))
            assert value == pytest.approx(1000 * period, rel=0.02)


def test_a_swing_hidden_by_wrong_measures_is_not_counted_as_a_period(functions) -> None:
    """One swing below the mean is cut: its two periods would count for one."""
    times, distances, n = sample(swing(1), SECONDS)
    for i in range(n):
        if 4000 < times[i] < 5000:
            distances[i] = max(distances[i], 400)
    value, count = functions.periode(times, distances, n)
    assert value == pytest.approx(1000, rel=0.02)
    assert count <= 4


def test_mostly_hidden_swings_do_not_double_the_period(functions) -> None:
    """One swing out of two is cut, then two follow each other: the first ones are not periods."""
    times, distances, n = sample(swing(0.8), 9.6)
    for i in range(n):
        if times[i] // 800 % 2 and times[i] < 7200:
            distances[i] = max(distances[i], 400)
    assert functions.periode(times, distances, n) == (None, 0)


def test_isolated_wrong_measures_do_not_change_the_period(functions) -> None:
    times, distances, n = sample(swing(0.8), SECONDS, 1)
    for i in (0, 30, 77, 140):
        distances[i] = 1200
    value, count = functions.periode(times, distances, n)
    assert value == pytest.approx(800, rel=0.005)
    assert count >= 8


@pytest.mark.parametrize('n', [10, 11, 12])
def test_the_shortest_series_can_be_analysed(functions, n) -> None:
    times, distances, _ = sample(swing(0.3), 1)
    assert functions.periode(times, distances, n) == (None, 0)


def test_a_series_gives_the_period_and_the_file(run) -> None:
    world = run(World(spring))
    assert world.pages[-1][0] == 'Ressort'
    assert float(world.pages[-1][1].split()[0]) == pytest.approx(0.8, abs=0.004)
    assert world.pages[-1][2] in ('11 périodes', '12 périodes')
    assert world.pages[-1][3:] == [START]
    assert world.data.startswith(HEADER.encode() + b'\n0;')
    assert 255 <= len(world.rows()) <= 264


def test_the_mass_pulled_after_a_gives_the_right_period_on_the_screen(run) -> None:
    world = run(World(lambda ms: round(pulled(1.5, 400, rest=1400)(ms))))
    assert float(world.pages[-1][1].split()[0]) == pytest.approx(1.5, rel=0.01)


def test_a_still_mass_is_told_and_the_points_are_kept(run) -> None:
    world = run(World(lambda ms: 400))
    assert world.pages[-1] == ['Ressort', '--', 'Pas assez', "d'oscillations", START]
    assert len(world.rows()) >= 255


def test_a_mass_lost_on_the_way_is_told_when_too_few_periods_are_left(run) -> None:
    world = run(World(lambda ms: -1 if ms > 3000 else spring(ms)))
    assert world.pages[-1][1:3] == ['--', 'Masse perdue']
    assert 40 < len(world.rows()) < 60


def test_a_mass_lost_for_a_moment_still_gives_the_period(run) -> None:
    world = run(World(lambda ms: -1 if 3000 < ms < 3500 else spring(ms)))
    assert float(world.pages[-1][1].split()[0]) == pytest.approx(0.8, abs=0.008)


def test_nothing_is_measured_before_a(run) -> None:
    world = run(World(spring, events=()))
    assert world.reads == []
    assert world.fast_calls == 1
    assert world.pages[-1] == ['Ressort', '--', START]


def test_the_measure_that_waited_in_the_chip_is_thrown_away(run) -> None:
    world = run(World(spring, events=(5000,)))
    taken, read = world.reads[0]
    assert read > taken  # an old one, on purpose
    assert all(read == taken for taken, read in world.reads[1:])
    assert len(world.rows()) == len(world.reads) - 2  # and the one after the end


def test_the_times_come_from_the_clock_and_start_at_0(run) -> None:
    world = World(spring)

    def slow(ms):
        if len(world.reads) == 20:
            world.now += 100  # one slow read
        return spring(ms)

    world.position = slow
    run(world)
    times = [row[0] for row in world.rows()]
    assert times[0] == 0
    steps = [b - a for a, b in zip(times, times[1:])]
    assert max(steps) >= 100 and sorted(steps)[len(steps) // 2] == PERIOD_MS
    assert (SECONDS - 1) * 1000 < times[-1] < SECONDS * 1000


def test_no_page_and_no_write_during_the_measure(run) -> None:
    world = run(World(spring))
    gaps = [b[1] - a[1] for a, b in zip(world.reads[1:], world.reads[2:])]
    assert set(gaps) == {PERIOD_MS}
    assert ['Ressort', '...', 'Mesure', 'A : arrêter'] in world.pages


def test_a_stops_the_measure_and_keeps_what_was_measured(run) -> None:
    world = run(World(spring, events=(1000, 5000)))
    times = [row[0] for row in world.rows()]
    assert 3500 < times[-1] < 4000
    assert world.pages[-1][1] != '--'


def test_a_press_during_the_writing_does_not_start_another_series(run) -> None:
    world = run(World(spring, events=(1000, SECONDS * 1000 + 2500)))
    assert [row[0] for row in world.rows()].count(0) == 1
    assert world.pages[-1][1] != '--'


def test_a_series_stopped_at_once_is_not_written(run) -> None:
    world = run(World(spring, events=(1000, 1200)))
    assert world.rows() == []
    assert world.pages[-1] == ['Ressort', '--', 'Série courte', START]


def test_lost_measures_give_no_point_and_are_counted_when_many(run) -> None:
    def some(ms):
        return -1 if ms // PERIOD_MS % 5 == 0 else spring(ms)

    world = run(World(some))
    assert all(mm > 0 for _, mm in world.rows())
    lost = sum(some(taken) < 0 for taken, _ in world.reads[1:])
    assert world.pages[-1][3] in (f'{lost} perdues', f'{lost - 1} perdues')


def test_a_few_lost_measures_are_not_told(run) -> None:
    world = run(World(lambda ms: -1 if ms // PERIOD_MS % 20 == 0 else spring(ms)))
    assert not any('perdues' in line for page in world.pages for line in page)


def test_nothing_in_sight_is_told_and_not_written(run) -> None:
    world = run(World(lambda ms: -1 if ms < 30000 else spring(ms), events=(1000, 31000)))
    assert any(page[1:3] == ['--', 'Masse perdue'] for page in world.pages)
    assert [row[0] for row in world.rows()].count(0) == 1  # the second series only
    assert world.pages[-1][1] != '--'


def test_without_sensor_nothing_is_measured_and_a_tries_again(run) -> None:
    world = World(spring, events=(1000, 3000))
    world.fast = False
    run(world)
    assert world.reads == [] and world.rows() == []
    assert world.fast_calls == 3
    assert world.pages[-1] == ['Ressort', '--', 'Pas de capteur', START]


def test_without_disk_the_result_is_shown_and_the_screen_says_it(run, capsys) -> None:
    world = World(spring, events=(3000,))
    world.disk = False
    run(world)
    assert world.data == b''
    assert world.pages[-1][1] != '--'
    assert world.pages[-1][3] == 'sans fichier'
    assert len(capsys.readouterr().out.split('\n')) > SECONDS * 25


def test_a_refused_write_is_told_and_the_next_series_tries_again(run) -> None:
    world = World(spring, events=(1000, 31000))
    world.fail_after = 3

    def position(ms):
        if ms > 31000:
            world.fail_after = None
        return spring(ms)

    world.position = position
    run(world)
    assert any(page[1] != '--' and 'incomplet' in page for page in world.pages)
    assert world.pages[-1][1] != '--' and world.pages[-1][3] == START
    assert world.rows()[-1][0] > (SECONDS - 1) * 1000


def test_a_full_file_is_told_and_the_program_goes_on(run) -> None:
    events = tuple(1000 + 30000 * k for k in range(6 + 2))
    world = run(World(spring, events=events, limit_ms=events[-1] + 29000))
    results = [page for page in world.pages if page[1].endswith(' s')]
    assert len(results) == 6 + 2
    # The number of whole series the docstring gives.
    assert [('fichier plein' in page) for page in results] == [False] * 6 + [True] * 2
    assert 15400 < len(world.data) <= 16000


def test_the_series_follow_each_other_with_the_time_back_to_0(run) -> None:
    world = run(World(spring, events=(1000, 31000)))
    times = [row[0] for row in world.rows()]
    assert times.count(0) == 2
    assert times[0] == 0


def test_the_times_are_right_when_ticks_ms_wraps(run) -> None:
    times = [row[0] for row in run(World(spring, start=TICKS_PERIOD - 3000)).rows()]
    assert times == [row[0] for row in run(World(spring)).rows()]


def results(world):
    return [page for page in world.pages if page[0] == 'Ressort' and page[1] != '...'][1:]


@pytest.mark.parametrize('mute_ms', [0, 2, 12, 50, 2100])
def test_a_sensor_that_stops_answering_is_not_a_lost_mass(run, mute_ms) -> None:
    """I2C error (at once), bus held low (50 ms) or no measure any more (2 s)."""
    world = World(spring)
    world.mute, world.mute_ms = (2500, 10**9), mute_ms
    run(world)
    assert world.pages[-1] == ['Ressort', '--', 'Pas de capteur', START]
    assert 30 < len(world.rows()) < 45  # what was measured before is kept


def test_a_sensor_that_answers_but_measures_no_more_is_not_a_lost_mass(run) -> None:
    """The driver waits 2 s for a measure, then gives up; set_fast() still works."""
    world = World(spring)
    world.mute, world.mute_ms, world.answers = (2500, 10**9), 2100, True
    run(world)
    assert world.pages[-1] == ['Ressort', '--', 'Pas de capteur', START]


def test_a_sensor_mute_from_the_start_of_a_series_is_told_at_once(run) -> None:
    world = World(spring, limit_ms=2500)
    world.mute = (1050, 10**9)
    run(world)
    assert world.pages[-1] == ['Ressort', '--', 'Pas de capteur', START]
    assert world.rows() == []


def test_the_period_found_before_the_sensor_stopped_is_shown(run) -> None:
    world = World(spring)
    world.mute = (7000, 10**9)
    run(world)
    assert float(world.pages[-1][1].split()[0]) == pytest.approx(0.8, abs=0.008)
    assert 'Pas de capteur' in world.pages[-1]


def test_the_sensor_is_set_again_after_it_stopped(run) -> None:
    world = World(spring, events=(1000, 31000))
    world.mute = (2500, 20000)
    run(world)
    first, second = results(world)[0], results(world)[-1]
    assert first[1:3] == ['--', 'Pas de capteur']
    assert float(second[1].split()[0]) == pytest.approx(0.8, abs=0.004)
    assert second[3] == START
    assert world.fast_calls == 3  # at start-up, at the end of the first series, before the second


def test_a_short_silence_of_the_sensor_does_not_end_the_series(run) -> None:
    """150 ms: fewer lost measures than the sensor would have made, and the period is right."""
    world = World(spring)
    world.mute = (4000, 4150)
    run(world)
    assert float(world.pages[-1][1].split()[0]) == pytest.approx(0.8, abs=0.008)
    assert world.rows()[-1][0] > (SECONDS - 1) * 1000
    assert not any('capteur' in line or 'perdues' in line for line in world.pages[-1])


def test_a_target_out_of_reach_is_not_a_missing_sensor(run) -> None:
    world = run(World(lambda ms: -1 if ms > 3000 else spring(ms)))
    assert world.pages[-1][1:3] == ['--', 'Masse perdue']
    lost = int(next(line for line in world.pages[-1] if 'perdues' in line).split()[0])
    assert 190 < lost < 215  # one every 38 ms for 8 s


def test_many_short_silences_count_no_more_than_the_sensor_would_measure(run) -> None:
    world = World(spring)

    class Often:
        """150 ms of silence every 400 ms."""

        def __getitem__(self, i):
            start = world.now - world.now % 400
            return (start, start + 150)[i] if world.now > 1500 else 0

    world.mute = Often()
    run(world)
    lost = [int(line.split()[0]) for line in world.pages[-1] if 'perdues' in line]
    assert lost and lost[0] + len(world.rows()) <= SECONDS * 1000 / PERIOD_MS + 25


def test_the_program_fits_the_try_button_of_the_wiki() -> None:
    """main.py and releve.py share 24 576 bytes, in blocks of 512 bytes."""
    assert (FOLDER / 'main.py').stat().st_size <= 12288
    blocks = [-(-(FOLDER / name).stat().st_size // 512) for name in ('main.py', 'releve.py')]
    assert sum(blocks) * 512 <= 24576
