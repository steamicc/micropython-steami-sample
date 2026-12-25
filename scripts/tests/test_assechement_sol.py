# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/assechement-sol/main.py, on the real suivi.py and releve.py, with the
fakes and the virtual clock of test_suivi.py (ticks_ms() wraps after 45 s in every test)."""

from __future__ import annotations

import ast
import re
import sys
import time
import types

import pytest
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock
from test_suivi import suivi as suivi  # the fixture that installs the fakes

FOLDER = ROOT / 'examples' / 'exao' / 'assechement-sol'
MAIN = FOLDER / 'main.py'
HEADER = 'temps_s;reprise;humidite_sol_pct;temperature_c;humidite_air_pct'
MAX_LINE = 14  # characters per title or subtitle line, as in test_temps_reaction.py
MODULE_TEXTS = ('A : sans fichier', 'Écriture refusée')
# The names given by `chip()`, for each driver of `Steami`.
CHIPS = {'bme280': 'BME280', 'wsen_hids': 'WSEN-HIDS', 'wsen_pads': 'WSEN-PADS'}


class Stop(Exception):
    """Ends the simulated program."""


class World:
    soil = 45.32
    air = {'temperature': 24.7, 'humidity': 38.0}
    probe = True  # the Moisture Sensor is plugged in
    false_zeros = 0  # reads that give 0 before the first measure, as a module that wakes up slowly
    board = True  # the sensors of the board answer
    chip = CHIPS['bme280']
    offset = 0.0  # the correction kept by the board


class MoistureSensor:
    def moisture(self):
        if not World.probe:
            return NAN
        if World.false_zeros:
            World.false_zeros -= 1
            return 0.0
        return World.soil


class Driver:
    def set_temp_offset(self, offset_c):
        World.offset = offset_c


def driver_of(chip):
    """As `Steami.bme280()`: None for a chip that is not there."""
    return lambda: Driver() if World.board and chip == World.chip else None


def sensor(name):
    class Fake:
        def begin(self):
            return World.board

        def chip(self):
            return World.chip if World.board else ''

        def read(self):
            if not World.board:
                return NAN
            return World.air[name] + (World.offset if name == 'temperature' else 0.0)

    return Fake


class Screen(FakeScreen):
    """Keeps every page with its time, and refuses the texts the round screen would cut."""

    pages: list[tuple[float, list[str]]] = []

    def begin(self):
        return True

    def title(self, text):
        assert len(text) <= MAX_LINE, text
        super().title(text)

    def value(self, text, unit=None):
        super().value(f'{text} {unit}' if unit else text)

    def subtitle(self, *texts):
        assert len(texts) <= 2
        for text in texts:
            assert len(text) <= MAX_LINE or text in MODULE_TEXTS, text
        super().subtitle(*texts)

    def show(self):
        Screen.pages.append((Clock.ms, list(self._current)))


@pytest.fixture
def run(suivi, monkeypatch):
    """Runs the program for `seconds`; `events` are (second, function or button name).

    `step_ms`: each pause of the program lasts at least this, to go faster.
    """
    steami = sys.modules['steami']
    steami.Screen = Screen
    steami.Chip = types.SimpleNamespace(**{name.upper(): chip for name, chip in CHIPS.items()})
    steami.Temperature = sensor('temperature')
    steami.Humidity = sensor('humidity')
    for name, chip in CHIPS.items():
        setattr(steami.Steami, name, driver_of(chip))
    jacdac = types.ModuleType('jacdac')
    jacdac.MoistureSensor = MoistureSensor
    monkeypatch.setitem(sys.modules, 'jacdac', jacdac)
    monkeypatch.setattr(World, 'air', dict(World.air))
    for name in ('soil', 'probe', 'false_zeros', 'board', 'chip', 'offset'):
        monkeypatch.setattr(World, name, getattr(World, name))

    def go(seconds, *events, step_ms=0, **constants):
        Screen.pages = []
        start = Clock.ms
        todo = sorted(events, key=lambda event: event[0])

        def sleep_ms(ms):
            Clock.ms += max(ms, step_ms)
            while todo and Clock.ms - start >= todo[0][0] * 1000:
                action = todo.pop(0)[1]
                if callable(action):
                    action()
                else:
                    FakeButtons.pending.append(action)
            if Clock.ms - start >= seconds * 1000:
                raise Stop

        monkeypatch.setattr(time, 'sleep_ms', sleep_ms)
        source = MAIN.read_text(encoding='utf-8')
        for name, value in constants.items():
            source, count = re.subn(rf'(?m)^{name} = \S+', f'{name} = {value}', source)
            assert count == 1
        space = {'__name__': '__main__'}
        with pytest.raises(Stop):
            exec(compile(source, str(MAIN), 'exec'), space)
        return space

    return go


def change(**values):
    def apply():
        for name, value in values.items():
            setattr(World, name, value)

    return apply


def rows():
    return [line for line in Disk.lines()[1:] if line]


def soils():
    return [row.split(';')[2] for row in rows()]


def last_page():
    return Screen.pages[-1][1]


def test_nothing_is_written_before_a(run) -> None:
    run(700)
    assert Disk.lines()[0] == HEADER
    assert rows() == []
    assert last_page() == ['Humidité sol', '45.3 %', 'Air : 20.0 °C', 'A : démarrer']


def test_a_line_at_once_then_every_ten_minutes(run) -> None:
    run(1300, (30, 'A'), (300, change(soil=44.0)), (900, change(soil=42.55)))
    assert rows() == ['0;0;45.3;20.0;50.6', '600;0;44.0;20.0;50.6', '1200;0;42.5;20.0;50.6']


def test_a_line_holds_a_new_measure_not_the_one_of_the_screen(run) -> None:
    run(3, (0, 'A'), (0.9, change(soil=30.0)), PERIODE_S=1)
    assert soils()[:2] == ['45.3', '30.0']


def test_the_period_is_a_setting(run) -> None:
    run(200, (30, 'A'), PERIODE_S=60)
    assert [row.split(';')[0] for row in rows()] == ['0', '60', '120']


def test_elapsed_time_and_air_are_on_the_screen(run) -> None:
    run(30 + 3600 + 5 * 60 + 5, (30, 'A'), step_ms=100)
    assert last_page() == ['Humidité sol', '45.3 %', 'Air : 20.0 °C', '1 h 05 min']


@pytest.mark.parametrize('soil', [0.0, 100.0])
def test_the_ends_of_the_scale_are_measures(run, soil) -> None:
    World.soil = soil
    run(40, (30, 'A'))
    assert soils() == [f'{soil:.1f}']
    assert last_page()[1] == f'{soil:.1f} %'


def test_without_the_module_the_air_is_still_recorded(run) -> None:
    World.probe = False
    run(40, (30, 'A'))
    assert rows() == ['0;0;;20.0;50.6']
    assert last_page()[:3] == ['Capteur absent', '--', 'Air : 20.0 °C']


def test_the_module_unplugged_then_back(run) -> None:
    run(1300, (30, 'A'), (300, change(probe=False)), (900, change(probe=True, soil=40.0)))
    assert soils() == ['45.3', '', '40.0']
    assert any(page[:2] == ['Capteur absent', '--'] for _, page in Screen.pages)
    assert last_page()[:2] == ['Humidité sol', '40.0 %']


def test_a_module_that_restarts_does_not_empty_the_cell(run) -> None:
    # Silent for 3 s around the second line (30 s + 600 s).
    run(700, (30, 'A'), (628, change(probe=False)), (631, change(probe=True)))
    assert soils() == ['45.3', '45.3']
    assert all(page[0] != 'Capteur absent' for _, page in Screen.pages)


def test_an_old_measure_is_not_written_for_long(run) -> None:
    # Unplugged 10 s before the second line (30 s + 600 s).
    run(700, (30, 'A'), (620, change(probe=False)))
    assert soils() == ['45.3', '']


def test_a_module_that_wakes_up_does_not_show_a_false_zero(run) -> None:
    World.false_zeros = 1
    run(60, (30, change(probe=False)), (45, change(probe=True, false_zeros=1)))
    assert last_page()[1] == '45.3 %'
    assert all(page[1] != '0.0 %' for _, page in Screen.pages)


def test_a_module_that_wakes_up_does_not_write_a_false_zero(run) -> None:
    # Plugged in again just before the third line: the line gets the first read.
    run(
        20,
        (0, 'A'),
        (4, change(probe=False)),
        (15.3, change(probe=True, false_zeros=1)),
        PERIODE_S=5,
    )
    assert soils() == ['45.3', '45.3', '', '']  # unknown, not dry
    assert last_page()[1] == '45.3 %'


def test_a_module_that_restarts_unseen_does_not_write_a_false_zero(run) -> None:
    # No nan between the last measure and the 0.
    run(12, (0, 'A'), (10.3, change(false_zeros=1)), PERIODE_S=5)
    assert soils() == ['45.3', '45.3', '45.3']


def test_an_old_measure_does_not_come_back_after_two_weeks(run) -> None:
    # ticks_diff() is wrong beyond 6 days.
    run(14 * 86400, (30, change(probe=False)), step_ms=5000)
    gone = [page[1] for ms, page in Screen.pages]
    assert gone[-1] == '--'
    assert '45.3 %' not in gone[gone.index('--') :]


def test_the_silent_sensor_of_the_board_leaves_empty_cells(run) -> None:
    World.board = False
    run(40, (30, 'A'))
    assert rows() == ['0;0;45.3;;']
    assert last_page()[:3] == ['Humidité sol', '45.3 %', 'Air : --']


def test_the_gap_of_the_board_is_a_setting(run) -> None:
    run(40, (30, 'A'), ECART_C='0')
    assert rows() == ['0;0;45.3;24.7;38.0']


@pytest.mark.parametrize('chip', CHIPS.values())
def test_the_correction_kept_by_the_board_is_not_added(run, chip) -> None:
    World.chip = chip
    World.offset = -4.7
    run(40, (30, 'A'))
    assert rows() == ['0;0;45.3;20.0;50.6']


def test_the_humidity_of_the_air(run) -> None:
    humidite_corrigee = run(1)['humidite_corrigee']
    assert humidite_corrigee(38.0, 21.0, 21.0) == pytest.approx(38.0)
    assert humidite_corrigee(38.0, 24.7, 20.0) == pytest.approx(50, abs=1)
    assert humidite_corrigee(90.0, 24.7, 20.0) == 100
    missing = humidite_corrigee(38.0, NAN, NAN)
    assert missing != missing


def test_a_pauses_then_goes_on(run) -> None:
    run(2000, (30, 'A'), (100, 'A'), (900, 'A'))
    assert any(page[-1] == 'A : reprendre' for _, page in Screen.pages)
    times = [int(row.split(';')[0]) for row in rows()]
    assert times[0] == 0
    assert 869 <= times[1] <= 871  # the missed deadline, at once
    assert times[2:] == [1200, 1800]


def test_the_recording_goes_on_alone_after_a_power_cut(run) -> None:
    Disk.put(HEADER, '600;0;45.3;20.0;50.6')
    run(60)
    texts = [text for _, page in Screen.pages for text in page]
    assert 'Reprise : 30 s' in texts
    assert 'A : attendre' in texts
    assert rows()[-1] == '601;1;45.3;20.0;50.6'


def test_refused_lines_are_told_then_written(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(2600, (30, 'A'), (700, lambda: setattr(Disk, 'fail_after', None)))
    assert any(page[0] == '2 en attente' for _, page in Screen.pages)
    assert [row.split(';')[0] for row in rows()][:3] == ['0', '600', '1200']
    assert last_page()[0] == 'Humidité sol'


def test_a_lost_line_stays_on_the_screen(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    back = (6300, lambda: setattr(Disk, 'fail_after', None))
    run(6500, (30, 'A'), back, (6400, 'A'))
    assert last_page()[0] == '1 perdue'
    assert len(rows()) == 10


def test_the_screen_comes_back_after_each_lost_line(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(200, (30, 'A'), PERIODE_S=5)
    texts = [page for _, page in Screen.pages]
    lost = [i for i, page in enumerate(texts) if 'Écriture refusée' in page]
    assert len(lost) > 5
    assert all(texts[i + 1][0] == '10 en attente' for i in lost[:-1])


def test_no_disk_is_told_as_long_as_it_lasts(run) -> None:
    Disk.disk = False
    run(300, (200, 'A'))
    assert last_page()[0] == 'Sans fichier'


def test_full_file_keeps_the_message_of_the_module(run) -> None:
    sys.modules['releve']._MAX_BYTES = 250
    run(10_000, (30, 'A'), step_ms=100)
    full = [i for i, (_, page) in enumerate(Screen.pages) if page[0] == 'Fichier plein']
    assert full
    assert all(page[0] == 'Fichier plein' for _, page in Screen.pages[full[0] :])
    assert len(Disk.data) <= 250


@pytest.mark.parametrize(('period', 'days'), [(600, 3.5), (1800, 11)])
def test_the_longest_lines_fit_for_the_days_told(run, period, days) -> None:
    # Written by the program itself, after a power cut on the twelfth day.
    World.soil = 100.0
    World.air.update(temperature=-5.8, humidity=70.0)
    Disk.put(HEADER, '1000000;0;;;')
    run(60, PERIODE_S=period)
    longest = rows()[-1]
    assert re.fullmatch(r'1000001;1;100\.0;-10\.5;100\.0', longest)
    room = sys.modules['releve']._MAX_BYTES - len(HEADER) - 1
    assert room // (len(longest) + 1) * period >= days * 86400


@pytest.mark.parametrize(
    'advice',
    [
        "deux terres différentes se comparent par la masse d'eau perdue, jamais par le « % »",
        'choisir avant le premier essai ce qui marque la fin',
        'Si la durée du séchage est inconnue, mettre PERIODE_S à 1800',
        "hors du courant d'air du ventilateur",
        'eau restante = masse du jour - première masse',
        'le temps repart de la dernière ligne écrite',
    ],
)
def test_the_method_is_in_the_documentation(advice) -> None:
    # The docstring is the only guide of the experiment: these points change its conclusion.
    text = ' '.join(ast.get_docstring(ast.parse(MAIN.read_text(encoding='utf-8'))).split())
    assert advice in text


def test_the_program_stays_small() -> None:
    # main.py alone in 12 288 bytes; with suivi.py and releve.py, more than the 24 576 bytes that
    # the « Essayer » button of the wiki accepts: its page needs `norun`, as for confort-pieces.
    assert MAIN.stat().st_size <= 12288
