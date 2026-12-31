# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/agitation-nuit/main.py, on its real copies of releve.py and suivi.py."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_niveau_sonore import MAX_LINE, START_MS, Stop, World
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock, FakeSteami, Flash, PrimedButtons, SlowUsbFile

FOLDER = ROOT / 'examples' / 'exao' / 'agitation-nuit'
HEADER = 'temps_s;reprise;mouvements;max_g'
BLACK = []  # a page with nothing on it
HOUR = 3600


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
    SlowUsbFile.write_ms = 300
    world = World()
    world.norm = lambda second: 1.0  # length of the acceleration at a time, in g
    world.late = None  # (second, button): A is pressed just after the next reading of this button
    world.reads = None  # a list: the turn of each reading of A
    world.turn = 0
    world.step_ms = 0  # each pause of the program lasts at least this, to go faster

    class Buttons(PrimedButtons):
        def is_pressed(self, name):
            world.tick()
            return super().is_pressed(name)

        def was_pressed(self, name):
            world.tick()
            if name == 'A' and world.reads is not None:
                world.reads.append(world.turn)
            pressed = super().was_pressed(name)
            if world.late and world.now() >= world.late[0] and name == world.late[1]:
                world.late = None
                FakeButtons.pending.append('A')
            return pressed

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

    class Accelerometer:
        def begin(self):
            world.order.append('accelerometre')
            return world.norm(world.now()) == world.norm(world.now())

        def strength(self):
            Clock.sleep_ms(2)
            return world.norm(world.now())

    steami = types.ModuleType('steami')
    steami.UsbFile = SlowUsbFile
    steami.Buttons = Buttons
    steami.Screen = Screen
    steami.Accelerometer = Accelerometer
    steami.Steami = FakeSteami()
    monkeypatch.setitem(sys.modules, 'steami', steami)
    for name in ('ticks_ms', 'ticks_diff'):
        monkeypatch.setattr(time, name, getattr(Clock, name), raising=False)

    def sleep_ms(ms):
        Clock.sleep_ms(max(ms, world.step_ms))
        world.turn += 1
        world.tick()

    monkeypatch.setattr(time, 'sleep_ms', sleep_ms, raising=False)
    monkeypatch.syspath_prepend(str(FOLDER))

    def run(seconds, *events, step_ms=0):
        """`events`: (second, name of a button or function)."""
        world.limit = seconds
        world.step_ms = step_ms
        world.events = [event for event in events if not callable(event[1])]
        world.at = [event for event in events if callable(event[1])]
        for name in ('releve', 'suivi'):
            monkeypatch.delitem(sys.modules, name, raising=False)
        source = (FOLDER / 'main.py').read_text(encoding='utf-8')
        with pytest.raises(Stop):
            exec(compile(source, 'main.py', 'exec'), {'__name__': '__main__'})

    world.run = run
    return world


def shocks(*times, size=0.2, rest=1.0, length=0.1):
    """The board at rest, except during a short shock at each time."""
    return lambda second: rest + (size if any(t <= second < t + length for t in times) else 0)


def cells(row):
    values = row.split(';')
    assert len(values) == HEADER.count(';') + 1
    return values


def moves(world):
    return [cells(row)[2] for row in world.rows()]


def lit(world, start, end=float('inf')):
    """The pages with a text shown between two times."""
    return [texts for at, texts in world.pages if start <= at < end and texts != BLACK]


# --- the file


def test_one_line_a_minute_and_the_start_has_empty_cells(world) -> None:
    world.run(130, (5, 'A'))
    assert Disk.name == ('AGITE', 'CSV')
    assert Disk.lines()[0] == HEADER
    assert world.rows() == ['0;0;;', '60;0;0;0.000', '120;0;0;0.000']


def test_the_screen_takes_its_memory_first(world) -> None:
    world.run(3)
    assert world.order[0] == 'ecran'


def test_movements_and_the_largest_deviation_of_the_minute(world) -> None:
    small, large = shocks(20, 30), shocks(40, size=0.5)
    world.norm = lambda second: max(small(second), large(second))
    world.run(130, (5, 'A'))
    first, second = (cells(row) for row in world.rows()[1:3])
    assert first[2] == '3'
    assert float(first[3]) == pytest.approx(0.5, abs=0.01)
    assert second[2:] == ['0', second[3]]
    assert float(second[3]) < 0.01  # both start again at each line


def test_a_lighter_board_moves_too(world) -> None:
    world.norm = shocks(20, size=-0.3)  # below 1 g
    world.run(70, (5, 'A'))
    assert cells(world.rows()[1])[2] == '1'
    assert float(cells(world.rows()[1])[3]) == pytest.approx(0.3, abs=0.01)


def test_close_shocks_are_one_movement(world) -> None:
    # 1.5 s apart, for 6 s: one movement; then 2.5 s later: another one.
    world.norm = shocks(20, 21.5, 23, 24.5, 26, 28.6)
    world.run(70, (5, 'A'))
    assert moves(world)[1] == '2'


def test_a_movement_across_two_minutes_counts_in_both(world) -> None:
    world.norm = shocks(63, 64.5, 66, 67.5)  # the line is written about 65
    world.run(130, (5, 'A'))
    assert moves(world)[1:] == ['1', '1']  # never 0 with a deviation above the threshold


def test_an_agitation_without_a_stop_is_not_a_calm_night(world) -> None:
    world.norm = shocks(*(20 + 1.5 * n for n in range(260)), size=0.3)
    world.run(370, (5, 'A'))
    assert moves(world)[1:] == ['1'] * 6
    assert all(float(cells(row)[3]) > 0.2 for row in world.rows()[1:])


def test_a_deviation_under_the_threshold_is_not_a_movement(world) -> None:
    world.norm = shocks(20, size=0.03)
    world.run(70, (5, 'A'))
    assert cells(world.rows()[1])[2] == '0'
    assert float(cells(world.rows()[1])[3]) == pytest.approx(0.03, abs=0.002)


@pytest.mark.parametrize('rest', [0.93, 1.07])
def test_a_board_that_does_not_read_1_g_at_rest(world, rest) -> None:
    world.norm = shocks(50, rest=rest)
    world.run(100, (30, 'A'))
    row = cells(world.rows()[1])
    assert row[2] == '1'
    assert float(row[3]) == pytest.approx(0.2, abs=0.01)


def test_a_board_turned_over_in_the_night_does_not_move_for_ever(world) -> None:
    world.norm = lambda second: 1.04 if second < 100 else 0.96
    world.run(320, (30, 'A'))
    assert moves(world)[2] == '1'
    assert moves(world)[3:] == ['0', '0']


def test_a_board_turned_over_late_still_counts_the_movements(world) -> None:
    turned = 1800
    after = shocks(turned + 70, turned + 80, turned + 90, rest=0.96)
    world.norm = lambda second: 1.04 if second < turned else after(second)
    world.run(turned + 200, (5, 'A'))
    rows = [cells(row) for row in world.rows() if int(row.split(';')[0]) >= turned]
    assert [row[2] for row in rows] == ['1', '1', '3', '0']  # 1: the turn itself, twice
    assert float(rows[2][3]) == pytest.approx(0.2, abs=0.02)
    assert float(rows[3][3]) < 0.01


def test_a_long_push_does_not_become_the_value_at_rest(world) -> None:
    push, shock = shocks(100, size=0.1, length=3), shocks(105.5)
    world.norm = lambda second: max(push(second), shock(second))
    world.run(130, (5, 'A'))
    assert moves(world)[2] == '2'


def test_what_moved_before_the_start_is_not_counted(world) -> None:
    world.norm = shocks(10, 20, 29)
    world.run(100, (30, 'A'))
    assert world.rows()[1].startswith('60;0;0;0.0')


def test_a_shock_just_before_the_start_does_not_hide_the_next_one(world) -> None:
    world.norm = shocks(4.8, 6.2)
    world.run(70, (5, 'A'))
    assert moves(world)[1] == '1'


def test_a_pause_drops_its_minute(world) -> None:
    world.norm = shocks(80, 100, size=0.4)  # during the minute dropped, then the pause
    world.run(200, (5, 'A'), (90, 'B'), (91, 'A'), (120, 'A'))
    assert moves(world) == ['', '0', '', '0']


def test_a_whole_night_fits_in_the_file(world) -> None:
    # Worst lines: two digits of movements all the time.
    world.norm = lambda second: 1.2 if int(second * 10) % 30 == 0 else 1.0
    world.run(12 * HOUR + 60, (5, 'A'), step_ms=99)
    assert len(world.rows()) >= 12 * 60
    assert len(cells(world.rows()[-1])[2]) == 2
    assert len(Disk.data.encode()) < 16000
    assert 'Fichier plein' not in [texts[0] for _, texts in world.pages if texts]


# --- the silent sensor


def test_a_silent_sensor_gives_empty_cells_and_not_0(world) -> None:
    world.norm = lambda second: NAN
    world.run(140, (10, 'A'))
    assert world.rows() == ['0;0;;', '60;0;;', '120;0;;']
    page = world.page(9)
    assert page[:2] == ['Agitation', '--']  # neither at rest nor moving
    assert page[3] == 'Capteur muet'


def test_a_sensor_silent_for_most_of_a_minute_then_back(world) -> None:
    world.norm = lambda second: NAN if 70 <= second < 115 else 1.0
    world.run(190, (5, 'A'), (100, 'B'))
    assert moves(world) == ['', '0', '', '0']
    assert world.page(102)[0] == 'Agitation'
    assert world.page(102)[3] == 'Capteur muet'


def test_a_sensor_silent_for_a_moment_keeps_the_minute(world) -> None:
    shock = shocks(50)
    world.norm = lambda second: NAN if 20 <= second < 35 else shock(second)
    world.run(70, (5, 'A'))
    assert moves(world)[1] == '1'


# --- the screen


def test_the_deviation_is_live_before_the_start(world) -> None:
    world.norm = shocks(10, 20, size=0.12)
    world.run(30)
    seen = [texts for at, texts in world.pages if 10 <= at < 13]
    assert any(texts[0] == 'Mouvement' and texts[1] in ('0.119', '0.120') for texts in seen)
    page = world.page(18)
    assert page[0] == 'Repos'
    assert page[2:] == ['g', 'Seuil 0.05 g', 'A : démarrer']
    assert Disk.lines() == [HEADER]


def test_the_page_turns_black_after_the_start_and_stays_black(world) -> None:
    world.norm = lambda second: NAN if 600 < second < 900 else shocks(1000, 2000)(second)
    world.run(2 * HOUR, (5, 'A'), step_ms=200)
    assert world.page(30) != BLACK
    assert world.page(37) == BLACK
    assert not lit(world, 37)


def test_the_page_stays_lit_before_the_start_and_during_a_pause(world) -> None:
    world.run(400, (200, 'A'), (210, 'A'))
    assert world.page(199)[4] == 'A : démarrer'
    assert world.page(399)[4] == 'A : reprendre'


@pytest.mark.parametrize('button', ['A', 'B'])
def test_a_press_lights_the_page_and_does_nothing_else(world, button) -> None:
    world.norm = shocks(290)
    world.run(500, (5, 'A'), (300, button))
    page = world.page(302)
    assert page[3:] == ['1 mouvement', '4 min']
    assert world.page(335) == BLACK  # again after a while
    assert [int(cells(row)[0]) for row in world.rows()] == list(range(0, 481, 60))


def test_the_morning_page_gives_the_total_of_the_night(world) -> None:
    world.norm = shocks(20, 100, 110, 400)
    world.run(1300, (5, 'A'), (1200, 'B'))
    assert moves(world)[-1] == '0'  # the last minutes are calm
    assert world.page(1202)[3:] == ['4 mouvements', '19 min']


def test_the_total_drops_the_minute_of_a_pause_like_the_file(world) -> None:
    world.norm = shocks(20, 80)
    world.run(300, (5, 'A'), (90, 'B'), (91, 'A'), (120, 'A'), (250, 'B'))
    assert sum(int(move) for move in moves(world) if move) == 1
    assert world.page(252)[3] == '1 mouvement'


def test_a_total_above_999_still_fits(world) -> None:
    world.norm = lambda second: 1.2 if int(second * 10) % 30 == 0 else 1.0
    world.run(2 * HOUR, (5, 'A'), (2 * HOUR - 10, 'B'), step_ms=99)
    assert world.page(2 * HOUR - 5)[3].startswith('Total : ')


def test_a_second_press_on_a_makes_the_pause(world) -> None:
    world.run(500, (5, 'A'), (300, 'A'), (303, 'A'))
    assert world.page(499)[4] == 'A : reprendre'
    assert len(world.rows()) == 5


def test_a_press_on_a_while_b_is_read_makes_no_pause(world) -> None:
    world.late = (300, 'B')
    world.run(500, (5, 'A'))
    assert world.page(302)[4] == '4 min'
    assert len(world.rows()) == 9


def test_a_press_just_after_a_is_read_makes_no_pause(world) -> None:
    # A pressed after the program reads it: it waits for the next turn, and only lights the page.
    world.late = (300, 'A')
    world.run(500, (5, 'A'))
    assert world.page(302)[4] == '4 min'
    assert world.page(450) == BLACK
    assert len(world.rows()) == 9


def test_a_is_read_once_a_turn(world) -> None:
    # Two readings in a turn leave a moment when a press on a black page makes a pause.
    world.reads = []
    world.run(100, (5, 'A'))
    reads = [turn for turn in world.reads if turn]  # suivi.py reads it too, before the first turn
    assert len(reads) > 100
    assert len(reads) == len(set(reads))


def test_b_on_a_lit_page_keeps_it_longer(world) -> None:
    world.run(200, (5, 'A'), (25, 'B'))
    assert world.page(50) != BLACK
    assert world.page(57) == BLACK
    assert not lit(world, 57)


# --- the disk


def test_refused_then_lost_lines_do_not_light_the_room(world) -> None:
    world.run(
        HOUR,
        (5, 'A'),
        (70, lambda: setattr(Disk, 'fail_after', 0)),
        (HOUR / 2, lambda: setattr(Disk, 'fail_after', None)),
        (HOUR - 10, 'B'),
        step_ms=200,
    )
    assert not lit(world, 40, HOUR - 11)
    assert world.page(HOUR - 1)[0].endswith((' perdue', ' perdues'))  # told on demand


def test_waiting_lines_are_told(world) -> None:
    world.run(75, (5, 'A'), (50, lambda: setattr(Disk, 'fail_after', 0)), (70, 'B'))
    assert world.page(74)[0] == '1 en attente'


def test_the_message_of_a_lost_line_leaves_the_lit_page(world) -> None:
    # The pause puts the lines in the middle of a minute: the duration does not redraw the page.
    refuse = lambda: setattr(Disk, 'fail_after', 0)  # noqa: E731
    world.run(715, (5, 'A'), (25, 'A'), (45, 'A'), (50, refuse), (690, 'B'))
    assert ['Relevé', '1', 'ligne perdue', 'Écriture', 'refusée'] in lit(world, 690)
    assert world.page(714)[0] == '10 en attente'


def test_absent_disk_is_told_before_the_start(world) -> None:
    Disk.disk = False
    world.run(100, (60, 'A'))
    assert world.page(50)[0] == 'Non enregistré'
    assert Disk.data == ''


def test_a_file_full_in_the_night_does_not_light_the_room(world) -> None:
    Disk.put(HEADER, *(f'{n * 60 + 10000};0;12;0.123' for n in range(925)))
    assert 15500 < len(Disk.data) < 15900
    world.run(HOUR, (HOUR - 10, 'A'), step_ms=200)
    assert 15800 < len(Disk.data) <= 16000
    assert not lit(world, 120, HOUR - 11)
    assert {texts[0] for texts in lit(world, HOUR - 10)} == {'Fichier plein'}


def test_a_file_full_during_a_pause_can_be_read(world) -> None:
    Disk.put(HEADER, *(f'{n * 60 + 10000};0;12;0.123' for n in range(933)))
    assert 15870 < len(Disk.data) < 15900
    world.run(
        900,
        (85, lambda: setattr(Disk, 'fail_after', 0)),
        (400, 'B'),
        (405, 'A'),
        (406, lambda: setattr(Disk, 'fail_after', None)),
    )
    full = [at for at, texts in world.pages if texts and texts[0] == 'Fichier plein']
    black = [at for at, texts in world.pages if texts == BLACK and at > 405]
    assert full[0] > 440  # more than 30 s after the last press
    assert 29 < black[0] - full[0] < 32
    assert len(black) == 1


def test_a_on_the_page_of_a_full_file_does_not_light_it_again_later(world) -> None:
    Disk.put(HEADER, *(f'{n * 60 + 10000};0;12;0.123' for n in range(925)))
    world.run(HOUR, (HOUR - 100, 'B'), (HOUR - 90, 'A'), step_ms=200)
    assert world.page(HOUR - 65)[0] == 'Fichier plein'  # A keeps it longer
    assert world.page(HOUR - 55) == BLACK
    assert not lit(world, HOUR - 55)


def test_a_file_full_at_the_start_keeps_its_message(world) -> None:
    Disk.put(HEADER, *(f'{n * 60 + 10000};0;12;0.123' for n in range(935)))
    assert 15900 < len(Disk.data) <= 16000
    world.run(300, (10, 'A'))
    assert world.page(299)[0] == 'Fichier plein'


def test_after_a_power_cut_the_recording_goes_on_alone_then_turns_black(world) -> None:
    Disk.put(HEADER, '0;0;;', '60;0;2;0.150')
    world.run(200)
    page = [texts for _, texts in world.pages if texts and texts[0] == 'Repos'][0]
    assert page[3] == 'A : attendre'
    assert page[4].startswith('Reprise : ')
    assert world.rows()[2:4] == ['61;1;;', '121;1;0;0.000']
    assert not lit(world, 80)


def test_a_during_the_countdown_waits_for_another_press(world) -> None:
    Disk.put(HEADER, '0;0;;', '60;0;2;0.150')
    world.run(200, (10, 'A'), (100, 'A'))
    assert world.page(99)[4] == 'A : reprendre'
    assert world.rows()[2:] == ['61;1;;', '121;1;0;0.000']
