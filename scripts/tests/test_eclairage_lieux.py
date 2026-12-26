# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/eclairage-lieux/main.py, on its real copies of releve.py and suivi.py."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_niveau_sonore import MAX_LINE, START_MS, Stop, World
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock, FakeSteami, Flash, PrimedButtons, SlowUsbFile

FOLDER = ROOT / 'examples' / 'exao' / 'eclairage-lieux'
HEADER = 'releve;lieu;lumiere_pct'
STEP = 100 / 65535  # one step of the module, in percent


@pytest.fixture
def world(monkeypatch):
    Disk.reset()
    FakeButtons.held = set()
    FakeButtons.pending = []
    Clock.ms = START_MS
    Flash.reads = []
    Flash.mute_until = 0
    Flash.errors = []
    Flash.from_start = False
    Flash.search_from = None
    Flash.mute_at = None
    Flash.press_at = None
    SlowUsbFile.write_ms = 150
    world = World()
    world.light = lambda second: 12.5  # percent at a time, or nan without the module
    world.reads = []

    class Buttons(PrimedButtons):
        def was_pressed(self, name):
            world.tick()
            return super().was_pressed(name)

    class Screen(FakeScreen):
        width = 128  # V1a, V1b: the shortest texts

        def begin(self):
            world.order.append('ecran')
            return True

        def title(self, text):
            assert len(text) <= MAX_LINE, text
            super().title(text)

        def value(self, text, unit=None):
            super().value(text)
            self._current.append(unit)

        def subtitle(self, *texts):
            assert len(texts) <= 2
            assert all(len(text) <= MAX_LINE for text in texts), texts
            super().subtitle(*texts)

        def show(self):
            world.pages.append((world.now(), list(self._current)))

    class LightSensor:
        """The first use searches the bus for 0.6 s."""

        def light_level(self):
            if not world.reads:
                world.order.append('jacdac')
                Clock.sleep_ms(600)
            world.reads.append(world.now())
            Clock.sleep_ms(13)
            return world.light(world.now())

    steami = types.ModuleType('steami')
    steami.UsbFile = SlowUsbFile
    steami.Buttons = Buttons
    steami.Screen = Screen
    steami.Steami = FakeSteami()
    jacdac = types.ModuleType('jacdac')
    jacdac.LightSensor = LightSensor
    monkeypatch.setitem(sys.modules, 'steami', steami)
    monkeypatch.setitem(sys.modules, 'jacdac', jacdac)
    for name in ('ticks_ms', 'ticks_diff'):
        monkeypatch.setattr(time, name, getattr(Clock, name), raising=False)

    def sleep_ms(ms):
        Clock.sleep_ms(ms)
        world.tick()

    monkeypatch.setattr(time, 'sleep_ms', sleep_ms, raising=False)
    monkeypatch.syspath_prepend(str(FOLDER))

    def run(seconds, *events):
        """`events`: (second, name of a button or function)."""
        world.limit = seconds
        world.events = [event for event in events if not callable(event[1])]
        world.at = [event for event in events if callable(event[1])]
        for name in ('releve', 'suivi'):
            monkeypatch.delitem(sys.modules, name, raising=False)
        source = (FOLDER / 'main.py').read_text(encoding='utf-8')
        with pytest.raises(Stop):
            exec(compile(source, 'main.py', 'exec'), {'__name__': '__main__'})

    world.run = run
    return world


def live(place, number, light='12.5', unit='%', after=None):
    return [
        f'Lieu {place}',
        light,
        unit,
        f'A : relevé {number}',
        after or f'B : lieu {place + 1}',
    ]


# --- the measures and the places


def test_nothing_is_written_before_a(world) -> None:
    world.run(20)
    assert Disk.name == ('ECLAIRE', 'CSV')
    assert Disk.lines() == [HEADER]
    assert world.pages[-1][1] == live(1, 1)


def test_the_screen_then_jacdac_take_their_memory(world) -> None:
    world.run(5)
    assert world.order == ['ecran', 'jacdac']


def test_the_live_value_follows_the_light(world) -> None:
    world.light = lambda second: 2.0 if second < 8 else 40.0
    world.run(10)
    assert world.page(7.9)[1] == '2.00'
    assert world.page(9)[1] == '40.0'


def test_a_measures_and_b_goes_to_the_next_place(world) -> None:
    world.run(60, (5, 'A'), (15, 'A'), (25, 'B'), (30, 'A'))
    assert world.rows() == ['1;1;12.5', '2;1;12.5', '3;2;12.5']
    assert world.page(26) == live(2, 3)


def test_the_result_stays_long_enough_to_be_copied(world) -> None:
    world.run(30, (5, 'A'))
    assert world.page(6) == ['Lieu 1', '...', None, 'Ne pas bouger']
    result = ['Relevé 1', '12.5', '%', 'Lieu 1', 'noté']
    shown = next(at for at, texts in world.pages if texts == result)
    assert 7.5 <= shown <= 8.5
    assert world.page(shown + 7.9) == result
    assert world.page(shown + 8.2) == live(1, 2)


def test_the_readings_wait_for_the_hand_to_leave_the_button(world) -> None:
    world.light = lambda second: 1.0 if 5 <= second < 5.9 else 12.5  # shadow of the arm
    world.run(12, (5, 'A'))
    during = [at for at in world.reads if 5.05 < at < 8]
    assert during[0] >= 6
    assert 1.5 <= during[-1] - during[0] <= 2
    assert world.rows() == ['1;1;12.5']


def test_a_pressed_during_a_measure_does_not_ask_for_another(world) -> None:
    world.run(40, (5, 'A'), (6, 'A'))
    assert world.rows() == ['1;1;12.5']


def test_b_pressed_during_a_measure_counts_after_it(world) -> None:
    world.run(40, (5, 'A'), (6.5, 'B'), (20, 'A'))
    assert world.rows() == ['1;1;12.5', '2;2;12.5']
    result = [at for at, texts in world.pages if texts[0] == 'Relevé 1'][0]
    following = [at for at, texts in world.pages if texts[0] == 'Lieu 2'][0]
    assert following - result >= 1.5  # the result can still be read


# --- the median


@pytest.mark.parametrize(('during', 'light'), [('flash', 42.5), ('shadow', 0.0)])
def test_a_short_flash_or_shadow_changes_nothing(world, during, light) -> None:
    for start in (6.0, 6.5, 7.0, 7.4):
        Disk.reset()
        Clock.ms = START_MS
        world.light = lambda second, start=start: light if start <= second < start + 0.35 else 12.5
        world.run(12, (5, 'A'))
        assert world.rows() == ['1;1;12.5'], (during, start)


def test_the_median_of_uneven_readings(world) -> None:
    values = iter([5.0, 1.0, 4.0, 2.0, 3.0] * 3)
    world.light = lambda second: next(values) if 6 < second < 7.9 else 12.5
    world.run(12, (5, 'A'))
    assert world.rows() == ['1;1;3.00']


# --- the text of a value


@pytest.mark.parametrize(
    ('light', 'text'),
    [
        (0.0, '0'),
        (STEP, '0.0015'),
        (3 * STEP, '0.0046'),
        (0.25, '0.2500'),
        (1.234, '1.23'),
        (53.27, '53.3'),
    ],
)
def test_a_low_light_is_never_rounded_to_zero(world, light, text) -> None:
    world.light = lambda second: light
    world.run(12, (5, 'A'))
    assert world.rows() == [f'1;1;{text}']  # the file says the same as the screen
    assert world.page(4)[1] == world.page(9)[1] == text


def test_a_saturated_module_is_told(world) -> None:
    world.light = lambda second: 100.0
    world.run(12, (5, 'A'))
    assert world.page(4)[1:3] == ['100.0', '% saturé']
    assert world.page(9) == ['Relevé 1', '100.0', '% saturé', 'Lieu 1', 'noté']
    assert world.rows() == ['1;1;100.0']


# --- the module missing


def test_without_the_module_no_line_is_written(world) -> None:
    world.light = lambda second: NAN
    world.run(12, (5, 'A'))
    assert world.page(4) == live(1, 1, '--', 'pas de module')
    assert world.page(9) == ['Lieu 1', '--', 'pas de module', 'aucun relevé']
    assert Disk.lines() == [HEADER]


def test_the_module_comes_back_and_the_number_has_not_moved(world) -> None:
    world.light = lambda second: NAN if second < 15 else 12.5
    world.run(30, (5, 'A'), (18, 'A'))
    assert world.rows() == ['1;1;12.5']


@pytest.mark.parametrize(('mute_s', 'rows'), [(0.6, ['1;1;12.5']), (1.2, [])])
def test_the_measure_needs_half_of_the_readings(world, mute_s, rows) -> None:
    world.light = lambda second: NAN if 6 <= second < 6 + mute_s else 12.5
    world.run(12, (5, 'A'))
    assert world.rows() == rows


# --- the file


def test_the_numbers_go_on_after_a_restart(world) -> None:
    Disk.put(HEADER, '1;1;12.5', '2;1;12.6', '', '11;4;0.0015')
    world.run(40, (5, 'A'), (20, 'B'), (25, 'A'))
    assert world.page(4.5) == live(4, 12)
    assert world.rows()[-2:] == ['12;4;12.5', '13;5;12.5']
    assert '\n11;4;0.0015\n\n12;4;12.5\n' in Disk.data  # an empty line tells the restart


def test_the_numbers_go_on_in_a_long_file(world) -> None:
    Disk.put(HEADER, *(f'{i};{i // 3 + 1};53.3' for i in range(1, 800)))
    world.run(20, (10, 'A'))
    assert world.rows()[-1] == '800;267;12.5'


def test_a_file_erased_with_b_starts_again_from_one(world) -> None:
    Disk.put(HEADER, '11;4;3.00')
    FakeButtons.held = {'B'}
    world.run(12, (3, FakeButtons.held.clear), (6, 'A'))
    assert world.rows() == ['1;1;12.5']


def test_a_mute_disk_never_restarts_the_numbers_from_one(world) -> None:
    Disk.put(HEADER, '11;4;3.00')
    Flash.from_start = True
    Flash.mute_at = (10, 25)  # answers Recorder, then nothing for 25 s
    world.run(60, (50, 'A'))
    assert ['Disque muet', '...', None, 'nouvel essai'] in [texts for _, texts in world.pages]
    assert world.rows() == ['11;4;3.00', '12;4;12.5']


def test_without_disk_the_measures_go_on_and_the_screen_says_it(world, capsys) -> None:
    Disk.disk = False
    world.run(25, (5, 'A'))
    assert world.page(4.5) == live(1, 1, after='sans fichier')
    assert world.page(9)[-1] == 'non enregistré'
    assert '1;1;12.5' in capsys.readouterr().out


def test_the_file_of_another_activity_is_left_alone(world) -> None:
    Disk.put('temps_s;lumiere_pct', '0;12.5')
    before = Disk.data
    world.run(30, (3, 'A'), (12, 'A'))
    assert Disk.data == before
    assert world.page(11) == live(1, 1, after='sans fichier')
    assert world.page(16)[-1] == 'non enregistré'


def test_a_refused_write_is_said_and_the_next_measure_tries_again(world) -> None:
    def refuse():
        Disk.fail_after = 0

    def accept():
        Disk.fail_after = None

    world.run(60, (4, refuse), (5, 'A'), (18, accept), (20, 'A'), (35, 'A'))
    assert world.page(9)[-1] == 'non enregistré'
    assert world.page(17)[-1] == 'sans fichier'
    assert world.rows() == ['2;1;12.5', '3;1;12.5']  # a number is never given twice


def test_a_full_file_is_told_and_the_old_lines_stay(world) -> None:
    lines = [HEADER]
    while len('\n'.join(lines)) < 15880:
        lines.append(f'{len(lines)};1;53.3')
    Disk.put(*lines)
    last = len(lines) - 1
    world.run(260, *((10 + 12 * k, 'A') for k in range(20)))
    assert world.page(9)[3] == f'A : rel. {last + 1}'
    assert 15980 < len(Disk.data) <= 16000
    assert world.rows()[:last] == lines[1:]
    added = world.rows()[last:]
    assert 5 < len(added) < 15
    assert added[0] == f'{last + 1};1;12.5'
    assert world.page(248)[-1] == 'non enregistré'
    assert world.page(259)[-1] == 'fichier plein'


def test_the_page_is_drawn_only_when_it_changes(world) -> None:
    world.run(30, (5, 'A'))
    assert all(a[1] != b[1] for a, b in zip(world.pages, world.pages[1:]))
