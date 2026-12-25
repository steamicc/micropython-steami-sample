# SPDX-License-Identifier: GPL-3.0-or-later
"""The computations of the vibrating cane (Jacdac), without the board."""

import pytest
from test_jacdac_kit_b import NAN, load


@pytest.fixture(scope='module')
def cane():
    return load('jacdac-canne')


@pytest.mark.parametrize(
    'distance,expected',
    [
        (NAN, None),  # no sonar: no rhythm, the program warns by sound
        (400, None),
        (150.1, None),
        (150, (900, 40)),
        (85, (530, 70)),
        (20, (160, 100)),
        (19.9, (90, 100)),  # nearly continuous
        (0, (90, 100)),
    ],
)
def test_the_rhythm(cane, distance, expected):
    assert cane['rythme'](distance) == expected


def test_closer_is_never_slower_nor_weaker(cane):
    rhythms = [cane['rythme'](d) for d in range(150, -1, -1)]
    for (interval, strength), (next_interval, next_strength) in zip(rhythms, rhythms[1:]):
        assert next_interval <= interval
        assert next_strength >= strength


def test_the_pulses_leave_a_gap(cane):
    assert cane['IMPULSION'] < cane['rythme'](0)[0]


@pytest.mark.parametrize(
    'shown,distance,expected',
    [
        (None, 101, 100),  # first measure: rounded to 5 cm
        (None, 104, 105),
        (100, 104.9, 100),  # hysteresis: less than 5 cm away, no redraw
        (100, 95.1, 100),
        (100, 105, 105),
        (100, 95, 95),
        (100, 42, 40),
        (100, NAN, None),
        (None, NAN, None),
    ],
)
def test_the_screen_does_not_flicker(cane, shown, distance, expected):
    assert cane['palier'](shown, distance) == expected
