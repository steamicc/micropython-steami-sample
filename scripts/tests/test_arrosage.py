# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/arrosage/main.py: virtual clock, fake board, soil, pump and Jacdac modules."""

from __future__ import annotations

import math
import random
import re
import runpy
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'arrosage'
HEADER = 'temps_s;humidite_sol_pct;pompe;doses'
TICKS_PERIOD = 1 << 30  # ticks_ms() of MicroPython wraps there
NAN = float('nan')
RELAY_CLASS = 0x183FE656
GONE_MS = 2000  # the real library still believes in an unplugged module for that long
HOUR = 3600 * 1000

MAX_LINE = 14  # characters per title or subtitle line: whole on 240 px and 128 px
LONG_OK = ('A : sans fichier',)  # question pages of releve.py: whole on 240 px only
MAX_BYTES = 16000  # the real limit of releve.py
MAX_RAM = 24576  # the RAM disk where the wiki copies the program, by blocks of 512 bytes


def check_width(kind, text):
    assert len(str(text)) <= MAX_LINE or text in LONG_OK, (
        f'{kind} too long for the screen: {text!r}'
    )


class Stop(Exception):
    """Ends the simulated program."""


class World:
    def __init__(self, events=((1000, 'A'),), limit_ms=60000, start=0, soil=50.0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        self.events = sorted(events)  # (ms, button)
        self.limit_ms = limit_ms
        self.end = Stop  # what is raised at limit_ms
        self.soil = soil  # moisture, percent
        self.gain = 0.0  # points for each second of pump
        self.drying = 0.0  # points lost each hour
        self.forced = lambda now: None  # a reading in place of the soil
        self.absent = {}  # 'sensor' or 'relay' -> [(from, to)]
        self.deaf = []  # (from, to): the relay is there but hears nothing
        self.closed = (
            False  # the contact, so the pump; unplugged from the board, it stays as it is
        )
        self.runs = []  # [from, to] of the pump
        self.pages = []  # (time, texts)
        self.last_page = None  # the one drawn on the way out, with Ctrl-C disabled
        self.lines = []
        self.writes = []  # (time, line, contact closed)
        self.disk = True
        self.fails = []  # (from, to): the writes are refused
        self.write_ms = 0
        self.show_ms = 0
        self.asleep = 0  # longest time without a read of A
        self.ctrl_c = True  # False while Ctrl-C is disabled
        self.breaks = []  # times of Ctrl-C
        self.break_at_disable = 0  # Ctrl-C pressed just before it is disabled: how many times
        self.bus_errors = []  # (from, how many): reading a register raises OSError
        self.old_library = False  # the library without MoistureSensor
        self.first_order = None  # the first order to the relay, and what was done before it

    def there(self, name):
        return not any(a <= self.now < b for a, b in self.absent.get(name, ()))

    def known(self, name):
        spans = self.absent.get(name, ())
        return not any((a + GONE_MS if a else 0) <= self.now < b for a, b in spans)

    def advance(self, ms):
        """The time goes on, by steps: the pump wets the soil, the sun dries it."""
        end = self.now + int(ms)
        while self.now < end:
            fine = self.closed or self.breaks
            self.now += 1 if fine else min(end - self.now, 1000 - self.now % 1000)
            if self.closed:
                self.soil += self.gain / 1000
            if self.now % 1000 == 0:
                self.soil = min(100, max(0, self.soil - self.drying / 3600))
        if self.ctrl_c and self.breaks and self.now >= self.breaks[0]:
            self.breaks.pop(0)
            raise KeyboardInterrupt
        if self.now > self.limit_ms:
            self.limit_ms = math.inf
            raise self.end

    def contact(self, closed):
        if closed and not self.closed:
            self.runs.append([self.now, None])
        if self.closed and not closed:
            self.runs[-1][1] = self.now
        self.closed = closed

    def order(self, closed):
        """An order to the relay; False without an answer."""
        if self.first_order is None:
            self.first_order = (closed, len(self.pages), 'releve' in sys.modules)
        if not self.there('relay') or any(a <= self.now < b for a, b in self.deaf):
            self.advance(90)
            return False
        self.contact(closed)
        return True

    def data(self):
        return ''.join(line + '\n' for line in self.lines)

    def rows(self):
        return [line.split(';') for line in self.data().split('\n')[1:] if line]

    def page_at(self, ms):
        return [texts for at, texts in self.pages if at <= ms][-1]


def fake_jacdac(world):
    class MoistureSensor:
        def moisture(self):
            if not world.there('sensor'):
                return NAN
            forced = world.forced(world.now)
            return world.soil if forced is None else forced

    class Relay:
        def is_connected(self):
            return world.known('relay')

        def device_id(self):
            return '5e' if self.is_connected() else None

        def on(self):  # like the real one: tells nothing about the answer
            if self.is_connected():
                world.order(True)

        def off(self):
            if self.is_connected():
                world.order(False)

    sensor = types.SimpleNamespace(id=b'\xaa', services=(0x1D4AA3B3,))
    relay = types.SimpleNamespace(id=b'\x5e', services=(RELAY_CLASS,))
    relay.index_of = lambda service: relay.services.index(service) + 1

    class Bus:
        def devices(self):
            return [relay, sensor] if world.known('relay') else [sensor]

        def get(self, module, index, register):
            assert (module, index, register) == (relay, 1, 0x01)
            if world.bus_errors and world.now >= world.bus_errors[0]:
                if world.bus_errors[1]:
                    world.bus_errors[1] -= 1
                    raise OSError
            if not world.there('relay') or any(a <= world.now < b for a, b in world.deaf):
                world.advance(30)
                return None
            return b'\x01' if world.closed else b'\x00'

    module = types.ModuleType('jacdac')
    if not world.old_library:
        module.MoistureSensor = MoistureSensor
    module.Relay = Relay
    module.get_bus = Bus
    return module


@pytest.fixture
def run(monkeypatch):
    def go(world, settings=()):
        clock = types.ModuleType('time')

        def ticks_diff(a, b):
            half = TICKS_PERIOD // 2
            return (a - b + half) % TICKS_PERIOD - half

        clock.sleep_ms = world.advance
        clock.ticks_ms = lambda: (world.start + world.now) % TICKS_PERIOD
        clock.ticks_diff = ticks_diff

        class Buttons:
            """One queue of presses, latched until they are read, as on the board."""

            read_at = None

            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                assert name in ('A', 'B', 'UP', 'DOWN', 'LEFT', 'RIGHT')
                if name == 'A':
                    if self.read_at is not None:
                        world.asleep = max(world.asleep, world.now - self.read_at)
                    self.read_at = world.now
                due = [e for e in world.events if e[0] <= world.now and e[1] == name]
                world.events = [e for e in world.events if e not in due]
                return bool(due)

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
                for t in texts:
                    check_width('subtitle', t)
                self.cur.extend(texts)

            def show(self):
                if world.ctrl_c:
                    world.pages.append((world.now, self.cur))
                else:
                    world.last_page = self.cur
                world.advance(world.show_ms)

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('ARROSE', 'CSV')
                return world.disk

            def write_line(self, text):
                closed = world.closed
                at = world.now
                world.advance(world.write_ms)
                if any(a <= world.now < b for a, b in world.fails):
                    return False
                world.lines.append(text)
                world.writes.append((at, text, closed))
                return True

            def clear(self):
                world.lines.clear()
                return True

        def read_sector(n):
            return world.data().encode()[n * 256 : (n + 1) * 256].ljust(256, b'\xff')

        steami = types.ModuleType('steami')
        steami.Buttons = Buttons
        steami.Screen = Screen
        steami.UsbFile = UsbFile
        flash = types.SimpleNamespace(read_sector=read_sector)
        steami.Steami = types.SimpleNamespace(daplink_flash=lambda: flash if world.disk else None)
        micropython = types.ModuleType('micropython')

        def kbd_intr(char):
            assert char in (-1, 3)
            if char == -1 and world.break_at_disable:
                world.break_at_disable -= 1
                raise KeyboardInterrupt
            world.ctrl_c = char == 3

        micropython.kbd_intr = kbd_intr
        for name, module in (
            ('time', clock),
            ('steami', steami),
            ('micropython', micropython),
            ('jacdac', fake_jacdac(world)),
        ):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        with pytest.raises((Stop, KeyboardInterrupt, OSError, ImportError)) as caught:
            if settings:
                source = (FOLDER / 'main.py').read_text(encoding='utf-8')
                for name, value in dict(settings).items():
                    source, n = re.subn(rf'(?m)^{name} = \d+', f'{name} = {value}', source)
                    assert n == 1
                exec(compile(source, 'main.py', 'exec'), {'__name__': '__main__'})
            else:
                runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        world.raised = caught.type
        assert caught.type in (world.end, KeyboardInterrupt), caught.value
        return world

    return go


def constant(name):
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    return int(re.search(rf'^{name} = (\d+)', source, re.M).group(1))


LOW = constant('SEUIL_BAS') if (FOLDER / 'main.py').exists() else 0
HIGH = LOW + constant('ECART') if LOW else 0
DOSE_MS = constant('DOSE_S') * 1000 if LOW else 0
WAIT_MS = constant('ATTENTE_S') * 1000 if LOW else 0
USELESS = constant('DOSES_SANS_EFFET') if LOW else 0
PER_DAY = constant('DOSES_PAR_JOUR') if LOW else 0
CONFIRM = constant('CONFIRMATIONS') if LOW else 0
RISE = constant('REMONTEE') if LOW else 0
CYCLE_MS = DOSE_MS + WAIT_MS + 2000 * (CONFIRM + 1)  # from a dose to the next one
LONGEST_DOSE_MS = 10000  # whatever the settings say
SLOW = {'PERIODE_S': 3600, 'PAUSE_MS': 500, 'MESURE_MS': 10000}  # for the runs of many hours
MARGIN_MS = 60  # the pump may stop that long after the end of a dose


def dry(**options):
    """A dry soil, and a pump that wets it well."""
    world = World(**{'soil': LOW - 5.0, 'limit_ms': 60000, **options})
    world.gain = 2.0
    return world


def durations(world):
    return [b - a for a, b in world.runs]


# --- before the start


def test_nothing_is_watered_and_nothing_is_written_before_a(run):
    world = run(dry(events=(), limit_ms=10 * 60000))
    assert world.runs == []
    assert world.lines == [HEADER]
    assert world.pages[-1][1] == [
        'Arrosage',
        f'{LOW - 5:.1f} %',
        f'{LOW} à {HIGH} %',
        'A : démarrer',
    ]


def test_a_relay_left_closed_is_opened_before_the_screen_asks_anything(run):
    """After a crash during a dose; the file of another program makes releve.py wait."""
    world = dry(events=())
    world.contact(True)
    world.lines = ['autre;fichier']
    run(world)
    assert world.first_order == (False, 0, False)  # before the slow import too
    assert world.runs == [[0, 0]]


def test_the_presses_of_the_start_do_not_count(run):
    world = run(dry(events=[(0, 'A'), (0, 'UP')], limit_ms=60000))
    assert world.runs == []
    assert f'{LOW} à {HIGH} %' in world.pages[-1][1]


def test_the_pad_moves_the_thresholds_while_stopped(run):
    events = [(1000, 'UP'), (2000, 'RIGHT'), (3000, 'DOWN'), (4000, 'DOWN'), (5000, 'LEFT')]
    world = run(World(events=events, limit_ms=6000))
    for at, low in ((1500, 1), (2500, 6), (3500, 5), (4500, 4), (5500, -1)):
        assert world.page_at(at)[2] == f'{LOW + low} à {HIGH + low} %'


def test_the_thresholds_stay_on_the_scale(run):
    up = run(World(events=[(1000 + 100 * i, 'RIGHT') for i in range(40)], limit_ms=6000))
    assert up.pages[-1][1][2].endswith('à 100 %')
    down = run(World(events=[(1000 + 100 * i, 'LEFT') for i in range(40)], limit_ms=6000))
    assert down.pages[-1][1][2].startswith('1 à ')


def test_the_chosen_threshold_is_the_one_used_and_the_pad_does_nothing_while_running(run):
    world = World(events=[(1000, 'RIGHT'), (2000, 'A')], soil=LOW + 3.0, limit_ms=30000)
    assert len(run(world).runs) == 1
    events = [(1000, 'A'), (2000, 'RIGHT'), (20000, 'A')]
    world = run(World(events=events, soil=LOW + 3.0, limit_ms=30000))
    assert world.runs == []
    assert f'{LOW} à {HIGH} %' in world.pages[-1][1]


@pytest.mark.parametrize(
    'settings, thresholds',
    [
        ({'ECART': 95}, '5 à 100 %'),
        ({'ECART': 100}, '1 à 100 %'),
        ({'ECART': 0}, f'{LOW} à {LOW + 1} %'),
        ({'SEUIL_BAS': 0}, f'1 à {HIGH - LOW + 1} %'),
        ({'SEUIL_BAS': 90}, f'{100 - HIGH + LOW} à 100 %'),
    ],
)
def test_wrong_thresholds_in_the_program_are_brought_back_on_the_scale(run, settings, thresholds):
    world = run(World(events=(), limit_ms=2000), settings)
    assert world.pages[0][1][2] == thresholds
    world = run(World(events=[(1000, 'DOWN'), (1500, 'UP')], limit_ms=3000), settings)
    low, high = re.findall(r'\d+', world.pages[-1][1][2])
    assert 1 <= int(low) < int(high) <= 100


# --- the control


def test_a_moist_soil_gets_no_water(run):
    world = run(World(soil=LOW + 0.5, limit_ms=10 * 60000))
    assert world.runs == []
    assert {row[2] for row in world.rows()} == {'0'}


def test_a_dry_soil_gets_one_dose_then_the_water_has_time_to_spread(run):
    world = run(dry(limit_ms=1000 + WAIT_MS))
    assert len(world.runs) == 1
    assert DOSE_MS <= durations(world)[0] <= DOSE_MS + MARGIN_MS


def test_the_watering_goes_on_to_the_high_threshold_then_waits_for_the_low_one(run):
    world = dry(limit_ms=6 * HOUR)
    world.drying = 10.0
    run(world)
    cycles = [[]]
    for a, b in world.runs:
        if cycles[-1] and a - cycles[-1][-1][1] > 3 * WAIT_MS:
            cycles.append([])
        cycles[-1].append((a, b))
    assert len(cycles) >= 2
    assert len(cycles[0]) >= 3
    starts = [b[0] - a[1] for a, b in zip(cycles[0], cycles[0][1:])]
    assert all(gap >= WAIT_MS for gap in starts)
    values = [float(row[1]) for row in world.rows()]
    assert HIGH <= max(values) <= HIGH + 2.0 * DOSE_MS / 1000 + 1
    # Between the two thresholds, the second cycle waits for the low one.
    minute = cycles[1][0][0] // 1000 - 1
    before = [float(r[1]) for r in world.rows() if int(r[0]) <= minute][-1]
    assert before < LOW + 1


def test_a_short_dry_reading_gives_no_water(run):
    world = World(limit_ms=60000)
    world.forced = lambda now: 0.0 if 10000 <= now < 10000 + 2000 * (CONFIRM - 1) else None
    assert run(world).runs == []


def test_alternating_readings_around_the_threshold_give_no_water(run):
    world = World(limit_ms=5 * 60000)
    world.forced = lambda now: LOW - 1.0 if now // 6000 % 2 else LOW + 1.0
    assert run(world).runs == []


# --- the safety: the pump always stops


@pytest.mark.parametrize('write_ms', [150, 20000])
@pytest.mark.parametrize('show_ms', [0, 3000])
def test_a_dose_keeps_its_duration_when_the_writes_and_the_screen_are_slow(run, write_ms, show_ms):
    world = dry(events=[(30000, 'A')], limit_ms=100000 + 2 * CYCLE_MS)
    world.write_ms, world.show_ms = write_ms, show_ms
    run(world)
    assert len(world.runs) >= 2
    assert max(durations(world)) <= DOSE_MS + MARGIN_MS
    assert not any(closed for _, _, closed in world.writes)


def test_a_dose_never_lasts_more_than_the_maximum_even_with_a_wrong_setting(run):
    world = run(dry(limit_ms=60000), {'DOSE_S': 3000})
    assert max(durations(world)) <= LONGEST_DOSE_MS + MARGIN_MS


def test_a_stops_the_pump_at_once_and_the_program_is_paused(run):
    first = run(dry()).runs[0][0]
    world = run(dry(events=[(1000, 'A'), (first + 500, 'A')], limit_ms=10 * 60000))
    assert len(world.runs) == 1
    assert durations(world)[0] <= 500 + MARGIN_MS
    assert world.pages[-1][1][-1] == 'A : démarrer'
    assert [row[2] for row in world.rows()][-2:] == ['1', '0']


def test_a_pressed_while_the_page_before_a_dose_is_drawn_cancels_it(run):
    """Nothing flowed: nothing is written, and the dose is not counted."""
    world = dry()
    world.show_ms = 1000
    first = run(world).runs[0][0]
    world = dry(events=[(1000, 'A'), (first - 500, 'A'), (40000, 'A')], limit_ms=70000)
    world.show_ms = 1000
    run(world)
    assert len(world.runs) == 1  # the one after the second start
    assert world.runs[0][0] > 40000
    assert [row[3] for row in world.rows() if row[2] == '1'] == ['1']
    assert world.rows()[-1][3] == '1'


def test_pausing_and_starting_again_does_not_skip_the_wait(run):
    first = run(dry()).runs[0][0]
    events = [(1000, 'A'), (first + 6000, 'A'), (first + 8000, 'A')]
    world = run(dry(events=events, limit_ms=first + WAIT_MS))
    assert len(world.runs) == 1


@pytest.mark.parametrize('error', [KeyboardInterrupt, OSError])
@pytest.mark.parametrize('after', [20, 1000])
def test_the_relay_is_opened_on_ctrl_c_and_on_any_exception(run, error, after):
    first = run(dry()).runs[0][0]
    world = dry(limit_ms=first + after)
    world.end = error
    run(world)
    assert world.raised is error
    assert not world.closed
    assert world.runs[0][1] - first <= after + MARGIN_MS


def test_several_ctrl_c_do_not_leave_the_pump_on_and_ctrl_c_works_afterwards(run):
    first = run(dry()).runs[0][0]
    world = dry()
    world.breaks = [first + 500, first + 510, first + 520]
    world.deaf = [(first + 490, first + 900)]
    run(world)
    assert world.raised is KeyboardInterrupt
    assert not world.closed
    assert world.ctrl_c


@pytest.mark.parametrize('times', [1, 3])
def test_ctrl_c_pressed_again_just_before_it_is_disabled(run, times):
    first = run(dry()).runs[0][0]
    world = dry()
    world.breaks = [first + 500]
    world.break_at_disable = times
    run(world)
    assert world.raised is KeyboardInterrupt
    assert not world.closed
    assert world.ctrl_c


def test_errors_of_the_bus_leave_the_relay_open_and_ctrl_c_working(run):
    first = run(dry()).runs[0][0]
    world = dry()
    world.end = OSError
    world.bus_errors = [first + DOSE_MS, 3]
    world.deaf = [(first + 100, first + DOSE_MS + 200)]  # the first orders are lost
    run(world)
    assert world.raised is OSError
    assert not world.closed
    assert world.ctrl_c


def test_a_relay_left_closed_is_opened_even_when_the_library_is_too_old(run):
    world = dry()
    world.contact(True)
    world.old_library = True
    world.end = ImportError
    run(world)
    assert world.raised is ImportError
    assert not world.closed


def test_a_relay_left_closed_is_opened_even_with_ctrl_c_at_the_very_start(run):
    world = dry()
    world.contact(True)
    world.deaf = [(0, 50)]
    world.breaks = [30]
    run(world)
    assert world.raised is KeyboardInterrupt
    assert not world.closed


@pytest.mark.parametrize('trouble', ['deaf', 'unplugged', 'both unplugged'])
def test_a_relay_that_did_not_open_is_told_before_anything_else(run, trouble):
    """Another supply, like the Power module, may keep it closed: someone must stop the pump."""
    world = dry(events=[(10000, 'A')])
    world.write_ms = 5000
    first = run(world).runs[0][0]
    world = dry(events=[(10000, 'A')], limit_ms=first + 60000)
    gone = [(first + 1000, math.inf)]
    if trouble == 'deaf':
        world.deaf = gone
    else:
        world.absent = {'relay': gone, 'sensor': gone if trouble == 'both unplugged' else []}
    world.write_ms = 5000
    run(world)
    assert world.closed  # the program cannot do anything
    page = world.page_at(first + DOSE_MS + 3500)  # before the slow writes
    assert page[0] == 'Relais absent'
    assert page[2] == 'Pompe à couper'
    assert world.pages[-1][1][:3:2] == ['Relais absent', 'Pompe à couper']


@pytest.mark.parametrize('trouble', ['deaf', 'unplugged'])
def test_a_relay_still_closed_at_the_end_is_told(run, capsys, trouble):
    first = run(dry()).runs[0][0]
    capsys.readouterr()
    world = dry()
    gone = [(first + 100, math.inf)]
    world.deaf, world.absent = (gone, {}) if trouble == 'deaf' else ([], {'relay': gone})
    world.breaks = [first + 500]
    run(world)
    assert world.closed
    assert 'Relais non ouvert : couper la pompe' in capsys.readouterr().out.splitlines()[-1]
    assert 'Pompe à couper' in world.last_page
    assert world.ctrl_c


def test_a_relay_plugged_back_during_the_last_attempts_is_opened(run):
    first = run(dry()).runs[0][0]
    world = dry()
    world.absent = {'relay': [(first + 100, first + 3000)]}
    world.breaks = [first + 500]
    run(world)
    assert not world.closed


def test_the_last_page_does_not_say_that_the_pump_runs(run, capsys):
    first = run(dry()).runs[0][0]
    capsys.readouterr()
    world = dry()
    world.breaks = [first + 500]
    run(world)
    assert not world.closed
    assert world.last_page == ['Arrêt', '--', 'Relais ouvert']
    assert 'couper la pompe' not in capsys.readouterr().out


@pytest.mark.parametrize('trouble', ['deaf', 'unplugged'])
def test_the_file_never_tells_a_stopped_pump_without_an_answer_of_the_relay(run, trouble):
    first = run(dry()).runs[0][0]
    world = dry(limit_ms=first + 10 * 60000)
    gone = [(first + 100, first + 5 * 60000)]
    world.deaf, world.absent = (gone, {}) if trouble == 'deaf' else ([], {'relay': gone})
    run(world)
    zeros = [closed for _, line, closed in world.writes if line.split(';')[2] == '0']
    assert zeros and not any(zeros)
    assert len([1 for row in world.rows() if row[2] == '']) >= 4
    assert world.rows()[-1][2] == '0'  # opened again


def test_a_lost_order_to_open_is_sent_again_before_anything_else(run):
    world = dry(events=[(10000, 'A')])
    world.write_ms = 5000
    first = run(world).runs[0][0]
    end = first + DOSE_MS
    world = dry(events=[(10000, 'A')])
    world.write_ms = 5000
    world.deaf = [(first + 100, end + 1000)]
    run(world)
    assert world.runs[0][1] <= end + 1000 + 200
    assert not any(closed for _, _, closed in world.writes)


def test_a_relay_deaf_for_long_is_told_and_opened_as_soon_as_it_hears(run):
    first = run(dry()).runs[0][0]
    world = dry(limit_ms=90000)
    world.deaf = [(first + 100, first + 40000)]
    run(world)
    assert 'Pompe à couper' in world.page_at(first + 30000)
    assert world.runs[0][1] <= first + 40000 + 2500
    assert len(world.runs) == 1


# --- missing modules


def test_no_water_without_the_sensor(run):
    world = dry(limit_ms=5 * 60000)
    world.absent = {'sensor': [(0, math.inf)]}
    run(world)
    assert world.runs == []
    assert world.pages[-1][1][1:3] == ['--', 'Capteur absent']
    assert {row[1] for row in world.rows()} == {''}  # an empty cell, never nan
    assert 'nan' not in world.data()


def test_a_sensor_that_comes_back_is_confirmed_again(run):
    world = dry(limit_ms=40000)
    world.absent = {'sensor': [(3000, 20000)]}
    run(world)
    assert len(world.runs) == 1
    assert world.runs[0][0] >= 20000 + 2000 * (CONFIRM - 1)


def test_no_water_and_no_dose_counted_without_the_relay(run):
    world = dry(limit_ms=60000)
    world.absent = {'relay': [(0, 30000)]}
    run(world)
    assert 'Relais absent' in world.page_at(25000)
    assert len(world.runs) == 1
    assert world.runs[0][0] >= 30000
    assert world.rows()[-1][3] == '1'


def test_a_relay_unplugged_during_a_dose_gets_no_dose_until_it_is_back(run):
    first = run(dry()).runs[0][0]
    world = dry(limit_ms=first + 2 * WAIT_MS, soil=0.0)
    world.gain = 0.01
    back = first + 1.5 * WAIT_MS
    world.absent = {'relay': [(first + 1000, back)]}
    run(world)
    assert len(world.runs) == 2
    assert world.runs[0][1] <= back + 2500  # opened as soon as it is back
    assert world.runs[1][0] > back


# --- the number of doses


def test_doses_without_effect_stop_the_watering_and_are_told(run):
    world = dry(limit_ms=2 * HOUR)
    world.gain = 0.0
    run(world)
    assert len(world.runs) == USELESS
    assert world.pages[-1][1][0] == 'Arrêt'
    assert "Vérifier l'eau" in world.pages[-1][1]
    assert world.pages[-1][1][-1] == 'A : reprendre'
    assert int(world.rows()[-1][0]) > 7000  # the measures go on


def test_a_after_the_alarm_starts_the_watering_again(run):
    at = (USELESS + 1) * CYCLE_MS
    world = dry(events=[(1000, 'A'), (at, 'A')], limit_ms=2 * at)
    world.gain = 0.0
    assert len(run(world).runs) == 2 * USELESS


@pytest.mark.parametrize('noise', [0.5, 1.0])
def test_an_empty_tank_is_seen_through_the_noise_of_the_sensor(run, noise):
    for seed in range(12):
        draw = random.Random(seed)
        world = dry(limit_ms=6 * HOUR)
        world.forced = lambda now: draw.gauss(LOW - 5.0, noise)
        run(world, SLOW)
        assert len(world.runs) <= USELESS + 1, seed
        assert "Vérifier l'eau" in world.pages[-1][1]


def test_wild_readings_before_a_dose_do_not_hide_an_empty_tank(run):
    world = dry(limit_ms=2 * HOUR)
    readings = []

    def reading(now):  # one reading in three is much too low, before one dose in two
        readings.append(now)
        wild = len(world.runs) % 2 == 0 and len(readings) % 3 == 0
        return LOW - 5.0 - (9 if wild else 0)

    world.forced = reading
    assert len(run(world).runs) == USELESS


def test_the_alarm_stays_until_a_whatever_the_sensor_reads(run):
    """The probe put back in a wet soil does not fill the tank."""
    world = dry(limit_ms=2 * HOUR)
    world.forced = lambda now: HIGH + 5.0 if HOUR < now < 1.2 * HOUR else LOW - 5.0
    run(world)
    assert len(world.runs) == USELESS
    assert "Vérifier l'eau" in world.pages[-1][1]


def test_a_slow_rise_is_not_an_empty_tank(run):
    world = dry(limit_ms=(USELESS + 3) * CYCLE_MS)
    world.gain = 0.4 * RISE / (DOSE_MS / 1000)  # less than the expected rise for each dose
    run(world)
    assert len(world.runs) > USELESS
    assert not any(texts[0] == 'Arrêt' for _, texts in world.pages)


def test_only_doses_without_effect_in_a_row_stop_the_watering(run):
    world = dry(limit_ms=(2 * USELESS + 2) * CYCLE_MS)
    # The reading rises after one dose out of USELESS only.
    world.forced = lambda now: LOW - 10.0 + RISE * ((len(world.runs) + 1) // USELESS)
    run(world)
    assert len(world.runs) > 2 * USELESS
    assert not any(texts[0] == 'Arrêt' for _, texts in world.pages)


def test_a_slow_soil_is_not_drowned(run):
    """The probe feels the water late: first order, 10 minutes. A model, not a measure."""
    world = dry(limit_ms=6 * HOUR)
    felt = [world.soil, 0]

    def reading(now):
        felt[0] += (world.soil - felt[0]) * (1 - math.exp((felt[1] - now) / 600000))
        felt[1] = now
        return felt[0]

    world.forced = reading
    run(world)
    assert HIGH <= world.soil <= HIGH + 2 * world.gain * DOSE_MS / 1000


def test_a_tank_that_runs_dry_after_a_rise_stops_the_watering(run):
    world = dry(limit_ms=2 * HOUR)
    # One dose without effect, one that works, then nothing more.
    world.forced = lambda now: LOW - 5.0 + (RISE if len(world.runs) >= 2 else 0)
    run(world)
    assert len(world.runs) == 2 + USELESS
    assert "Vérifier l'eau" in world.pages[-1][1]


def test_a_soil_that_dries_during_the_doses_is_an_empty_tank(run):
    world = dry(limit_ms=2 * HOUR)
    world.gain, world.drying = 0.0, 5.0
    assert len(run(world).runs) == USELESS


def test_the_doses_of_24_hours_are_limited_then_start_again(run):
    world = dry(limit_ms=30 * HOUR)

    def reading(now):  # each dose is felt for 12 hours, never enough; the last one is not felt
        felt = len([1 for a, _ in world.runs if now - a < 12 * HOUR])
        return 1.0 + RISE * min(felt, PER_DAY - 1)

    assert reading(0) + RISE * PER_DAY < HIGH
    world.forced = reading
    run(world, SLOW)
    starts = [a for a, _ in world.runs]
    assert len(starts) == 2 * PER_DAY  # the soil dried since: not taken for an empty tank
    for i, a in enumerate(starts):
        assert len([b for b in starts[i:] if b - a < 24 * HOUR]) <= PER_DAY
    assert 'Limite 24 h' in world.page_at(12 * HOUR)


def test_a_does_not_reset_the_limit_of_24_hours(run):
    events = [(1000 + i * 1200000, 'A') for i in range(70)]
    world = dry(events=events, limit_ms=23 * HOUR)
    world.gain = 0.0
    run(world, SLOW)
    assert len(world.runs) == PER_DAY


# --- the file


def test_one_line_a_minute_and_one_at_each_change_of_the_pump(run):
    world = run(dry(limit_ms=1000 + 15 * 60000))
    assert len(world.runs) == 2
    rows = world.rows()
    assert rows[0] == ['0', f'{LOW - 5:.1f}', '0', '0']
    changes = [r for a, r in zip(rows, rows[1:]) if a[2] != r[2]]
    assert len(changes) == 2 * len(world.runs)
    assert [r[3] for r in changes] == ['1', '1', '2', '2']
    for (a, b), on, off in zip(world.runs, changes[::2], changes[1::2]):
        assert abs(int(on[0]) - (a - 1000) / 1000) <= 1.1
        assert abs(int(off[0]) - (b - 1000) / 1000) <= 1.1
    minutes = [int(r[0]) // 60 for r in rows if r not in changes]
    assert minutes == list(range(15))  # one in each minute, no drift


def test_the_time_goes_on_during_a_pause_and_nothing_is_written(run):
    world = run(World(events=[(1000, 'A'), (10000, 'A'), (200000, 'A')], limit_ms=210000))
    assert [int(r[0]) for r in world.rows()] == [0, 199]


def test_a_line_is_written_at_once_when_the_program_starts_again(run):
    world = run(World(events=[(1000, 'A'), (10000, 'A'), (20000, 'A')], limit_ms=70000))
    assert [int(r[0]) for r in world.rows()][:2] == [0, 19]


def test_without_disk_the_screen_says_it_and_the_watering_goes_on(run, capsys):
    world = dry(events=[(5000, 'A')])
    world.disk = False
    run(world)
    assert 'sans fichier' in world.pages[-1][1]
    assert len(world.runs) == 1
    assert f'\n0;{LOW - 5:.1f};0;0\n' in capsys.readouterr().out


def test_a_refused_write_is_tried_again_at_the_next_minute(run):
    world = World(limit_ms=4 * 60000)
    world.fails = [(60000, 62000)]
    run(world)
    assert 'sans fichier' in world.page_at(100000)
    assert [int(r[0]) // 60 for r in world.rows()] == [0, 2, 3]
    assert 'sans fichier' not in world.pages[-1][1]


@pytest.mark.parametrize('soil, doses', [(LOW - 5.0, 3), (LOW + 10.0, 0)])
def test_a_full_file_is_told_and_the_watering_goes_on(run, soil, doses):
    world = dry(limit_ms=HOUR, soil=soil)
    world.lines = [HEADER] + ['99999;45.2;0;12'] * 987
    assert MAX_BYTES - 200 < len(world.data()) < MAX_BYTES - 100
    run(world)
    assert len(world.data()) <= MAX_BYTES
    assert 'fichier plein' in world.pages[-1][1]
    assert world.pages[-1][1][0] == 'Arrosage'  # the page of releve.py is replaced
    assert (len(world.runs) >= doses) if doses else (world.runs == [])


def test_the_announced_duration_fits_in_one_file():
    lines = (MAX_BYTES - len(HEADER + '\n')) // len('99999;100.0;0;999\n')
    lines -= 2 * PER_DAY
    hours = lines * constant('PERIODE_S') / 3600
    assert hours >= 14
    assert '14 heures' in ' '.join((FOLDER / 'main.py').read_text(encoding='utf-8').split())


# --- the clock, the screen, the size


@pytest.mark.parametrize('before_ms', [500, 12000, 14000, 60000, 14000 + WAIT_MS])
def test_the_program_goes_on_when_ticks_ms_wraps(run, before_ms):
    expected = run(dry(limit_ms=2 * CYCLE_MS))
    world = run(dry(limit_ms=2 * CYCLE_MS, start=TICKS_PERIOD - before_ms))
    assert world.runs == expected.runs
    assert world.rows() == expected.rows()
    assert world.pages == expected.pages


def test_a_is_read_often_and_the_screen_is_not_drawn_without_a_reason(run):
    world = run(dry(limit_ms=10 * 60000))
    assert world.asleep <= 60
    assert len(world.pages) < 60


def test_the_pump_is_told_on_the_screen_during_a_dose(run):
    world = run(dry())
    assert 'Pompe : marche' in world.page_at(world.runs[0][0] + 100)
    assert 'Pompe : marche' not in world.pages[-1][1]


def test_the_program_fits_the_ram_disk_of_the_editor():
    assert (FOLDER / 'main.py').stat().st_size <= 12288
    blocks = [-(-path.stat().st_size // 512) for path in FOLDER.glob('*.py')]
    assert sum(blocks) * 512 <= MAX_RAM


def docstring():
    return ' '.join((FOLDER / 'main.py').read_text(encoding='utf-8').split('"""')[1].split())


def test_the_docstring_tells_the_dangers():
    doc = docstring()
    warning = doc[doc.index('ATTENTION') : doc.index('Eau et électricité')]
    for words in (
        'se débranche',
        'se bloque',
        'peut rester fermé',
        'réservoir dont toute l',
        'interrupteur',
    ):
        assert words in warning
    for words in (
        'au-dessus du réservoir',
        'Jamais le secteur',
        'diode',
        'valeurs de départ, non essayées',
    ):
        assert words in doc


def test_the_docstring_names_the_oldest_firmware_with_the_sensor():
    assert 'v0.89.2 ou plus récent' in docstring()
