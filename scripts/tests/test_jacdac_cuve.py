# SPDX-License-Identifier: GPL-3.0-or-later
"""The computations of the Jacdac water tank demo, without the board."""

import pytest
from test_jacdac_kit_b import NAN, load


@pytest.fixture(scope='module')
def tank():
    return load('jacdac-cuve')


@pytest.mark.parametrize(
    'values,expected',
    [
        ([50, 50, 50, 50, 50], 50),
        ([50, 52, 300, 51, 49], 51),  # one wild echo
        ([50, 2, 51, 3, 52], 50),  # two waves
        ([10, 20, 30, 40, 50], 30),
    ],
)
def test_the_median_ignores_the_jumps(tank, values, expected):
    before = list(values)
    assert tank['mediane'](values) == expected
    assert values == before  # the window keeps its order


@pytest.mark.parametrize(
    'distance,empty,full,expected',
    [
        (100, 100, 20, 0),
        (20, 100, 20, 100),
        (60, 100, 20, 50),
        (130, 100, 20, 0),  # below the empty setting
        (5, 100, 20, 100),  # above the full setting
        (84, 100, 20, 20),
        (15, 15, 10, 0),  # the smallest gap accepted
        (10, 15, 10, 100),
        (NAN, 100, 20, None),
    ],
)
def test_the_level(tank, distance, empty, full, expected):
    assert tank['niveau'](distance, empty, full) == expected


@pytest.mark.parametrize(
    'empty,full,expected',
    [
        (100, 20, True),
        (25, 20, True),
        (24.9, 20, False),
        (20, 20, False),
        (10, 20, False),
        (NAN, 20, False),
    ],
)
def test_empty_is_farther_than_full(tank, empty, full, expected):
    assert tank['reglage_valide'](empty, full) is expected


@pytest.mark.parametrize(
    'low,level,expected',
    [
        (False, 20, False),
        (False, 19, True),
        (False, 0, True),
        (True, 20, True),
        (True, 25, True),  # back to normal only above 25
        (True, 26, False),
        (False, 25, False),
    ],
)
def test_the_alert_does_not_hesitate(tank, low, level, expected):
    assert tank['est_basse'](low, level) is expected


@pytest.mark.parametrize(
    'level,low,expected',
    [
        (None, False, 0),  # module absent
        (None, True, 0),
        (0, True, 8),  # the whole ring, red
        (23, True, 8),
        (20, False, 2),
        (50, False, 4),
        (100, False, 8),
    ],
)
def test_the_leds_of_the_ring(tank, level, low, expected):
    assert tank['led_allumees'](level, low) == expected
