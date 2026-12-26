# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for examples/exao/co2-aeration/main.py, on the real suivi.py and releve.py, with the
fakes and the virtual clock of test_suivi.py, and a fake of the scd4x library."""

from __future__ import annotations

import sys
import time
import types

import pytest
from test_confort_pieces import Screen, Stop
from test_releve import NAN, ROOT, Disk, FakeButtons
from test_suivi import Clock
from test_suivi import suivi as suivi  # the fixture that installs the fakes

MAIN = ROOT / 'examples' / 'exao' / 'co2-aeration' / 'main.py'
HEADER = 'temps_s;reprise;co2_ppm;temperature_c;humidite_pct'


class SCD4XError(OSError):
    pass


class SCD4XNotFound(SCD4XError):
    pass


class Module:
    """The sensor on the Qwiic port: a measurement every 5 s once started."""

    present = True
    frozen = False  # answers, without any new measurement
    failing = False  # answers to nothing but its address
    values = (812, 21.34, 45.26)
    pressure = 987.4  # barometer of the board
    started = None
    fetched = 0
    calls: list = []

    @classmethod
    def reset(cls):
        cls.present, cls.frozen, cls.failing = True, False, False
        cls.values, cls.pressure = (812, 21.34, 45.26), 987.4
        cls.started, cls.fetched, cls.calls = None, 0, []

    @classmethod
    def unplug(cls):
        cls.present, cls.started = False, None

    @classmethod
    def plug(cls):
        cls.present = True


class SCD4X:
    def __init__(self, bus):
        assert bus == 'I2CEXT'
        Clock.sleep_ms(530)
        if not Module.present:
            raise SCD4XNotFound('No SCD4x')
        if Module.failing:
            raise SCD4XError('wrong checksum')
        Module.started = None

    def set_auto_calibration(self, enabled):
        assert Module.started is None  # refused while measuring
        Module.calls.append(('auto', enabled))

    def set_continuous(self):
        Module.started, Module.fetched = Clock.ms, 0
        Module.calls.append(('continuous',))

    def set_ambient_pressure_hpa(self, pressure_hpa):
        assert 700 <= pressure_hpa <= 1200
        Module.calls.append(('pressure', pressure_hpa))

    def _count(self):
        return 0 if Module.started is None else (Clock.ms - Module.started) // 5000

    def data_ready(self):
        if not Module.present or Module.failing:
            raise SCD4XError('no answer')
        return not Module.frozen and self._count() > Module.fetched

    def read(self):
        assert self.data_ready(), 'read() would block the loop'
        Module.fetched = self._count()
        return Module.values


class Pressure:
    def read(self):
        return Module.pressure


@pytest.fixture
def run(suivi, monkeypatch):
    """Runs the program for `seconds`; `events` are (second, function or button name)."""
    Module.reset()
    steami = sys.modules['steami']
    steami.Screen = Screen
    steami.Pressure = Pressure
    machine = types.ModuleType('machine')
    machine.I2C = lambda name: name
    library = types.ModuleType('scd4x')
    library.SCD4X = SCD4X
    exceptions = types.ModuleType('scd4x.exceptions')
    exceptions.SCD4XNotFound = SCD4XNotFound
    monkeypatch.setitem(sys.modules, 'machine', machine)
    monkeypatch.setitem(sys.modules, 'scd4x', library)
    monkeypatch.setitem(sys.modules, 'scd4x.exceptions', exceptions)

    def go(seconds, *events, step_ms=0, error=Stop, **constants):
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
        with pytest.raises(error):
            exec(compile(source, str(MAIN), 'exec'), {'__name__': '__main__'})

    return go


def rows():
    return [line for line in Disk.lines()[1:] if line]


def last_page():
    return Screen.pages[-1][1]


def texts():
    return [text for _, page in Screen.pages for text in page]


def test_one_line_a_minute(run) -> None:
    run(140, (10, 'A'))
    assert Disk.name == ('CO2', 'CSV')
    assert Disk.lines()[0] == HEADER
    assert rows() == ['0;0;812;21.3;45.3', '60;0;812;21.3;45.3', '120;0;812;21.3;45.3']
    assert last_page() == ['CO2', '812 ppm', '21.3 °C 45 %', '2 min']


def test_nothing_is_written_before_a(run) -> None:
    run(200)
    assert rows() == []
    assert last_page() == ['CO2', '812 ppm', '21.3 °C 45 %', 'A : démarrer']


def test_screen_follows_the_sensor(run) -> None:
    run(40, (20, lambda: setattr(Module, 'values', (1530, 22.0, 50.0))))
    assert last_page()[1] == '1530 ppm'


def test_sensor_is_set_before_it_measures(run) -> None:
    run(10)
    assert Module.calls == [('auto', False), ('continuous',), ('pressure', 987.4)]


def test_silent_barometer_does_not_stop_the_sensor(run) -> None:
    Module.pressure = NAN
    run(10)
    assert Module.calls == [('auto', False), ('continuous',)]
    assert last_page()[1] == '812 ppm'


def test_correction_is_added_on_the_screen_and_in_the_file(run) -> None:
    run(20, (10, 'A'), CORRECTION_PPM='-40')
    assert last_page()[1] == '772 ppm'
    assert rows() == ['0;0;772;21.3;45.3']


def test_first_measurement_is_awaited(run) -> None:
    run(4, (2, 'A'))
    assert last_page()[1:3] == ['--', 'En chauffe']
    assert rows() == ['0;0;;;']


def test_missing_sensor_is_told(run) -> None:
    Module.unplug()
    run(100, (30, 'A'))
    assert last_page() == ['CO2', '--', 'Pas de capteur', '1 min']
    assert rows() == ['0;0;;;', '60;0;;;']


def test_sensor_plugged_later_is_found(run) -> None:
    Module.unplug()
    run(100, (30, 'A'), (50, Module.plug))
    assert rows() == ['0;0;;;', '60;0;812;21.3;45.3']
    assert 'En chauffe' in texts()
    assert last_page()[1] == '812 ppm'


def test_unplugged_sensor_is_told_and_comes_back(run) -> None:
    run(200, (10, 'A'), (40, Module.unplug), (100, Module.plug))
    assert rows() == [
        '0;0;812;21.3;45.3',
        '60;0;;;',
        '120;0;812;21.3;45.3',
        '180;0;812;21.3;45.3',
    ]
    assert 'Capteur muet' in texts() and 'Pas de capteur' in texts()


def test_supply_lost_for_a_moment_restarts_the_measurements(run) -> None:
    # The sensor answers again at once, idle: only the missing measurements tell it.
    run(100, (10, 'A'), (20, lambda: (Module.unplug(), Module.plug())))
    assert Module.calls.count(('continuous',)) == 2
    assert last_page()[1] == '812 ppm'


@pytest.mark.parametrize('fault', ['frozen', 'failing'])
def test_mute_sensor_is_told_and_leaves_empty_cells(run, fault) -> None:
    run(80, (10, 'A'), (20, lambda: setattr(Module, fault, True)))
    assert rows() == ['0;0;812;21.3;45.3', '60;0;;;']
    assert 'Capteur muet' in texts()
    assert 'Pas de capteur' not in texts()
    assert last_page()[1] == '--'


def test_one_failed_reading_keeps_the_last_value(run) -> None:
    fail = (20, lambda: setattr(Module, 'failing', True))
    run(60, (10, 'A'), fail, (25, lambda: setattr(Module, 'failing', False)))
    assert 'Capteur muet' not in texts()
    assert Module.calls.count(('continuous',)) == 1


def test_missing_library_is_told(run, monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, 'scd4x', None)
    run(10, error=ImportError)
    assert last_page() == ['CO2', '--', 'Bibliothèque', 'scd4x absente']
    assert Disk.writes == []


def test_resume_is_counted_down_then_goes_on(run) -> None:
    Disk.put(HEADER, '600;0;1200;21.0;45.0')
    run(60)
    assert 'Reprise : 30 s' in texts() and 'A : attendre' in texts()
    assert rows()[-1] == '601;1;812;21.3;45.3'
    assert last_page()[-1] == '10 min'


def test_pause_says_how_to_go_on(run) -> None:
    run(100, (10, 'A'), (30, 'A'))
    assert len(rows()) == 1
    assert last_page()[-1] == 'A : reprendre'


def test_no_disk_is_told_as_long_as_it_lasts(run) -> None:
    Disk.disk = False
    run(200, (100, 'A'))
    assert last_page()[0] == 'Sans fichier'


def test_refused_lines_are_told(run) -> None:
    Disk.put(HEADER)
    Disk.fail_after = 0
    run(100, (10, 'A'))
    assert last_page()[0] == '2 en attente'


def test_file_holds_ten_hours_then_says_it_is_full(run) -> None:
    Module.values = (10000, -10.0, 100.0)  # the longest line
    run(13 * 3600, (10, 'A'), step_ms=1000)
    assert int(rows()[-1].split(';')[0]) >= 10 * 3600
    assert last_page()[0] == 'Fichier plein'
