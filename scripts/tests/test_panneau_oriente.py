# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/panneau-oriente/main.py: virtual clock, fake board and Jacdac modules."""

from __future__ import annotations

import importlib
import math
import re
import runpy
import struct
import sys
import types
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parents[2] / 'examples' / 'exao' / 'panneau-oriente'
HEADER = 'serie;mode;temps_s;angle;gauche_pct;droite_pct'
TICKS_PERIOD = 1 << 30  # ticks_ms() of MicroPython wraps there
NAN = float('nan')
G, D = 'aa', 'bb'  # ids of the two Light Sensors; at first, the smallest one is the left one
SERVO_CLASS = 0x12FC9103
GONE_MS = 2000  # the real library still believes in an unplugged module for that long
ANNOUNCE_MS = 500  # a module that answers again is no longer `mute` at its next announce

MAX_LINE = 14  # characters per title or subtitle line: whole on 240 px and 128 px (checked with
# the real steami_screen); a longer text is cut by the round screen.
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
    def __init__(self, events=(), limit_ms=60000, start=0):
        self.now = 0
        self.start = start  # value of ticks_ms() at power-up
        self.events = sorted(events)  # (ms, button)
        self.limit_ms = limit_ms
        self.lamp = lambda now: 120  # direction of the light, degrees
        self.absent = {}  # sensor id, 'servo' or 'power' -> [(from, to)]
        self.silent = []  # (from, to): the sensors are there but do not answer
        self.replaced = {}  # sensor id -> (time, new id)
        self.held = None  # angle the servo module already holds at start
        self.arm = 90  # real direction of the panel
        self.status = lambda now: 'POWERING'
        self.overloads = []  # times of the overload events
        self.angles = []  # (time, angle) sent to the servo
        self.pages = []  # (time, texts)
        self.lines = []
        self.writes = []  # times of the lines written
        self.arms = []  # real direction of the panel when each line was written
        self.disk = True
        self.fails = []  # (from, to): the writes are refused
        self.write_ms = 0
        self.asleep = 0  # longest time without a read of A
        self.searched = None  # pages drawn before the first use of the Jacdac bus

    def there(self, name):
        return not any(a <= self.now < b for a, b in self.absent.get(name, ()))

    def known(self, name):
        """What is_connected() says of the Servo and Power modules."""
        spans = self.absent.get(name, ())
        return not any((a + GONE_MS if a else 0) <= self.now < b for a, b in spans)

    def sensors(self):
        ids = []
        for name in (G, D):
            if self.there(name):
                at, new = self.replaced.get(name, (math.inf, None))
                ids.append(new if self.now >= at else name)
        return sorted(ids)

    def level(self, name):
        if any(a <= self.now < b for a, b in self.silent):
            return NAN
        side = -20 if name in (G, 'cc') else 20  # the right one looks to the large angles
        return 80 * max(0, math.cos(math.radians(self.lamp(self.now) - self.arm - side)))

    def data(self):
        return ''.join(line + '\n' for line in self.lines)

    def rows(self):
        return [line.split(';') for line in self.data().split('\n')[1:] if line]

    def page_at(self, ms):
        return [texts for at, texts in self.pages if at <= ms][-1]

    def moves(self, a=0, b=math.inf):
        """The different angles sent between two times."""
        kept = []
        for at, angle in self.angles:
            if a <= at < b and (not kept or kept[-1] != angle):
                kept.append(angle)
        return kept


def fake_jacdac(world):
    holders = {}

    class LightSensor:
        """Bound to a module as the real library does it (Bus.claim)."""

        def __init__(self, number=0):
            self.number = number
            self.id = None
            self.bound_once = False

        def _bind(self):
            if world.searched is None:
                world.searched = len(world.pages)
            present = world.sensors()
            if self.id in present:
                return True
            mine = [i for i in present if holders.get(i) == self.number]
            free = [i for i in present if i not in holders]
            pick = mine[0] if mine else None
            if pick is None and self.id is None and not self.bound_once:
                if self.number < len(present) and present[self.number] in free:
                    pick = present[self.number]
            if pick is None and free:
                pick = free[0]
            if self.id is not None and holders.get(self.id) == self.number:
                del holders[self.id]
            self.id = pick
            if pick is None:
                return False
            holders[pick] = self.number
            self.bound_once = True
            return True

        def device_id(self):
            return self.id if self._bind() else None

        def light_level(self):
            return world.level(self.id) if self._bind() else NAN

    class Device:
        """The Servo module as the bus knows it."""

        id = b'\x5e'
        services = (SERVO_CLASS, SERVO_CLASS)
        mute = False  # an order or a read got no answer since the last announce
        announced = 0

    device = Device()

    def no_answer():
        world.now += 30 if device.mute else 90  # one try, or three
        device.mute = True

    class Servo:
        def __init__(self, number=0, output=1):
            assert output == 1

        def is_connected(self):
            return world.known('servo')

        def device_id(self):
            return '5e' if self.is_connected() else None

        def set_angle(self, angle):
            assert self.is_connected()
            if not world.there('servo'):
                return no_answer()  # like the real one: it does not tell
            world.angles.append((world.now, angle))
            world.arm = angle

    class PowerModule:
        seen = None  # overloads are heard from the first call only

        def is_connected(self):
            return world.known('power')

        def status(self):
            return world.status(world.now) if world.there('power') else ''

        def was_overloaded(self):
            seen, self.seen = self.seen, world.now + 1
            return seen is not None and any(seen <= at <= world.now for at in world.overloads)

    class Bus:
        def devices(self):
            light = types.SimpleNamespace(id=b'\xaa', services=(0x17DC9A1C,), mute=False)
            if world.there('servo') and world.now // ANNOUNCE_MS != device.announced:
                device.announced = world.now // ANNOUNCE_MS
                device.mute = False
            return [light, device] if world.known('servo') else [light]

        def get(self, module, index, register):
            assert module is device and index == 1
            if world.held == 'mute' or not world.there('servo'):
                return no_answer()
            if register == 0x01:
                return b'\x00' if world.held is None else b'\x01'
            assert register == 0x02
            return struct.pack('<i', int((world.held or 0) * 65536))

    module = types.ModuleType('jacdac')
    module.LightSensor = LightSensor
    module.Servo = Servo
    module.PowerModule = PowerModule
    module.get_bus = Bus
    return module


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
            """One queue of presses, latched until they are read, as on the board."""

            read_at = None

            def begin(self):
                return True

            def is_pressed(self, name):
                return False

            def was_pressed(self, name):
                assert name in ('A', 'B', 'LEFT', 'RIGHT')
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
                for t in texts:
                    check_width('subtitle', t)
                self.cur.extend(texts)

            def show(self):
                world.pages.append((world.now, self.cur))

        class UsbFile:
            def set_name(self, name, ext='CSV'):
                assert (name, ext) == ('PANNEAU', 'CSV')
                return world.disk

            def write_line(self, text):
                world.now += world.write_ms
                if any(a <= world.now < b for a, b in world.fails):
                    return False
                world.lines.append(text)
                world.writes.append(world.now)
                world.arms.append(world.arm)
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
        for name, module in (
            ('time', clock),
            ('steami', steami),
            ('jacdac', fake_jacdac(world)),
        ):
            monkeypatch.setitem(sys.modules, name, module)
        monkeypatch.delitem(sys.modules, 'releve', raising=False)
        monkeypatch.syspath_prepend(str(FOLDER))
        importlib.import_module('releve')  # the real one
        with pytest.raises(Stop):
            runpy.run_path(str(FOLDER / 'main.py'), run_name='__main__')
        return world

    return go


@pytest.fixture(scope='module')
def pure():
    """The computations, without the loop of the program."""
    source = (FOLDER / 'main.py').read_text(encoding='utf-8')
    space = {}
    for name in ('prochaine_echeance', 'vers_la_lumiere', 'approcher', 'attribuer'):
        start = source.index(f'def {name}(')
        exec(source[start : source.index('\n\n\n', start)], space)
    for name in ('ZONE_MORTE', 'PAS_DEG', 'ANGLE_MIN', 'ANGLE_MAX', 'PERIODE_S'):
        space[name] = int(re.search(rf'^{name} = (\d+)', source, re.M).group(1))
    return types.SimpleNamespace(**space)


def column(world, n, serie='1'):
    return [row[n] for row in world.rows() if row[0] == serie]


# --- the computations


@pytest.mark.parametrize(
    'angle,left,right,expected',
    [
        (90, 40, 50, 91),  # more light on the right: to the large angles
        (90, 50, 40, 89),
        (90, 0, 100, 91),  # one step at most, whatever the difference
        (90, 40, 43, 90),  # dead zone, limit included
        (90, 43, 40, 90),
        (90, 40, 43.1, 91),
        (150, 0, 100, 150),
        (30, 100, 0, 30),
    ],
)
def test_a_step_towards_the_light(pure, angle, left, right, expected):
    assert pure.vers_la_lumiere(angle, left, right) == expected


def test_a_slow_way_to_the_middle_stops_on_it(pure):
    assert pure.approcher(120, 90) == 119
    assert pure.approcher(60, 90) == 61
    assert pure.approcher(90, 90) == 90
    assert pure.approcher(90.4, 90) == 90
    assert pure.approcher(89.5, 90) == 90


def test_the_sides_follow_the_modules(pure):
    assert pure.attribuer([None, None], ['a', 'b']) == ['a', 'b']
    assert pure.attribuer([None, None], ['a']) == [None, None]
    assert pure.attribuer(['b', 'a'], ['a', 'b']) == ['b', 'a']  # after an exchange
    assert pure.attribuer(['b', 'a'], ['a']) == ['b', 'a']  # one unplugged
    assert pure.attribuer(['b', 'a'], ['a', 'c']) == ['c', 'a']  # replaced by another module


def test_the_next_deadline_is_the_next_whole_period(pure):
    assert pure.prochaine_echeance(0) == 2000
    assert pure.prochaine_echeance(1999) == 2000
    assert pure.prochaine_echeance(2000) == 4000


# --- before a series


def test_nothing_moves_and_nothing_is_written_before_a(run):
    world = run(World(limit_ms=20000))
    assert world.angles == []
    assert world.lines == [HEADER]
    title, value, sides, action = world.pages[-1][1]
    assert (title, action) == ('Panneau suit', 'A : démarrer')
    assert value.endswith(' %')
    assert sides.startswith('G')


def test_the_jacdac_bus_is_searched_before_the_first_page(run):
    assert run(World()).searched == 0


def test_the_two_presses_of_the_start_do_not_count(run):
    world = World(events=[(0, 'A'), (0, 'B'), (0, 'LEFT')], limit_ms=20000)
    run(world)
    assert world.angles == []
    first = world.pages[0][1]
    assert first[0] == 'Panneau suit'
    assert first[2] == 'G51 D79'  # not exchanged: the lamp is on the right


def test_b_exchanges_the_two_sensors(run):
    world = run(World(events=[(5000, 'B')], limit_ms=10000))
    assert world.page_at(4900)[2] == 'G51 D79'
    assert world.page_at(5100)[2] == 'G79 D51'


def test_the_pad_changes_the_mode_both_ways(run):
    world = run(World(events=[(2000, 'LEFT'), (4000, 'RIGHT')], limit_ms=6000))
    assert world.page_at(3000)[0] == 'Panneau fixe'
    assert world.page_at(5000)[0] == 'Panneau suit'


def test_left_and_right_together_change_the_mode_once(run):
    world = run(World(events=[(2000, 'LEFT'), (2000, 'RIGHT')], limit_ms=6000))
    assert world.pages[-1][1][0] == 'Panneau fixe'


# --- a series


def test_the_panel_follows_the_light(run):
    world = run(World(events=[(1000, 'A')], limit_ms=30000))
    angles = [int(a) for a in column(world, 3)]
    assert angles[0] == 90
    assert abs(angles[-1] - 120) <= 5
    assert set(column(world, 1)) == {'suit'}
    assert [int(t) for t in column(world, 2)] == list(range(0, 2 * len(angles), 2))
    # Bounded steps, and never faster than 5 degrees a second.
    moves = world.moves()
    assert all(abs(b - a) <= 1 for a, b in zip(moves, moves[1:]))
    changes = [t for i, (t, a) in enumerate(world.angles) if i and a != world.angles[i - 1][1]]
    assert all(b - a >= 200 for a, b in zip(changes, changes[1:]))
    # At rest in the dead zone: no hunting.
    assert len(world.moves(20000)) == 1


@pytest.mark.parametrize('write_ms', [150, 700])
def test_slow_writes_do_not_bring_two_steps_closer(run, write_ms):
    world = World(events=[(1000, 'A')], limit_ms=20000)
    world.write_ms = write_ms
    run(world)
    changes = [t for i, (t, a) in enumerate(world.angles) if i and a != world.angles[i - 1][1]]
    assert len(changes) > 15
    assert all(b - a >= 200 for a, b in zip(changes, changes[1:]))


def test_a_line_holds_the_angle_of_its_light(run):
    world = run(World(events=[(1000, 'A')], limit_ms=20000))
    for _, _, _, angle, left, right in world.rows():
        world.arm = int(angle)
        assert left == f'{world.level(G):.1f}'
        assert right == f'{world.level(D):.1f}'


def test_the_fixed_panel_stays_in_the_middle(run):
    world = run(World(events=[(1000, 'RIGHT'), (2000, 'A')], limit_ms=30000))
    assert world.moves() == [90]
    assert set(column(world, 1)) == {'fixe'}
    assert set(column(world, 3)) == {'90'}


def test_following_gives_more_light_than_staying(run):
    world = run(World(events=[(1000, 'A'), (31000, 'A'), (32000, 'LEFT'), (33000, 'A')]))

    def mean(serie):
        rows = [r for r in world.rows() if r[0] == serie]
        return sum(float(r[4]) + float(r[5]) for r in rows) / len(rows)

    assert mean('1') > mean('2')


def test_the_limits_stop_the_arm(run):
    world = World(events=[(1000, 'A')], limit_ms=60000)
    world.lamp = lambda now: 185
    assert max(run(world).moves()) == 150


def test_the_low_limit_stops_the_arm(run):
    world = World(events=[(1000, 'A')], limit_ms=60000)
    world.lamp = lambda now: -5
    assert min(run(world).moves()) == 30


def test_the_next_series_goes_back_to_the_middle_slowly_before_the_first_line(run):
    world = run(World(events=[(1000, 'A'), (20000, 'A'), (21000, 'A')], limit_ms=40000))
    before = world.moves(0, 20000)[-1]
    assert world.moves(20050, 21000) == []  # stopped: the arm is left where it is
    back = world.moves(21000)
    assert abs(back[0] - before) <= 1
    assert all(abs(b - a) <= 1 for a, b in zip(back, back[1:]))
    assert column(world, 3, '2')[0] == '90'
    assert column(world, 2, '2')[0] == '0'
    assert 'vers le milieu' in world.page_at(22000)


def test_a_stops_the_way_to_the_middle_and_uses_no_series_number(run):
    world = World(events=[(1000, 'A'), (2000, 'A'), (4000, 'A')], limit_ms=25000)
    world.held = 130
    run(world)
    assert world.moves(2050, 4000) == []
    assert {row[0] for row in world.rows()} == {'1'}


def test_an_arm_already_held_by_the_module_leaves_without_a_jump(run):
    world = World(events=[(1000, 'A')], limit_ms=20000)
    world.held = 130
    run(world)
    assert abs(world.moves()[0] - 130) <= 1


@pytest.mark.parametrize('held', [None, 'mute'])
def test_an_arm_nobody_holds_is_sent_to_the_middle(run, held):
    world = World(events=[(1000, 'A')], limit_ms=4000)
    world.held = held
    assert run(world).angles[0][1] == 90


def test_a_servo_that_does_not_tell_its_angle_does_not_block_the_series(run):
    world = World(events=[(1000, 'A')], limit_ms=20000)
    world.held = 'mute'
    run(world)
    assert len(world.rows()) > 5
    assert not any('Servo absent' in texts for _, texts in world.pages)


def test_the_arm_has_a_second_to_settle_before_the_first_line(run):
    world = run(World(events=[(1000, 'A')], limit_ms=4000))
    assert 1000 <= world.writes[1] - world.angles[0][0] <= 1500  # writes[0]: the header


def test_b_and_the_pad_do_nothing_during_a_series_nor_after_it(run):
    events = [(1000, 'A'), (4000, 'B'), (4100, 'LEFT'), (20000, 'A')]
    world = run(World(events=events, limit_ms=25000))
    assert set(column(world, 1)) == {'suit'}
    assert max(world.moves()) > 110  # still to the light: not exchanged
    assert world.pages[-1][1][0] == 'Panneau suit'


def test_a_press_during_a_slow_write_is_kept(run):
    world = World(events=[(1000, 'A'), (8300, 'A')], limit_ms=20000)
    world.write_ms = 400
    run(world)
    assert int(column(world, 2)[-1]) <= 8
    assert world.pages[-1][1][-1] == 'A : démarrer'


def test_the_servo_is_reminded_of_its_angle_when_it_does_not_change(run):
    """The outputs of the module are off after a restart: only a new order powers the arm."""
    world = run(World(events=[(500, 'LEFT'), (1000, 'A')], limit_ms=20000))
    times = [at for at, _ in world.angles]
    assert all(b - a <= 1300 for a, b in zip(times[1:], times[2:]))
    assert len(times) <= 19 + len(world.rows())  # one a second, and one before each line


# --- missing modules


def hole(name, *spans, events=((1000, 'A'),), limit_ms=40000):
    world = World(events=events, limit_ms=limit_ms)
    world.absent[name] = list(spans)
    return world


@pytest.mark.parametrize(
    'name,text',
    [
        (G, 'Capteur absent'),
        (D, 'Capteur absent'),
        ('servo', 'Servo absent'),
        ('power', 'Power absent'),
    ],
)
def test_a_module_missing_from_the_start_is_told_and_nothing_moves(run, name, text):
    world = run(hole(name, (0, math.inf)))
    assert text in world.pages[-1][1]
    assert world.angles == []
    assert world.lines == [HEADER]


@pytest.mark.parametrize(
    'name,text',
    [
        (G, 'Capteur absent'),
        (D, 'Capteur absent'),
        ('servo', 'Servo absent'),
        ('power', 'Power absent'),
    ],
)
def test_a_module_unplugged_stops_the_arm_then_the_series_goes_on(run, name, text):
    world = run(hole(name, (5000, 15000)))
    page = world.page_at(14000)
    assert text in page
    if name in (G, D):
        assert page[1] == '--'
    seen = 5100 + (GONE_MS if name == 'power' else 0)  # the library tells it that late
    assert len(world.moves(seen, 15000)) == 0
    times = [int(t) for t in column(world, 2)]
    assert not [t for t in world.writes if seen <= t < 15000]
    assert [t for t in times if t > 20]
    assert abs(world.arm - 120) <= 5
    assert not any('nan' in line for line in world.lines)
    assert times[-3:] == list(range(times[-3], times[-3] + 6, 2))  # back on the whole periods


@pytest.mark.parametrize('at', range(5000, 7400, 200))
@pytest.mark.parametrize('gap', [300, 1500, 4000])
def test_a_servo_unplugged_while_it_turns_gives_no_wrong_angle_and_no_jump(run, at, gap):
    world = hole('servo', (at, at + gap), limit_ms=25000)
    world.lamp = lambda now: 150
    run(world)
    before = world.moves(0, at)[-1]
    after = world.moves(at + gap)
    assert 90 < before < 150  # it was turning
    assert abs(after[0] - before) <= 1
    assert not [t for t in world.writes if at <= t < at + gap]
    for row, arm in zip(world.rows(), world.arms[1:]):  # arms[0]: the header
        assert abs(int(row[3]) - arm) <= 1  # the arm leaves for its next step before the line
    if gap > 1000:
        assert 'Servo absent' in world.page_at(at + 1000)
    assert len([t for t in world.writes if t >= at + gap]) > 3


def test_a_servo_unplugged_at_rest_stops_the_lines(run):
    world = hole('servo', (8100, 20000), events=[(500, 'LEFT'), (1000, 'A')])
    run(world)
    assert not [t for t in world.writes if 8100 <= t < 20000]
    assert 'Servo absent' in world.page_at(9500)


def test_a_power_module_that_does_not_feed_stops_the_arm_and_is_told(run):
    world = World(events=[(1000, 'A')], limit_ms=30000)
    world.status = lambda now: 'DISALLOWED' if 5000 <= now < 12000 else 'POWERING'
    run(world)
    assert 'Power inactif' in world.page_at(6500)
    assert world.moves(6100, 12000) == []
    assert not [t for t in world.writes if 6100 <= t < 12000]
    assert abs(world.arm - 120) <= 5


def test_the_arm_never_starts_on_a_power_module_that_does_not_feed(run):
    world = World(events=[(100, 'A')], limit_ms=10000)
    world.status = lambda now: 'DISALLOWED'
    run(world)
    assert world.angles == []
    assert world.lines == [HEADER]


@pytest.mark.parametrize('status', ['OVERPROVISION', ''])
def test_another_source_or_a_lost_answer_does_not_stop_the_arm(run, status):
    world = World(events=[(1000, 'A')], limit_ms=30000)
    world.status = lambda now: status
    assert abs(run(world).arm - 120) <= 5


def test_an_overload_just_after_the_start_is_heard(run):
    world = World(limit_ms=3000)
    world.overloads = [500]
    assert 'Surcharge' in run(world).page_at(2000)


def test_the_sides_survive_two_modules_unplugged_and_plugged_in_the_other_order(run):
    world = World(events=[(1000, 'B')], limit_ms=20000)
    world.absent = {G: [(3000, 9000)], D: [(4000, 7000)]}
    run(world)
    assert world.page_at(2900)[2] == 'G79 D51'
    assert world.pages[-1][1][2] == 'G79 D51'


def test_a_replaced_sensor_takes_the_side_of_the_missing_one(run):
    world = World(limit_ms=20000)
    world.absent = {G: [(3000, 5000)]}
    world.replaced = {G: (5000, 'cc')}
    assert run(world).pages[-1][1][2] == 'G51 D79'


def test_a_read_without_an_answer_moves_nothing_and_writes_no_nan(run):
    world = World(events=[(1000, 'A')], limit_ms=20000)
    world.silent = [(5900, 6500)]
    run(world)
    assert world.moves(5900, 6500) == []
    assert not any('nan' in line for line in world.lines)
    assert len(column(world, 2)) >= 8  # late, not lost


def test_an_overload_stops_the_arm_and_is_told(run):
    world = World(events=[(1000, 'A')], limit_ms=30000)
    world.status = lambda now: 'OVERLOAD' if 5000 <= now < 8000 else 'POWERING'
    run(world)
    assert 'Surcharge' in world.page_at(7000)
    assert world.moves(6100, 8000) == []
    assert 'Surcharge' not in world.pages[-1][1]
    assert abs(world.arm - 120) <= 5


def test_a_short_overload_stays_on_the_screen_for_a_while(run):
    world = World(limit_ms=20000)
    world.overloads = [5000]
    run(world)
    assert 'Surcharge' in world.page_at(9000)
    assert 'Surcharge' not in world.pages[-1][1]


def test_an_overload_that_cuts_the_modules_is_still_called_an_overload(run):
    world = World(limit_ms=8000)
    world.overloads = [5000]
    world.absent = {name: [(5000, math.inf)] for name in (G, D, 'servo', 'power')}
    assert 'Surcharge' in run(world).pages[-1][1]


# --- the file


def test_without_disk_the_screen_says_it_and_the_measures_go_on(run, capsys):
    world = World(events=[(5000, 'A')], limit_ms=20000)
    world.disk = False
    run(world)
    assert 'sans fichier' in world.page_at(4000)
    assert 'sans fichier' in world.pages[-1][1]
    assert world.pages[-1][1][2].startswith(str(world.arm) + '°')  # the sides are still told
    assert '1;suit;0;90;' in capsys.readouterr().out


def test_without_disk_at_the_start_only_a_restart_opens_the_file(run):
    world = World(events=[(5000, 'A'), (15000, 'A'), (16000, 'A')], limit_ms=30000)
    world.disk = False
    run(world)
    assert world.lines == []
    assert 'sans fichier' in world.pages[-1][1]
    doc = ' '.join((FOLDER / 'main.py').read_text(encoding='utf-8').split('"""')[1].split())
    assert 'pas de disque au démarrage (redémarrer la carte)' in doc


def nearly_full(limit):
    lines = [HEADER]
    while len(''.join(x + '\n' for x in lines)) <= limit:
        lines.append('1;suit;120;92;45.1;47.3')
    return lines


def test_a_file_full_during_a_series_is_told_and_the_arm_goes_on(run, capsys):
    world = World(events=[(1000, 'A'), (40000, 'A'), (41000, 'A')], limit_ms=60000)
    world.lines = nearly_full(15700)
    run(world)
    assert MAX_BYTES - 40 < len(world.data()) <= MAX_BYTES
    assert 'fichier plein' in world.pages[-1][1]
    assert world.pages[-1][1][0] == 'Panneau suit'  # the page of releve.py is replaced
    assert abs(world.arm - 120) <= 5
    assert '\n2;suit;0;90;' in capsys.readouterr().out


def test_a_refused_write_is_tried_again_at_the_next_series(run):
    world = World(events=[(1000, 'A'), (15000, 'A'), (16000, 'A')], limit_ms=40000)
    world.fails = [(5000, 7000)]
    run(world)
    assert 'sans fichier' in world.page_at(12000)
    assert len(column(world, 2, '2')) > 3
    assert '\n2;suit;0;90;' in world.data()


def test_the_file_of_another_program_is_never_written_after_the_choice_without_file(run):
    world = World(events=[(0, 'A'), (5000, 'A')], limit_ms=20000)
    world.lines = ['autre;fichier']
    run(world)
    assert world.lines == ['autre;fichier']


def test_the_announced_duration_fits_in_one_file():
    lines = (MAX_BYTES - len(HEADER + '\n')) // len('99;suit;9999;150;100.0;100.0\n')
    assert lines * 2 >= 18 * 60
    assert '18 minutes' in (FOLDER / 'main.py').read_text(encoding='utf-8')


# --- the clock, the screen, the size


@pytest.mark.parametrize('before_ms', [500, 1500, 3000, 9900, 12000])
def test_the_series_goes_on_when_ticks_ms_wraps(run, before_ms):
    def go(start):
        world = World([(1000, 'A')], limit_ms=30000, start=start)
        world.status = lambda now: 'OVERLOAD' if 20000 <= now < 22000 else 'POWERING'
        return run(world)

    expected, world = go(0), go(TICKS_PERIOD - before_ms)
    assert any('Surcharge' in texts for _, texts in expected.pages)
    assert world.rows() == expected.rows()
    assert world.angles == expected.angles
    assert world.pages == expected.pages


def test_a_is_read_often_and_the_page_is_drawn_only_when_it_changes(run):
    world = run(World(events=[(1000, 'A')], limit_ms=30000))
    assert world.asleep <= 50
    assert all(a[1] != b[1] for a, b in zip(world.pages, world.pages[1:]))
    assert len([at for at, _ in world.pages if 5000 <= at < 15000]) <= 11


def test_the_program_fits_the_ram_disk_of_the_editor():
    blocks = [-(-path.stat().st_size // 512) for path in FOLDER.glob('*.py')]
    assert sum(blocks) * 512 <= MAX_RAM
