# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/chambre-nuit/main.py, on its real copies of releve.py and suivi.py."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_confort_pieces import CHIPS, Sensor, driver_of, sensor
from test_niveau_sonore import MAX_LINE, START_MS, Stop, World, make_microphone
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock, FakeSteami, Flash, PrimedButtons, SlowUsbFile

FOLDER = ROOT / 'examples' / 'exao' / 'chambre-nuit'
HEADER = 'temps_s;reprise;lumiere_pct;niveau_db;max_db;temperature_c;humidite_pct'
AIR = '20.0;50.6'  # 24.7 °C and 38 % read by the warm board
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
    Sensor.values = {'temperature': 24.7, 'humidity': 38.0}
    Sensor.present = True
    Sensor.release_chip = CHIPS['bme280']
    Sensor.stored = Sensor.applied = (1.0, 0.0)
    world = World()
    world.light = lambda second: 12.5  # percent at a time, or nan without the module
    world.light_reads = []
    world.step_ms = 0  # each pause of the program lasts at least this, to go faster

    class Buttons(PrimedButtons):
        def is_pressed(self, name):
            world.tick()
            return super().is_pressed(name)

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
        """The first use searches the bus for 0.6 s; a mute module answers after 30 ms."""

        def light_level(self):
            if not world.light_reads:
                world.order.append('jacdac')
                Clock.sleep_ms(600)
            world.light_reads.append(world.now())
            Clock.sleep_ms(13)
            return world.light(world.now())

    steami = types.ModuleType('steami')
    steami.UsbFile = SlowUsbFile
    steami.Buttons = Buttons
    steami.Screen = Screen
    steami.Microphone = make_microphone(world)
    steami.Steami = FakeSteami()
    steami.Chip = types.SimpleNamespace(**{name.upper(): chip for name, chip in CHIPS.items()})
    steami.Temperature = sensor('temperature')
    steami.Humidity = sensor('humidity')
    for name, chip in CHIPS.items():
        setattr(steami.Steami, name, driver_of(chip))
    jacdac = types.ModuleType('jacdac')
    jacdac.LightSensor = LightSensor
    monkeypatch.setitem(sys.modules, 'steami', steami)
    monkeypatch.setitem(sys.modules, 'jacdac', jacdac)
    for name in ('ticks_ms', 'ticks_diff'):
        monkeypatch.setattr(time, name, getattr(Clock, name), raising=False)

    def sleep_ms(ms):
        Clock.sleep_ms(max(ms, world.step_ms))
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


def cells(row):
    values = row.split(';')
    assert len(values) == HEADER.count(';') + 1
    return values


def lit(world, start, end=float('inf')):
    """The pages with a text shown between two times."""
    return [texts for at, texts in world.pages if start <= at < end and texts != BLACK]


# --- the file


def test_one_line_every_two_minutes_with_the_four_measures(world) -> None:
    world.run(250, (5, 'A'))
    assert Disk.name == ('CHAMBRE', 'CSV')
    assert Disk.lines()[0] == HEADER
    assert world.rows() == [
        f'0;0;12.5000;;;{AIR}',  # the start: no second of sound yet
        f'120;0;12.5000;60.0;60.0;{AIR}',
        f'240;0;12.5000;60.0;60.0;{AIR}',
    ]


def test_the_screen_then_the_microphone_then_jacdac_take_their_memory(world) -> None:
    world.run(5)
    assert world.order[:3] == ['ecran', 'micro', 'jacdac']


def test_a_very_low_light_is_not_written_as_zero(world) -> None:
    world.light = lambda second: 100 / 65535  # one step of the module
    world.run(130, (5, 'A'))
    assert [cells(row)[2] for row in world.rows()] == ['0.0015', '0.0015']


def test_the_light_is_the_mean_of_the_period(world) -> None:
    world.light = lambda second: 40.0 if second >= 65 else 20.0  # half of the period each
    world.run(250, (5, 'A'))
    rows = world.rows()
    assert float(cells(rows[1])[2]) == pytest.approx(30, abs=1)
    assert cells(rows[2])[2] == '40.0000'  # the mean starts again at each line


def test_the_light_before_the_start_is_not_counted(world) -> None:
    world.light = lambda second: 90.0 if second < 5 else 10.0
    world.run(130, (5, 'A'))
    assert [cells(row)[2] for row in world.rows()] == ['10.0000', '10.0000']


def test_the_sound_averages_the_energy_and_keeps_the_loudest_second(world) -> None:
    world.sound = lambda second: 80.0 if second >= 65 else 60.0
    world.run(130, (5, 'A'))
    level, loudest = cells(world.rows()[1])[3:5]
    assert float(level) == pytest.approx(77.0, abs=0.2)
    assert loudest == '80.0'


def test_less_than_half_of_the_sound_gives_empty_cells(world) -> None:
    world.mute = lambda second: 10 <= second < 100
    world.run(250, (5, 'A'))
    assert cells(world.rows()[1])[2:] == ['12.5000', '', '', '20.0', '50.6']
    assert cells(world.rows()[2])[3:5] == ['60.0', '60.0']


def test_the_light_is_read_every_five_seconds(world) -> None:
    world.run(125, (5, 'A'))
    assert 23 <= len([at for at in world.light_reads if 5.5 <= at < 125]) <= 24


@pytest.mark.parametrize(('silent_from', 'cell'), [(45, ''), (85, '60.0')])
def test_the_sound_needs_half_of_the_period(world, silent_from, cell) -> None:
    world.mute = lambda second: second >= silent_from  # a third, then two thirds heard
    world.run(130, (5, 'A'))
    assert cells(world.rows()[1])[3:5] == [cell, cell]


@pytest.mark.parametrize('start', [5.5, 5.9])  # that second ends after, or in, the write
def test_the_sound_before_the_start_is_not_counted(world, start) -> None:
    world.sound = lambda second: 90.0 if second < start else 50.0
    world.run(130, (start, 'A'))
    assert cells(world.rows()[1])[3:5] == ['50.0', '50.0']


def test_a_pause_drops_the_period_and_a_whole_one_follows(world) -> None:
    world.sound = lambda second: 90.0 if 200 <= second < 230 else 50.0
    world.run(370, (5, 'A'), (220, 'B'), (230, 'A'), (240, 'A'))
    rows = [cells(row) for row in world.rows()]
    assert [int(row[0]) for row in rows] == [0, 120, 235, 355]
    assert rows[2][3:5] == ['', '']
    assert rows[3][3:5] == ['50.0', '50.0']


@pytest.mark.parametrize('stored', [(1.0, 0.0), (1.02, -5.0)])
def test_a_stored_calibration_is_not_added_to_the_offset(world, stored) -> None:
    Sensor.stored = stored
    world.run(20, (5, 'A'))
    assert world.rows() == [f'0;0;12.5000;;;{AIR}']


def test_a_whole_night_fits_in_the_file(world) -> None:
    world.light = lambda second: 100.0  # the longest lines
    SlowUsbFile.write_ms = 2000
    world.run(14 * HOUR, (5, 'A'), step_ms=1000)
    rows = world.rows()
    assert [int(cells(row)[0]) for row in rows[:3]] == [0, 120, 240]
    assert len(rows) >= 14 * 30
    assert len(Disk.data) <= 16000
    assert not [texts for _, texts in world.pages if 'Fichier plein' in texts]


# --- the Light Sensor


def test_without_the_module_the_rest_is_recorded_and_the_screen_says_it(world) -> None:
    world.light = lambda second: NAN
    world.run(135, (10, 'A'))
    assert world.page(9)[1:3] == ['--', 'pas de module']
    assert world.rows() == [f'0;0;;;;{AIR}', f'120;0;;60.0;60.0;{AIR}']


def test_the_module_unplugged_in_the_night_comes_back_alone(world) -> None:
    world.light = lambda second: NAN if 120 <= second < 380 else 12.5
    world.run(620, (5, 'A'))
    assert [cells(row)[2] for row in world.rows()] == [
        '12.5000',
        '12.5000',  # the readings made before the module went away
        '',
        '',
        '12.5000',
        '12.5000',
    ]
    assert all(cells(row)[3] == '60.0' for row in world.rows()[1:])
    assert not lit(world, 40)  # the fault does not light the room


def test_the_first_search_of_the_module_does_not_lose_a_press(world) -> None:
    world.run(20, (1.5, 'A'), (5, 'A'))
    assert len(world.rows()) == 1


# --- the screen


def test_the_page_shows_the_light_the_sound_and_the_temperature(world) -> None:
    world.run(20, (10, 'A'))
    assert world.page(9) == ['Chambre', '12.5', '%', '60 dB 20.0 °C', 'A : démarrer']
    assert world.page(18)[4] == '0 min'


@pytest.mark.parametrize(
    ('light', 'text'),
    [(0.0, '0'), (100 / 65535, '0.0015'), (0.2, '0.2000'), (3.14159, '3.1'), (100.0, '100.0')],
)
def test_the_screen_tells_a_very_low_light_from_the_dark(world, light, text) -> None:
    world.light = lambda second: light
    world.run(5)
    assert world.page(4)[1:3] == [text, '%']


def test_the_page_turns_black_after_the_start_and_stays_black(world) -> None:
    world.run(2 * HOUR, (5, 'A'), step_ms=200)
    assert world.page(30) != BLACK
    assert world.page(37) == BLACK
    assert not lit(world, 37)
    assert len(world.rows()) == 60


def test_the_page_stays_lit_before_the_start_and_during_a_pause(world) -> None:
    world.run(400, (200, 'A'), (210, 'A'))
    assert world.page(199)[4] == 'A : démarrer'
    assert world.page(399)[4] == 'A : reprendre'


@pytest.mark.parametrize('button', ['A', 'B'])
def test_a_press_lights_the_page_and_does_nothing_else(world, button) -> None:
    world.run(500, (5, 'A'), (300, button))
    page = world.page(302)
    assert page[4] == '4 min'
    assert world.page(335) == BLACK  # again after a while
    assert [int(cells(row)[0]) for row in world.rows()] == [0, 120, 240, 360, 480]


def test_a_press_in_the_same_minute_draws_the_page_again(world) -> None:
    world.run(50, (5, 'A'), (40, 'B'))
    assert world.page(39) == BLACK
    assert world.page(42) == ['Chambre', '12.5', '%', '60 dB 20.0 °C', '0 min']


def test_a_second_press_on_a_makes_the_pause(world) -> None:
    world.run(500, (5, 'A'), (300, 'A'), (305, 'A'))
    assert world.page(499)[4] == 'A : reprendre'
    assert [int(cells(row)[0]) for row in world.rows()] == [0, 120, 240]


def test_b_on_a_lit_page_keeps_it_longer_and_does_nothing_later(world) -> None:
    world.run(300, (5, 'A'), (25, 'B'))
    assert world.page(50) != BLACK
    assert world.page(57) == BLACK
    assert not lit(world, 57)


def test_a_press_during_a_write_lights_the_page_only(world) -> None:
    SlowUsbFile.write_ms = 2000
    world.run(300, (5, 'A'), (126.5, 'A'))
    assert world.page(130)[4] == '2 min'
    assert len(world.rows()) == 3


def test_a_press_just_after_a_is_read_makes_no_pause(world) -> None:
    # It waits for the next turn, and only lights the page.
    reads = []

    def late_press():
        prime = PrimedButtons.was_pressed

        def was_pressed(self, name):
            if not reads and name == 'A':
                reads.append(1)
                found = prime(self, name)
                FakeButtons.pending.append('A')
                return found
            return prime(self, name)

        PrimedButtons.was_pressed = was_pressed

    original = PrimedButtons.was_pressed
    try:
        world.run(200, (5, 'A'), (100, late_press))
    finally:
        PrimedButtons.was_pressed = original
    assert reads
    assert world.page(102)[4] == '1 min'
    assert world.page(199) == BLACK
    world_rows = [row.split(';')[0] for row in world.rows()]
    assert world_rows == ['0', '120']


# --- the faults


def test_a_silent_microphone_is_told_and_tried_again(world) -> None:
    world.mute = lambda second: second < 10
    world.run(20)
    assert world.page(9)[3] == 'Micro muet'
    assert world.page(18)[3] == '60 dB 20.0 °C'


def test_a_silent_thermometer_is_told_and_gives_empty_cells(world) -> None:
    Sensor.present = False
    world.run(135, (10, 'A'))
    assert world.page(9)[3] == 'Capteur muet'
    assert world.rows()[1] == '120;0;12.5000;60.0;60.0;;'


def test_both_silent_sensors_are_told(world) -> None:
    Sensor.present = False
    world.mute = lambda second: True
    world.run(15, (10, 'A'))
    assert world.page(9)[3] == 'Son, T° muets'


def test_refused_then_lost_lines_do_not_light_the_room(world) -> None:
    world.run(
        2 * HOUR,
        (5, 'A'),
        (60, lambda: setattr(Disk, 'fail_after', 0)),
        (HOUR, lambda: setattr(Disk, 'fail_after', None)),
        (2 * HOUR - 10, 'B'),
        step_ms=200,
    )
    assert not lit(world, 40, 2 * HOUR - 11)
    assert world.page(2 * HOUR - 1)[0].endswith((' perdue', ' perdues'))  # told on demand


def test_waiting_lines_are_told(world) -> None:
    world.run(140, (5, 'A'), (60, lambda: setattr(Disk, 'fail_after', 0)), (130, 'B'))
    assert world.page(139)[0] == '1 en attente'


def test_absent_disk_is_told_before_the_start(world) -> None:
    Disk.disk = False
    world.run(100, (60, 'A'))
    assert world.page(50)[0] == 'Non enregistré'
    assert Disk.data == ''


def full_file():
    Disk.put(HEADER, *(f'{n * 120};0;0.0015;40.0;45.0;{AIR}' for n in range(454)))
    assert 15500 < len(Disk.data) < 15900


def test_a_file_full_in_the_night_does_not_light_the_room(world) -> None:
    full_file()
    world.run(2 * HOUR, (2 * HOUR - 10, 'A'), step_ms=200)
    assert len(Disk.data) <= 16000
    assert not lit(world, 120, 2 * HOUR - 11)
    assert {texts[0] for texts in lit(world, 2 * HOUR - 10)} == {'Fichier plein'}


def test_a_press_on_a_full_file_page_is_not_kept_for_later(world) -> None:
    full_file()
    world.run(HOUR, (1800, 'A'), (1810, 'A'), step_ms=200)
    assert world.page(1838)[0] == 'Fichier plein'  # the second press keeps it longer
    assert not lit(world, 1842)


def test_a_file_full_at_the_start_keeps_its_message(world) -> None:
    Disk.put(HEADER, *(f'{n * 120};0;0.0015;40.0;45.0;{AIR}' for n in range(463)))
    assert len(Disk.data) > 15900
    world.run(300, (10, 'A'))
    assert world.page(299)[0] == 'Fichier plein'


def test_after_a_power_cut_the_recording_goes_on_alone_then_turns_black(world) -> None:
    Disk.put(HEADER, f'0;0;1.0000;;;{AIR}', f'120;0;1.0000;40.0;45.0;{AIR}')
    world.run(300)
    page = [texts for _, texts in world.pages if texts[:1] == ['Chambre']][0]
    assert page[4].startswith('Reprise : ')
    assert world.rows()[2:4] == [f'121;1;12.5000;;;{AIR}', f'241;1;12.5000;60.0;60.0;{AIR}']
    assert not lit(world, 80)


def test_the_microphone_is_stopped_at_the_end(world) -> None:
    world.run(5)
    assert world.mic_ends == 1
