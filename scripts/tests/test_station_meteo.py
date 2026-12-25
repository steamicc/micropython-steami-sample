# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/station-meteo/main.py, on the real suivi.py and releve.py, with the
fakes and the virtual clock of test_suivi.py (ticks_ms() wraps after 45 s in every test)."""

from __future__ import annotations

import re
import sys
import time
import types

import pytest
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock, SlowUsbFile
from test_suivi import suivi as suivi  # the fixture that installs the fakes

FOLDER = ROOT / 'examples' / 'exao' / 'station-meteo'
MAIN = FOLDER / 'main.py'
HEADER = 'temps_s;reprise;temperature_c;humidite_pct;pression_hpa;vent_tr_min;lumiere_pct'
MAX_LINE = 14  # characters per title or subtitle line, as in test_temps_reaction.py
MODULE_TEXTS = ('A : sans fichier', 'Écriture refusée')
ALL = {'env', 'magnet', 'light', 'pressure'}


class Stop(Exception):
    """Ends the simulated program."""


class World:
    present = set(ALL)
    asleep = False  # an Env Sensor that is not awake answers zeros
    values = {'temperature': 12.34, 'humidity': 65.4, 'pressure': 1013.25, 'light': 23.4}
    speed = 0.0  # turns per minute of the anemometer
    show_ms = 0
    light_reads: list[float] = []


def reading(module, name):
    if module not in World.present:
        return NAN
    if module == 'env' and World.asleep:
        return 0.0
    return World.values[name]


class EnvSensor:
    def temperature(self):
        return reading('env', 'temperature')

    def humidity(self):
        return reading('env', 'humidity')


class LightSensor:
    def light_level(self):
        World.light_reads.append(Clock.ms)
        return reading('light', 'light')


class Pressure:
    def read(self):
        return reading('pressure', 'pressure')


class MagnetSensor:
    """As the real one: a latch, so several passages between two calls count as one."""

    def __init__(self):
        self._asked = Clock.ms
        self._turns = 0.0

    def is_connected(self):
        return 'magnet' in World.present

    def was_detected(self):
        before = int(self._turns)
        if self.is_connected():
            self._turns += World.speed * (Clock.ms - self._asked) / 60000
        self._asked = Clock.ms
        return int(self._turns) > before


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
        Clock.ms += World.show_ms
        Screen.pages.append((Clock.ms, list(self._current)))


@pytest.fixture
def run(suivi, monkeypatch):
    """Runs the program for `seconds`; `events` are (second, function or button name).

    `step_ms`: each pause of the program lasts at least this, to go faster.
    """
    steami = sys.modules['steami']
    steami.Screen = Screen
    steami.Pressure = Pressure
    jacdac = types.ModuleType('jacdac')
    for module in (EnvSensor, LightSensor, MagnetSensor):
        setattr(jacdac, module.__name__, module)
    monkeypatch.setitem(sys.modules, 'jacdac', jacdac)
    World.present = set(ALL)
    World.asleep = False
    monkeypatch.setattr(World, 'values', dict(World.values))
    World.speed = 0.0
    World.show_ms = 0
    World.light_reads = []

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


def rows():
    return [line for line in Disk.lines()[1:] if line]


def winds():
    return [row.split(';')[5] for row in rows()]


def last_page():
    return Screen.pages[-1][1]


def plug(*modules):
    return lambda: World.present.update(modules)


def unplug(*modules):
    return lambda: World.present.difference_update(modules)


def turn(speed):
    return lambda: setattr(World, 'speed', speed)


@pytest.fixture
def tours_par_minute(run):
    return run(1)['tours_par_minute']


@pytest.mark.parametrize(
    ('passages', 'ms', 'speed'),
    [(0, 600_000, 0), (300, 600_000, 30), (1, 10_000, 6), (55, 60_000, 55)],
)
def test_turns_per_minute(tours_par_minute, passages, ms, speed) -> None:
    assert tours_par_minute(passages, ms) == pytest.approx(speed)


def test_nothing_watched_gives_no_speed(tours_par_minute) -> None:
    result = tours_par_minute(0, 0)
    assert result != result


def test_several_magnets_share_a_turn(run) -> None:
    space = run(1, AIMANTS_PAR_TOUR=2)
    assert space['tours_par_minute'](300, 600_000) == pytest.approx(15)


def test_the_first_line_is_at_a_then_one_every_ten_minutes(run) -> None:
    run(1300, (30, 'A'))
    assert Disk.name == ('METEO', 'CSV')
    assert Disk.lines()[0] == HEADER
    assert rows() == [
        '0;0;12.3;65.4;1013.2;;23.4',  # no wind yet: it is a mean over the period
        '600;0;12.3;65.4;1013.2;0.0;23.4',
        '1200;0;12.3;65.4;1013.2;0.0;23.4',
    ]


def test_nothing_is_written_before_a(run) -> None:
    run(700)
    assert rows() == []
    assert last_page() == ['Météo', '12.3 °C', '<Température>', 'A : démarrer']


def test_the_wind_is_the_mean_of_the_whole_period(run) -> None:
    # 60 turns per minute during half of the period, then nothing when the line is written.
    run(700, (30, turn(60)), (31, 'A'), (331, turn(0)))
    assert float(winds()[1]) == pytest.approx(30, abs=0.3)


def test_each_line_has_the_wind_of_its_own_period(run) -> None:
    World.speed = 60
    run(1300, (30, 'A'), (630, turn(20)))
    assert [float(w) for w in winds()[1:]] == pytest.approx([60, 20], abs=0.5)


@pytest.mark.parametrize('speed', [5, 47, 143, 300])
def test_slow_pages_and_writes_do_not_lower_the_wind(run, speed) -> None:
    World.speed = speed
    World.show_ms = 400
    SlowUsbFile.write_ms = 5000
    changes = [(s, lambda s=s: World.values.update(light=s % 97)) for s in range(1, 1300, 2)]
    light = World.values['light']
    try:
        run(1300, (30, 'A'), (32, 'RIGHT'), (33, 'RIGHT'), (34, 'RIGHT'), (35, 'RIGHT'), *changes)
    finally:
        World.values['light'] = light
    assert len(Screen.pages) > 300  # the light is on the screen, and changes at each read
    assert [float(w) for w in winds()[1:]] == pytest.approx([speed] * 2, rel=0.03, abs=0.2)


def test_optional_modules_that_are_absent_leave_empty_cells(run, capsys) -> None:
    World.present = {'env', 'pressure'}
    run(1300, (30, 'A'))
    assert rows()[1:] == ['600;0;12.3;65.4;1013.2;;', '1200;0;12.3;65.4;1013.2;;']
    assert len(capsys.readouterr().out.splitlines()) == 4  # the header and three lines
    assert not any('Capteur absent' in page for _, page in Screen.pages)
    assert len(World.light_reads) < 1300 / 2 + 10  # not at each turn of the loop


def test_a_missing_env_sensor_is_told_on_every_page(run) -> None:
    World.present = set()
    run(700, (30, 'A'), (100, 'RIGHT'), (110, 'RIGHT'))
    assert rows() == ['0;0;;;;;', '600;0;;;;;']
    assert last_page()[:3] == ['Capteur absent', '--', '<Pression>']


def test_the_env_sensor_unplugged_then_plugged_back(run) -> None:
    run(1900, (30, 'A'), (300, unplug('env')), (900, plug('env')))
    assert rows()[1] == '600;0;;;1013.2;0.0;23.4'
    assert rows()[2] == '1200;0;12.3;65.4;1013.2;0.0;23.4'
    assert [page for ms, page in Screen.pages if page[1] == '--']
    assert last_page()[:2] == ['Météo', '12.3 °C']
    assert not any('nan' in line for line in Disk.lines())


def test_a_module_that_restarts_at_the_deadline_keeps_its_line(run) -> None:
    run(700, (30, 'A'), (628, unplug('env', 'light')), (632, plug('env', 'light')))
    assert rows()[1] == '600;0;12.3;65.4;1013.2;0.0;23.4'
    assert not any(page[1] == '--' for _, page in Screen.pages)


def test_a_module_absent_for_weeks_does_not_come_back_with_an_old_value(run) -> None:
    # Half a turn of ticks_ms() (6 days): the old value would look recent again.
    run(15 * 86400, (0, 'LEFT'), (100, unplug('light')), step_ms=15_000)
    shown = [page[1] for _, page in Screen.pages if page[2] == '<Lumière>']
    assert shown == ['23.4 %', '--']


def test_a_sleeping_env_sensor_is_not_a_measure(run) -> None:
    World.asleep = True
    run(40, (30, 'A'))
    assert rows() == ['0;0;;;1013.2;;23.4']


def test_the_wind_needs_half_of_the_period(run) -> None:
    World.speed = 60
    run(1300, (30, 'A'), (100, unplug('magnet')), (700, plug('magnet')), (900, unplug('magnet')))
    assert winds() == ['', '', '']
    Disk.data = ''
    World.present = set(ALL)
    run(700, (30, 'A'), (400, unplug('magnet')))
    assert float(winds()[1]) == pytest.approx(60, abs=1)


def test_the_arrows_change_the_quantity(run) -> None:
    World.speed = 60
    run(100, *[(20 + 10 * i, 'RIGHT') for i in range(5)], (95, 'LEFT'))
    shown = []
    for _, page in Screen.pages:
        if page[2].startswith('<') and (not shown or shown[-1] != page[2]):
            shown.append(page[2])
    names = ['<Température>', '<Humidité>', '<Pression>', '<Vent>', '<Lumière>']
    assert shown == [*names, '<Température>', '<Lumière>']
    values = {page[2]: page[1] for _, page in Screen.pages}
    assert values['<Humidité>'] == '65 %'
    assert values['<Pression>'] == '1013.2 hPa'
    assert values['<Vent>'] == '60 tours/min'
    assert values['<Lumière>'] == '23.4 %'


def test_the_wind_on_the_screen_waits_for_a_first_measure(run) -> None:
    World.speed = 60
    run(30, (0, 'LEFT'), (1, 'LEFT'))
    seen = [page[1] for _, page in Screen.pages if page[2] == '<Vent>']
    assert seen[0] == '...'
    assert seen[-1] == '60 tours/min'


def test_the_wind_on_the_screen_without_the_module(run) -> None:
    World.speed = 60
    run(60, (0, 'LEFT'), (1, 'LEFT'), (30, unplug('magnet')))
    assert last_page()[:3] == ['Météo', '--', '<Vent>']


def test_a_press_during_a_series_pauses_and_the_next_one_goes_on(run) -> None:
    World.speed = 60
    run(2000, (30, 'A'), (100, 'A'), (900, 'A'))
    assert ['Météo', '12.3 °C', '<Température>', 'A : reprendre'] in [p for _, p in Screen.pages]
    times = [int(row.split(';')[0]) for row in rows()]
    assert times[0] == 0
    assert 869 <= times[1] <= 871  # the missed deadline, at once
    assert times[2:] == [1200, 1800]
    # The wind before the pause is old: it is not in the line written after it.
    assert winds()[1] == ''
    assert float(winds()[3]) == pytest.approx(60, abs=1)


def test_elapsed_time_is_on_the_screen(run) -> None:
    run(30 + 3600 + 5 * 60 + 5, (30, 'A'), step_ms=100)
    assert last_page()[-1] == '1 h 05 min'


def test_the_recording_goes_on_alone_after_a_power_cut(run) -> None:
    Disk.put(HEADER, '600;0;12.3;65.4;1013.2;0.0;23.4')
    run(60)
    texts = [text for _, page in Screen.pages for text in page]
    assert 'Reprise : 30 s' in texts
    assert 'A : attendre' in texts
    assert rows()[-1] == '601;1;12.3;65.4;1013.2;;23.4'


def test_refused_lines_are_told_then_written(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(2600, (30, 'A'), (700, lambda: setattr(Disk, 'fail_after', None)))
    assert any(page[0] == '2 en attente' for _, page in Screen.pages)
    assert [row.split(';')[0] for row in rows()][:3] == ['0', '600', '1200']
    assert last_page()[0] == 'Météo'


def test_no_disk_is_told_as_long_as_it_lasts(run) -> None:
    Disk.disk = False
    run(300, (200, 'A'))
    assert last_page()[0] == 'Sans fichier'


def test_full_file_keeps_the_message_of_the_module(run) -> None:
    sys.modules['releve']._MAX_BYTES = 250
    run(10_000, (30, 'A'), (9000, 'RIGHT'), step_ms=100)
    full = [i for i, (_, page) in enumerate(Screen.pages) if page[0] == 'Fichier plein']
    assert full
    assert all(page[0] == 'Fichier plein' for _, page in Screen.pages[full[0] :])
    assert len(Disk.data) <= 250


def test_the_longest_lines_of_two_and_a_half_days_fit_in_the_file(run) -> None:
    # Written by the program itself, after a power cut on the fourth day.
    World.values.update(temperature=-10.5, humidity=100.0, pressure=1013.25, light=9.9876)
    World.speed = 1234.5
    Disk.put(HEADER, '345599;0;;;;;')
    run(700)
    longest = rows()[-1]
    assert re.fullmatch(r'346\d{3};1;-10\.5;100\.0;1013\.2;1\d{3}\.\d;9\.9876', longest)
    room = sys.modules['releve']._MAX_BYTES - len(HEADER) - 1
    assert room // (len(longest) + 1) * 600 >= 2.5 * 86400


@pytest.mark.parametrize(
    ('light', 'text'),
    [(0.0, '0.0000'), (0.0015, '0.0015'), (0.049, '0.0490'), (10.0, '10.0'), (100.0, '100.0')],
)
def test_a_weak_light_is_not_rounded_to_zero(run, light, text) -> None:
    World.values['light'] = light  # the module counts by steps of 100 / 65535 = 0.0015 %
    run(40, (0, 'LEFT'), (30, 'A'))
    assert rows() == [f'0;0;12.3;65.4;1013.2;;{text}']
    assert last_page()[1:3] == [f'{text} %', '<Lumière>']


@pytest.mark.parametrize(
    ('temperature', 'text'), [(-0.04, '0.0'), (-0.06, '-0.1'), (0.04, '0.0'), (-3.21, '-3.2')]
)
def test_no_minus_sign_before_a_zero(run, temperature, text) -> None:
    World.values['temperature'] = temperature
    run(40, (30, 'A'))
    assert rows() == [f'0;0;{text};65.4;1013.2;;23.4']
    assert last_page()[1] == f'{text} °C'


def test_a_missing_pressure_is_told_on_every_page(run) -> None:
    World.present = ALL - {'pressure'}
    run(700, (30, 'A'), (100, 'RIGHT'))
    assert rows()[1] == '600;0;12.3;65.4;;0.0;23.4'
    assert {page[0] for _, page in Screen.pages if page[2].startswith('<')} == {'Sans pression'}


def test_the_pressure_lost_then_back(run) -> None:
    run(300, (30, 'A'), (100, unplug('pressure')), (200, plug('pressure')))
    titles = [page[0] for _, page in Screen.pages if page[2].startswith('<')]
    assert titles[0] == titles[-1] == 'Météo'
    assert 'Sans pression' in titles


def test_the_wind_after_a_short_pause_starts_at_the_resumption(run) -> None:
    World.speed = 60
    run(700, (30, 'A'), (40, 'A'), (300, turn(20)), (310, 'A'))
    assert float(winds()[1]) == pytest.approx(20, abs=0.3)


def test_the_program_stays_small() -> None:
    # main.py alone in 12 288 bytes; with suivi.py and releve.py, more than the 24 576 bytes that
    # the « Essayer » button of the wiki accepts: its page needs `norun`, as for confort-pieces.
    assert MAIN.stat().st_size <= 12288
