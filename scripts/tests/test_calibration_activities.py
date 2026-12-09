# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the calibration activities under CPython, with a fake board and a fake clock.

Each program's main.py runs as on the board: its imports of `time`, `steami` and of the
DAPLink modules get fakes, its neighbours (`calibration.py`, `show_lines.py`) are the copies
next to it. The fake clock moves only when the program sleeps or waits for a button; the run
stops when the clock passes the end of the scenario.
"""

from __future__ import annotations

import math
import re
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ACTIVITES = ROOT / 'examples' / 'activites'


class Stop(Exception):
    """The scenario is over."""


class Clock:
    def __init__(self, end_ms):
        self.now = 0
        self.end_ms = end_ms

    def advance(self, ms):
        self.now += ms
        if self.now > self.end_ms:
            raise Stop

    def module(self):
        time = types.ModuleType('time')
        time.ticks_ms = lambda: self.now
        time.ticks_diff = lambda a, b: a - b
        time.sleep_ms = self.advance
        time.sleep = lambda s: self.advance(int(s * 1000))
        return time


class FakeScreen:
    """A 128 px screen with 8 px glyphs; `frames` keeps the lines of each show()."""

    width = height = 128
    center = (64, 64)
    radius = 64

    def __init__(self):
        self.frames = []
        self.lines = []

    def begin(self):
        return True

    def text_height(self):
        return 8

    def text_width(self, text):
        return 8 * len(text)

    def text(self, text, at):
        self.lines.append(text)

    def clear(self):
        self.lines = []

    def show(self):
        self.frames.append(self.lines)


class FakeButtons:
    """was_pressed(name) is true once per (time_ms, name) of `presses` already due.

    wait_for_press() asks `human(screen_lines)` which button to press, 200 ms later.
    """

    def __init__(self, clock, screen, presses=(), human=None):
        self.clock = clock
        self.screen = screen
        self.presses = sorted(presses)
        self.human = human

    def begin(self):
        return True

    def was_pressed(self, name):
        for i, (t, n) in enumerate(self.presses):
            if t <= self.clock.now and n == name:
                del self.presses[i]
                return True
        return False

    def wait_for_press(self, timeout_ms=None):
        self.clock.advance(200)
        if self.human is None:
            raise Stop
        return self.human(self.screen.frames[-1] if self.screen.frames else [])


class Board:
    """The fakes of one run: fill the attributes, then call run(activity)."""

    def __init__(self, end_ms):
        self.clock = Clock(end_ms)
        self.screen = FakeScreen()
        self.buttons = FakeButtons(self.clock, self.screen)
        self.field = lambda t: (0.0, 0.0, 0.0)  # µT, from the time in ms
        self.temperature = lambda t: 25.0  # °C, from the time in ms
        self.acceleration = lambda t: (0.0, 0.0, -1.0)  # g, from the time in ms; None: no answer
        self.sound = lambda t: 70.0  # dB SPL, from the time in ms
        self.v1c = True
        self.stored = {}  # calibrations the board read in its config zone at startup
        self.saved = {}  # temperature calibrations saved in the config zone

    def _steami(self):
        board = self
        steami = types.ModuleType('steami')

        class Release:
            UNKNOWN, V1A, V1B, V1C = range(4)

        class Sensor:
            def magnetic_field_ut(self):
                return board.field(board.clock.now)

            def acceleration_g(self):
                value = board.acceleration(board.clock.now)
                if value is None:
                    raise OSError('no answer')
                return value

            def temperature(self):
                return board.temperature(board.clock.now)

            def set_temp_offset(self, offset):
                pass

        class BoardConfig:
            def is_empty(self):
                return not board.stored

            def get_accelerometer_calibration(self):
                return board.stored.get('ca')

            def get_magnetometer_calibration(self):
                return board.stored.get('cm')

            def get_temperature_calibration(self, name):
                return board.stored.get('tc', {}).get(name)

            def get_microphone_calibration(self):
                return board.stored.get('mi')

        class Steami:
            @staticmethod
            def begin(*args):
                return Release.V1C if board.v1c else Release.V1B

            @staticmethod
            def is_v1c():
                return board.v1c

            @staticmethod
            def lis2mdl():
                return Sensor()

            @staticmethod
            def bme280():
                return Sensor()

            @staticmethod
            def wsen_hids():
                return Sensor()

            @staticmethod
            def ism330dl():
                return Sensor()

            @staticmethod
            def config():
                return BoardConfig()

            @staticmethod
            def i2c():
                return None

        class Microphone:
            def begin(self):
                return True

            def set_window(self, ms):
                pass

            def level_ready(self):
                return True

            def read(self):
                return board.sound(board.clock.now)

        steami.Release = Release
        steami.Microphone = Microphone
        steami.Steami = Steami
        steami.Screen = lambda: board.screen
        steami.Buttons = lambda: board.buttons
        return steami

    def _daplink_modules(self):
        board = self
        const = types.ModuleType('daplink_bridge.const')
        const.DAPLINK_BRIDGE_WHO_AM_I_VAL = 0x4C
        bridge = types.ModuleType('daplink_bridge')

        class DaplinkBridge:
            def __init__(self, i2c):
                pass

            def device_id(self):
                return 0x4C

            def has_config_zone(self):
                return True

        bridge.DaplinkBridge = DaplinkBridge
        config = types.ModuleType('steami_config')

        class SteamiConfigSaveError(OSError):
            zone_may_be_empty = False

        class SteamiConfig:
            def __init__(self, bridge):
                self.pending = {}

            def load_strict(self):
                pass

            def is_empty(self):
                return False

            def set_temperature_calibration(self, name, gain=1.0, offset=0.0):
                self.pending[name] = {'gain': gain, 'offset': offset}

            def clear_temperature_calibration(self, name):
                self.pending.pop(name, None)

            def save(self):
                board.saved.update(self.pending)

            def get_temperature_calibration(self, name):
                return board.saved.get(name)

        config.SteamiConfig = SteamiConfig
        config.SteamiConfigSaveError = SteamiConfigSaveError
        return {'daplink_bridge': bridge, 'daplink_bridge.const': const, 'steami_config': config}

    def run(self, activity, monkeypatch):
        folder = ACTIVITES / activity
        modules = {'time': self.clock.module(), 'steami': self._steami()}
        modules.update(self._daplink_modules())
        for name, module in modules.items():
            monkeypatch.setitem(sys.modules, name, module)
        for name in ('calibration', 'show_lines'):
            monkeypatch.delitem(sys.modules, name, raising=False)
        monkeypatch.syspath_prepend(str(folder))
        code = compile((folder / 'main.py').read_text(encoding='utf-8'), 'main.py', 'exec')
        try:
            exec(code, {'__name__': '__main__'})
        except (Stop, SystemExit):
            pass
        return self.screen.frames


def test_compass_refusal_stays_on_screen_after_a_first_calibration(monkeypatch):
    board = Board(end_ms=45_000)

    def field(t):
        # Turns twice during the first recording (1 s to 16 s), then stays still.
        if 1_000 <= t <= 16_000:
            angle = 2 * math.pi * (t - 1_000) / 7_500
        else:
            angle = 0.0
        return (10 + 30 * math.cos(angle), 5 + 30 * math.sin(angle), -40.0)

    board.field = field
    board.buttons.presses = [(1_000, 'A'), (25_000, 'A')]
    frames = board.run('calibration-boussole', monkeypatch)
    assert any(len(f) > 1 and f[1].startswith('Corrigé') for f in frames), 'first calibration'
    assert 'davantage' in frames[-1]


def test_teacher_tool_measures_when_menu_is_pressed_not_at_startup(monkeypatch):
    board = Board(end_ms=20 * 60_000)
    # The board warms up from 20 °C to 30 °C during 10 minutes, then stays at 30 °C.
    board.temperature = lambda t: 20.0 + 10.0 * min(t, 600_000) / 600_000
    board.buttons.presses = [(12 * 60_000, 'MENU')]
    thermometer = 30.5

    def human(lines):
        if lines and lines[0] == 'Thermomètre':
            shown = float(lines[1].split()[0])
            if abs(shown - thermometer) < 0.05:
                return 'MENU'
            return 'B' if shown < thermometer else 'A'
        if 'A : enregistrer' in lines:
            return 'A'
        raise Stop

    board.buttons.human = human
    board.run('calibration-temperature-reference', monkeypatch)
    assert board.saved['bme280']['gain'] == 1.0
    assert board.saved['bme280']['offset'] == pytest.approx(0.5, abs=0.01)


def lines_that_overflow(frames):
    """Lines wider than the 128 px screen of the V1a and V1b (8 px characters)."""
    return [line for frame in frames for line in frame if 8 * len(line) > 128]


def test_accelerometer_b_without_a_asks_for_a_before_measuring(monkeypatch):
    board = Board(end_ms=10_000)
    board.buttons.presses = [(1_000, 'B')]
    frames = board.run('calibration-accelerometre', monkeypatch)
    assert ['Mesurer', "d'abord", 'avec A'] in frames
    assert not any('Écran en bas' in frame for frame in frames)


def test_accelerometer_b_with_a_failed_measure_says_impossible(monkeypatch):
    board = Board(end_ms=20_000)
    # The accelerometer stops answering once the board is turned over.
    board.acceleration = lambda t: (0.0, 0.0, -1.0) if t < 5_000 else None
    board.buttons.presses = [(1_000, 'A'), (6_000, 'B')]
    frames = board.run('calibration-accelerometre', monkeypatch)
    assert ['Mesure', 'impossible'] in frames
    assert not any('trop proches' in frame for frame in frames)


@pytest.mark.parametrize(
    ('activity', 'stored'),
    [
        ('calibration-accelerometre', {'ca': {'ox': 0.01, 'oy': 0.0, 'oz': 0.02}}),
        ('calibration-boussole', {'cm': {'hx': 1.0, 'hy': 2.0, 'hz': 3.0}}),
        ('calibration-temperature', {'tc': {'bme280': {'gain': 1.0, 'offset': -4.7}}}),
        ('calibration-microphone', {'mi': {'offset': 2.0}}),
    ],
)
def test_a_stored_calibration_is_shown_on_screen_at_startup(monkeypatch, activity, stored):
    board = Board(end_ms=5_000)
    board.stored = stored
    frames = board.run(activity, monkeypatch)
    assert any('Calibration' in frame for frame in frames)
    assert lines_that_overflow(frames) == []


def test_no_stored_calibration_shows_no_calibration_screen(monkeypatch):
    board = Board(end_ms=5_000)
    frames = board.run('calibration-accelerometre', monkeypatch)
    assert not any('Calibration' in frame for frame in frames)


def test_v1b_temperature_reports_the_legacy_hts221_key(monkeypatch, capsys):
    board = Board(end_ms=5_000)
    board.v1c = False
    board.stored = {'tc': {'hts221': {'gain': 1.0, 'offset': -3.0}}}
    frames = board.run('calibration-temperature', monkeypatch)
    assert any('Calibration' in frame for frame in frames)
    assert 'Aucune calibration' not in capsys.readouterr().out


def test_teacher_tool_refuses_an_offset_above_15_c(monkeypatch):
    board = Board(end_ms=20 * 60_000)
    board.temperature = lambda t: 30.0
    board.buttons.presses = [(60_000, 'MENU')]
    thermometer = 50.0

    def human(lines):
        if lines and lines[0] == 'Thermomètre':
            shown = float(lines[1].split()[0])
            if abs(shown - thermometer) < 0.05:
                return 'MENU'
            return 'B' if shown < thermometer else 'A'
        if 'A : enregistrer' in lines:
            return 'A'
        raise Stop

    board.buttons.human = human
    frames = board.run('calibration-temperature-reference', monkeypatch)
    assert board.saved == {}
    assert not any('A : enregistrer' in frame for frame in frames)
    assert lines_that_overflow(frames) == []


def test_compass_heading_never_shows_360(monkeypatch):
    board = Board(end_ms=25_000)

    def field(t):
        if 1_000 <= t <= 16_000:
            angle = 2 * math.pi * (t - 1_000) / 7_500
            return (10 + 30 * math.cos(angle), 5 + 30 * math.sin(angle), -40.0)
        # Then the top of the screen points 0.2 degree west of north: 359.8 degrees.
        a = math.radians(0.2)
        return (10 + 30 * math.sin(a), 5 + 30 * math.cos(a), -40.0)

    board.field = field
    board.buttons.presses = [(1_000, 'A')]
    frames = board.run('calibration-boussole', monkeypatch)
    headings = [line for frame in frames for line in frame if line.startswith('Corrigé ')]
    assert headings
    assert all(not line.endswith(' 360') for line in headings)


def test_microphone_console_shows_a_whole_reference(monkeypatch, capsys):
    board = Board(end_ms=20_000)
    board.buttons.presses = [(1_000, 'MENU')]
    board.buttons.human = lambda lines: 'MENU' if lines and lines[0] == 'Sonomètre' else 'A'
    board.run('calibration-microphone', monkeypatch)
    assert 'référence 70 dB' in capsys.readouterr().out


def test_v1b_temperature_reports_hts221_when_the_wsen_hids_entry_is_neutral(monkeypatch, capsys):
    # The board applies the legacy key when the wsen_hids entry is neutral (gain 1, offset 0).
    board = Board(end_ms=5_000)
    board.v1c = False
    board.stored = {
        'tc': {
            'wsen_hids': {'gain': 1.0, 'offset': 0.0},
            'hts221': {'gain': 1.0, 'offset': -3.0},
        }
    }
    board.run('calibration-temperature', monkeypatch)
    out = capsys.readouterr().out
    assert 'hts221' in out
    assert '-3.00' in out


MINUS_ZERO = re.compile(r'-0\.0+(?![0-9])')


def minus_zeros(frames):
    """Screen lines that show a negative zero such as "-0.000"."""
    return [line for frame in frames for line in frame if MINUS_ZERO.search(line)]


@pytest.mark.parametrize(
    'acceleration',
    [
        # A measures a small negative gap on every axis.
        lambda t: (-0.0002, -0.0004, -1.0003),
        # A measures no gap; then the readings drift slightly below zero.
        lambda t: (0.0, 0.0, -1.0) if t < 5_000 else (-0.0002, -0.0004, -1.0003),
    ],
)
def test_accelerometer_never_shows_a_negative_zero(monkeypatch, acceleration):
    board = Board(end_ms=15_000)
    board.acceleration = acceleration
    board.buttons.presses = [(1_000, 'A')]
    frames = board.run('calibration-accelerometre', monkeypatch)
    assert any(frame and frame[0] == 'Corrigé (g)' for frame in frames)
    assert minus_zeros(frames) == []


def test_temperature_gap_never_shows_a_negative_zero(monkeypatch):
    board = Board(end_ms=30_000)
    board.temperature = lambda t: 24.9996
    board.buttons.presses = [(11_000, 'MENU')]
    board.buttons.human = lambda lines: 'MENU'
    frames = board.run('calibration-temperature', monkeypatch)
    assert any(frame and frame[0] == 'Écart (C)' for frame in frames)
    assert minus_zeros(frames) == []


def test_microphone_gap_never_shows_a_negative_zero(monkeypatch):
    board = Board(end_ms=20_000)
    board.sound = lambda t: 69.98
    board.buttons.presses = [(1_000, 'MENU')]
    board.buttons.human = lambda lines: 'MENU' if lines and lines[0] == 'Sonomètre' else 'A'
    frames = board.run('calibration-microphone', monkeypatch)
    assert any(frame and frame[0] == 'Écart (dB)' for frame in frames)
    assert minus_zeros(frames) == []


def test_teacher_tool_offset_never_shows_a_negative_zero(monkeypatch):
    board = Board(end_ms=60_000)
    board.temperature = lambda t: 25.0004
    board.buttons.presses = [(11_000, 'MENU')]

    def human(lines):
        if lines and lines[0] == 'Thermomètre':
            return 'MENU'
        raise Stop

    board.buttons.human = human
    frames = board.run('calibration-temperature-reference', monkeypatch)
    assert any(frame and frame[0] == 'Décalage' for frame in frames)
    assert minus_zeros(frames) == []


def test_teacher_tool_menu_too_early_says_so_on_screen(monkeypatch):
    board = Board(end_ms=8_000)
    board.buttons.presses = [(3_000, 'MENU')]
    frames = board.run('calibration-temperature-reference', monkeypatch)
    waits = [frame for frame in frames if frame and frame[0] == 'Patienter']
    assert waits, 'no on-screen answer to an early MENU'
    assert lines_that_overflow(waits) == []


def test_temperature_near_zero_never_shows_a_negative_zero(monkeypatch):
    # Outside in winter: the board reads just below 0 °C.
    board = Board(end_ms=30_000)
    board.temperature = lambda t: -0.04
    board.buttons.presses = [(11_000, 'MENU')]
    board.buttons.human = lambda lines: 'MENU'
    frames = board.run('calibration-temperature', monkeypatch)
    assert any(frame and frame[0] == 'Carte (C)' for frame in frames)
    assert any(frame and frame[1:2] == ['Corrigé (C)'] for frame in frames)
    assert minus_zeros(frames) == []
