# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for modules/calibration.py, with a fake screen and fake buttons."""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
# calibration.py imports show_lines, its neighbour on the board.
sys.path.insert(0, str(ROOT / 'modules'))
spec = importlib.util.spec_from_file_location('calibration', ROOT / 'modules' / 'calibration.py')
assert spec and spec.loader
calibration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calibration)


class FakeScreen:
    """A 128 px screen with 8 px glyphs, which records the texts drawn."""

    width = height = 128

    def __init__(self):
        self.drawn = []

    @property
    def center(self):
        return (64, 64)

    @property
    def radius(self):
        return 64

    def text_height(self):
        return 8

    def text_width(self, text):
        return 8 * len(text)

    def text(self, text, at):
        self.drawn.append((text, at))

    def clear(self):
        pass

    def show(self):
        pass


class FakeButtons:
    """Buttons whose wait_for_press() returns the names of `presses`, one per call."""

    def __init__(self, presses):
        self.presses = list(presses)

    def wait_for_press(self, timeout_ms=None):
        return self.presses.pop(0)


def test_mean_ignores_nan() -> None:
    assert calibration.mean([1.0, float('nan'), 3.0]) == 2.0


def test_mean_of_nothing_is_nan() -> None:
    assert math.isnan(calibration.mean([float('nan')]))
    assert math.isnan(calibration.mean([]))


def test_two_point() -> None:
    gain, offset = calibration.two_point(20.0, 18.0, 30.0, 27.0, min_gap=5)
    assert gain == pytest.approx(0.9)
    assert offset == pytest.approx(0.0)


def test_two_point_refuses_close_points() -> None:
    assert calibration.two_point(20.0, 18.0, 22.0, 20.0, min_gap=5) is None


def test_two_point_refuses_nan() -> None:
    assert calibration.two_point(float('nan'), 18.0, 30.0, 27.0, min_gap=5) is None


def test_center() -> None:
    assert calibration.center(-30.0, 10.0, min_span=25) == -10.0


def test_center_refuses_small_span() -> None:
    assert calibration.center(0.0, 20.0, min_span=25) is None


def test_ask_value_steps_without_drift() -> None:
    buttons = FakeButtons(['B', 'B', 'B', 'MENU'])
    assert calibration.ask_value(FakeScreen(), buttons, 'Thermometre', 23.0, 0.1, 'C', 1) == 23.3


def test_ask_value_goes_down_and_ignores_other_buttons() -> None:
    buttons = FakeButtons(['A', 'UP', 'A', 'MENU'])
    assert calibration.ask_value(FakeScreen(), buttons, 'Sonometre', 70, 1, 'dB', 0) == 68


def test_ask_value_shows_the_value_with_its_decimals() -> None:
    screen = FakeScreen()
    calibration.ask_value(screen, FakeButtons(['B', 'MENU']), 'T', 23.0, 0.1, 'C', 1)
    texts = [text for text, _ in screen.drawn]
    assert '23.1 C' in texts
    assert 'A- B+ MENU ok' in texts


def test_ask_value_lines_fit_the_128_px_screen() -> None:
    # The V1a and V1b screen is 128 px wide, with 8 px characters (FakeScreen).
    screen = FakeScreen()
    calibration.ask_value(screen, FakeButtons(['MENU']), 'Thermometre', 23.0, 0.1, 'C', 1)
    assert all(screen.text_width(text) <= screen.width for text, _ in screen.drawn)


def test_ask_value_shows_whole_numbers_without_decimals() -> None:
    screen = FakeScreen()
    calibration.ask_value(screen, FakeButtons(['MENU']), 'S', 70, 1, 'dB', 0)
    assert '70 dB' in [text for text, _ in screen.drawn]


@pytest.mark.parametrize(
    ('value', 'decimals', 'sign', 'text'),
    [
        (-0.0002, 3, False, '0.000'),
        (-0.0, 3, False, '0.000'),
        (-0.0004, 2, True, '+0.00'),
        (-0.04, 1, True, '+0.0'),
        (-0.0006, 3, False, '-0.001'),
        (1.26, 1, True, '+1.3'),
        (-4.7, 2, False, '-4.70'),
    ],
)
def test_number_never_writes_a_negative_zero(value, decimals, sign, text):
    assert calibration.number(value, decimals, sign) == text
