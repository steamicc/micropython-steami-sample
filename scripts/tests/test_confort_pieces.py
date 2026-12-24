# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/confort-pieces/main.py, on the real suivi.py and releve.py, with the
fakes and the virtual clock of test_suivi.py."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_releve import NAN, ROOT, Disk, FakeButtons, FakeScreen
from test_suivi import Clock
from test_suivi import suivi as suivi  # the fixture that installs the fakes

MAIN = ROOT / 'examples' / 'exao' / 'confort-pieces' / 'main.py'
HEADER = 'temps_s;reprise;temperature_c;humidite_pct'
MAX_LINE = 14  # characters per title or subtitle line, as in test_temps_reaction.py
# The names given by `chip()`, for each driver of `Steami`.
CHIPS = {'bme280': 'BME280', 'wsen_hids': 'WSEN-HIDS', 'wsen_pads': 'WSEN-PADS'}
MODULE_TEXTS = ('A : sans fichier', 'Écriture refusée')


class Stop(Exception):
    """Ends the simulated program."""


class Sensor:
    values = {'temperature': 24.7, 'humidity': 38.0}
    present = True
    release_chip = CHIPS['bme280']
    stored = (1.0, 0.0)  # gain and offset of the config zone
    applied = (1.0, 0.0)  # those of the shared driver


class Driver:
    """The shared driver: its correction changes the temperature, not the humidity."""

    def set_temp_offset(self, offset_c):
        Sensor.applied = (1.0, offset_c)


def driver_of(chip):
    """As `Steami.bme280()`: None for a chip that is not there."""
    return lambda: Driver() if Sensor.present and chip == Sensor.release_chip else None


def sensor(name):
    class Fake:
        def __init__(self):
            self._begun = False

        def begin(self):
            if not self._begun:
                self._begun = True
                if Sensor.present and name == 'temperature':
                    Sensor.applied = Sensor.stored  # the steami layer applies it once
            return Sensor.present

        def chip(self):
            return Sensor.release_chip if self._begun and Sensor.present else ''

        def read(self):
            self.begin()
            if not Sensor.present:
                return NAN
            gain, offset = Sensor.applied if name == 'temperature' else (1.0, 0.0)
            return gain * Sensor.values[name] + offset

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
    for chip in ('bme280', 'wsen_hids', 'wsen_pads'):
        setattr(steami.Steami, chip, driver_of(CHIPS[chip]))
    Sensor.values = {'temperature': 24.7, 'humidity': 38.0}
    Sensor.present = True
    Sensor.release_chip = CHIPS['bme280']
    Sensor.stored = Sensor.applied = (1.0, 0.0)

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
            lines = source.split('\n')
            index = next(i for i, line in enumerate(lines) if line.startswith(f'{name} = '))
            lines[index] = f'{name} = {value}'
            source = '\n'.join(lines)
        space = {'__name__': '__main__'}
        with pytest.raises(Stop):
            exec(compile(source, str(MAIN), 'exec'), space)
        return space

    return go


def rows():
    return [line for line in Disk.lines()[1:] if line]


def last_page():
    return Screen.pages[-1][1]


@pytest.fixture
def humidite_corrigee(run):
    return run(1)['humidite_corrigee']


def test_no_gap_keeps_the_humidity(humidite_corrigee) -> None:
    assert humidite_corrigee(38.0, 21.0, 21.0) == pytest.approx(38.0)


def test_warm_board_reads_a_humidity_too_low(humidite_corrigee) -> None:
    assert humidite_corrigee(38.0, 24.7, 20.0) == pytest.approx(50, abs=1)


def test_humidity_stops_at_100(humidite_corrigee) -> None:
    assert humidite_corrigee(90.0, 24.7, 20.0) == 100


@pytest.mark.parametrize('values', [(NAN, 24.7, 20.0), (38.0, NAN, 20.0), (38.0, NAN, NAN)])
def test_missing_reading_gives_nan(humidite_corrigee, values) -> None:
    result = humidite_corrigee(*values)
    assert result != result


def test_offset_is_removed_from_the_temperature(run) -> None:
    run(20, (10, 'A'))
    assert Disk.lines()[0] == HEADER
    assert rows() == ['0;0;20.0;50.6']
    assert last_page()[:3] == ['Confort', '20.0 °C', 'Humidité 51 %']


def test_offset_of_the_board_is_the_constant(run) -> None:
    run(20, (10, 'A'), ECART_C='0')
    assert rows() == ['0;0;24.7;38.0']


@pytest.mark.parametrize('chip', ['bme280', 'wsen_hids', 'wsen_pads'])
@pytest.mark.parametrize('stored', [(1.0, -4.7), (1.02, -5.0)])
def test_stored_calibration_is_not_added_to_the_offset(run, chip, stored) -> None:
    # The board keeps a temperature correction: ECART_C stays the only one.
    Sensor.release_chip = CHIPS[chip]
    Sensor.stored = stored
    run(20, (10, 'A'))
    assert rows() == ['0;0;20.0;50.6']


def test_one_line_every_ten_minutes(run) -> None:
    run(1300, (10, 'A'))
    assert [row.split(';')[0] for row in rows()] == ['0', '600', '1200']


def test_nothing_is_written_before_a(run) -> None:
    run(700)
    assert rows() == []
    assert last_page()[-1] == 'A : démarrer'


def test_elapsed_time_is_on_the_screen(run) -> None:
    run(10 + 3600 + 5 * 60 + 5, (10, 'A'))
    assert last_page()[-1] == '1 h 05 min'


def test_pause_says_how_to_go_on(run) -> None:
    run(700, (10, 'A'), (100, 'A'))
    assert len(rows()) == 1
    assert last_page()[-1] == 'A : reprendre'


def test_silent_sensor_is_told_on_the_screen(run) -> None:
    Sensor.present = False
    run(20, (15, 'A'))
    before = [page for ms, page in Screen.pages if 'A : démarrer' in page]
    assert before and all('Capteur muet' in page for page in before)
    assert last_page()[1:3] == ['--', 'Capteur muet']
    assert rows() == ['0;0;;']


def test_sensor_that_stops_is_told_and_comes_back(run) -> None:
    run(
        1300,
        (10, 'A'),
        (300, lambda: setattr(Sensor, 'present', False)),
        (900, lambda: setattr(Sensor, 'present', True)),
    )
    assert rows() == ['0;0;20.0;50.6', '600;0;;', '1200;0;20.0;50.6']
    assert any('Capteur muet' in page for _, page in Screen.pages)
    assert 'Capteur muet' not in last_page()


def test_silent_humidity_keeps_the_temperature(run) -> None:
    Sensor.values['humidity'] = NAN
    run(20, (10, 'A'))
    assert rows() == ['0;0;20.0;']
    assert last_page()[1:3] == ['20.0 °C', 'Capteur muet']


def test_resume_is_counted_down_then_goes_on(run) -> None:
    Disk.put(HEADER, '600;0;20.0;50.6')
    run(60)
    texts = [text for _, page in Screen.pages for text in page]
    assert 'Reprise : 30 s' in texts
    assert 'A : attendre' in texts
    assert rows()[-1] == '601;1;20.0;50.6'
    assert last_page()[-1] == '10 min'


def test_refused_lines_are_told(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(700, (10, 'A'))
    assert last_page()[0] == '2 en attente'


def test_pause_writes_the_refused_line_and_says_so(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(300, (10, 'A'), (100, lambda: setattr(Disk, 'fail_after', None)), (200, 'A'))
    assert any(page[0] == '1 en attente' for _, page in Screen.pages)
    assert rows() == ['0;0;20.0;50.6']
    assert last_page()[0] == 'Confort'


def test_lost_line_stays_on_the_screen(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    back = (10 * 600 + 300, lambda: setattr(Disk, 'fail_after', None))
    run(10 * 600 + 500, (10, 'A'), back, (10 * 600 + 400, 'A'))
    assert last_page()[0] == '1 perdue'
    assert len(rows()) == 10


def test_no_disk_is_told_as_long_as_it_lasts(run) -> None:
    Disk.disk = False
    run(300, (200, 'A'))
    assert last_page()[0] == 'Sans fichier'
    assert last_page()[-1] != 'A : démarrer'


def test_full_file_keeps_the_message_of_the_module(run) -> None:
    # The limit of releve.py: the file is full after a few lines.
    sys.modules['releve']._MAX_BYTES = 150
    run(10_000, (10, 'A'))
    full = [i for i, (_, page) in enumerate(Screen.pages) if page[0] == 'Fichier plein']
    assert full
    assert all(page[0] == 'Fichier plein' for _, page in Screen.pages[full[0] :])


def test_two_days_fit_in_the_file(run) -> None:
    run(2 * 24 * 3600 + 60, (10, 'A'), step_ms=1000)
    assert len(rows()) == 2 * 24 * 6 + 1
    assert len(Disk.data) < 8000
    assert last_page()[0] == 'Confort'
