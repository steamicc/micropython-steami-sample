# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the calibration activities under CPython, with a fake board and a fake clock.

Each program's main.py runs as on the board: its imports of `time`, `steami` and of the
DAPLink modules get fakes, its neighbours (`calibration.py`, `show_lines.py`) are the copies
next to it. The fake clock moves only when the program sleeps or waits for a button; the run
stops when the clock passes the end of the scenario.
"""

from __future__ import annotations

import math
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ACTIVITES = ROOT / "examples" / "activites"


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
        time = types.ModuleType("time")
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
        self.saved = {}  # temperature calibrations saved in the config zone

    def _steami(self):
        board = self
        steami = types.ModuleType("steami")

        class Release:
            UNKNOWN, V1A, V1B, V1C = range(4)

        class Sensor:
            def magnetic_field_ut(self):
                return board.field(board.clock.now)

            def temperature(self):
                return board.temperature(board.clock.now)

            def set_temp_offset(self, offset):
                pass

        class Steami:
            @staticmethod
            def begin(*args):
                return Release.V1C

            @staticmethod
            def is_v1c():
                return True

            @staticmethod
            def lis2mdl():
                return Sensor()

            @staticmethod
            def bme280():
                return Sensor()

            @staticmethod
            def config():
                return None

            @staticmethod
            def i2c():
                return None

        steami.Release = Release
        steami.Steami = Steami
        steami.Screen = lambda: board.screen
        steami.Buttons = lambda: board.buttons
        return steami

    def _daplink_modules(self):
        board = self
        const = types.ModuleType("daplink_bridge.const")
        const.DAPLINK_BRIDGE_WHO_AM_I_VAL = 0x4C
        bridge = types.ModuleType("daplink_bridge")

        class DaplinkBridge:
            def __init__(self, i2c):
                pass

            def device_id(self):
                return 0x4C

            def has_config_zone(self):
                return True

        bridge.DaplinkBridge = DaplinkBridge
        config = types.ModuleType("steami_config")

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
                self.pending[name] = {"gain": gain, "offset": offset}

            def clear_temperature_calibration(self, name):
                self.pending.pop(name, None)

            def save(self):
                board.saved.update(self.pending)

            def get_temperature_calibration(self, name):
                return board.saved.get(name)

        config.SteamiConfig = SteamiConfig
        config.SteamiConfigSaveError = SteamiConfigSaveError
        return {"daplink_bridge": bridge, "daplink_bridge.const": const, "steami_config": config}

    def run(self, activity, monkeypatch):
        folder = ACTIVITES / activity
        modules = {"time": self.clock.module(), "steami": self._steami()}
        modules.update(self._daplink_modules())
        for name, module in modules.items():
            monkeypatch.setitem(sys.modules, name, module)
        for name in ("calibration", "show_lines"):
            monkeypatch.delitem(sys.modules, name, raising=False)
        monkeypatch.syspath_prepend(str(folder))
        code = compile((folder / "main.py").read_text(encoding="utf-8"), "main.py", "exec")
        try:
            exec(code, {"__name__": "__main__"})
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
    board.buttons.presses = [(1_000, "A"), (25_000, "A")]
    frames = board.run("calibration-boussole", monkeypatch)
    assert any(len(f) > 1 and f[1].startswith("Corrige") for f in frames), "first calibration"
    assert "davantage" in frames[-1]


def test_teacher_tool_measures_when_menu_is_pressed_not_at_startup(monkeypatch):
    board = Board(end_ms=20 * 60_000)
    # The board warms up from 20 °C to 30 °C during 10 minutes, then stays at 30 °C.
    board.temperature = lambda t: 20.0 + 10.0 * min(t, 600_000) / 600_000
    board.buttons.presses = [(12 * 60_000, "MENU")]
    thermometer = 30.5

    def human(lines):
        if lines and lines[0] == "Thermometre":
            shown = float(lines[1].split()[0])
            if abs(shown - thermometer) < 0.05:
                return "MENU"
            return "B" if shown < thermometer else "A"
        if "A : enregistrer" in lines:
            return "A"
        raise Stop

    board.buttons.human = human
    board.run("calibration-temperature-reference", monkeypatch)
    assert board.saved["bme280"]["gain"] == 1.0
    assert board.saved["bme280"]["offset"] == pytest.approx(0.5, abs=0.01)
