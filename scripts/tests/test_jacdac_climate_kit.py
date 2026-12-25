# SPDX-License-Identifier: GPL-3.0-or-later
"""The computations of the Jacdac demos of the Climate Action Kit, without the board."""

import pytest
from test_jacdac_kit_b import NAN, load


@pytest.fixture(scope='module')
def plant():
    return load('jacdac-plante')


@pytest.mark.parametrize(
    'moisture,dry,wet,expected',
    [
        (37, 0, 100, 37),  # before the setting: the scale of the sensor
        (20, 20, 60, 0),
        (40, 20, 60, 50),
        (60, 20, 60, 100),
        (10, 20, 60, 0),  # drier than the memorised soil
        (80, 20, 60, 100),
        (40, 60, 60, 40),  # impossible settings: the scale of the sensor
        (40, 60, 20, 40),
    ],
)
def test_the_scale_of_the_soil(plant, moisture, dry, wet, expected):
    assert plant['etalonner'](moisture, dry, wet) == expected


@pytest.mark.parametrize(
    'thirsty,level,expected',
    [(False, 30, False), (False, 29, True), (True, 39, True), (True, 40, False)],
)
def test_the_plant_does_not_hesitate(plant, thirsty, level, expected):
    assert plant['a_soif'](thirsty, level) is expected


@pytest.mark.parametrize(
    'distance,expected',
    [(NAN, None), (101, None), (100, 700), (55, 350), (10, 0), (2, 0)],
)
def test_the_beeps_of_the_radar(distance, expected):
    assert load('jacdac-radar')['pause'](distance) == expected


def test_the_record_of_the_sun():
    sun = load('jacdac-chasse-soleil')
    assert sun['nouveau_record'](40, 60) == 60
    assert sun['nouveau_record'](40, 20) == 40
    assert sun['nouveau_record'](40, NAN) == 40  # module unplugged
    good = sun['bonne_direction']
    assert good(60, 57) and good(60, 60)
    assert not good(60, 56)
    assert not good(0, 0)  # in the dark: no direction is better
    assert not good(60, NAN)
