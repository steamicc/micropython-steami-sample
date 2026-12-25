# SPDX-License-Identifier: GPL-3.0-or-later
"""The computations of the Jacdac demos of the kit B, without the board."""

import ast
import math
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).parents[2] / 'examples/communication'
NAN = float('nan')


def load(example, **given):
    """The functions of an example and its constants made of numbers."""
    path = EXAMPLES / example / 'main.py'
    body = []
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.FunctionDef):
            body.append(node)
        elif isinstance(node, ast.Assign):
            try:
                ast.literal_eval(node.value)
            except ValueError:
                continue
            body.append(node)
    space = dict(vars(math), **given)
    exec(compile(ast.Module(body, []), str(path), 'exec'), space)  # noqa: S102
    return space


@pytest.fixture(scope='module')
def level():
    return load('jacdac-niveau', GRAND=60, BULLE=10)


def test_the_bubble_goes_to_the_highest_side(level):
    place = level['placer']
    assert place(0, 0) == (0, 0)
    dx, dy = place(-0.25, 0)  # left edge down
    assert dx > 0 and dy == 0
    dx, dy = place(0, 0.25)  # bottom edge down
    assert dx == 0 and dy < 0


def test_the_bubble_stays_in_the_dial(level):
    for degrees in range(0, 360, 15):
        angle = math.radians(degrees)
        dx, dy = level['placer'](2 * math.cos(angle), 2 * math.sin(angle))
        assert math.hypot(dx, dy) <= 51


def test_the_slope(level):
    slope = level['inclinaison']
    assert slope(0, 0, -1) == 0
    assert slope(0, 0, 1) == 0  # upside down on the table: still level
    assert slope(-0.5, 0, -math.sqrt(0.75)) == pytest.approx(30)


@pytest.mark.parametrize(
    'running,temperature,expected',
    [
        (False, 25.0, False),
        (False, 25.1, True),
        (True, 24.6, True),  # between the two thresholds: no change
        (False, 24.6, False),
        (True, 24.5, False),
        (True, NAN, False),  # sensor unplugged: the fan stops
    ],
)
def test_the_fan_starts_and_stops(running, temperature, expected):
    assert load('jacdac-ventilation')['decider'](running, temperature, 25) is expected


@pytest.mark.parametrize('temperature,angle', [(10, 180), (25, 90), (40, 0), (-5, 180), (55, 0)])
def test_the_needle(temperature, angle):
    assert load('jacdac-thermometre-aiguille')['angle_pour'](temperature) == angle
