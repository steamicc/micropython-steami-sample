# SPDX-License-Identifier: GPL-3.0-or-later
"""The decisions of the Jacdac automatic watering, without the board."""

import pytest
from test_jacdac_kit_b import NAN, load


@pytest.fixture(scope='module')
def water():
    return load('jacdac-arrosage')


def decide(water, phase, elapsed=0, doses=0, start=0, moisture=20, level=30, press=False):
    return water['decider'](phase, elapsed, doses, start, moisture, level, press)


def test_the_constants(water):
    assert water['DUREE_DOSE'] == 3000
    assert water['DUREE_PAUSE'] == 20000
    assert water['DOSES_MAX'] == 5
    assert water['PROGRES'] == 3
    assert water['SEUIL_DEPART'] == 30


@pytest.mark.parametrize(
    'moisture,level,phase',
    [(29, 30, 'dose'), (30, 30, 'repos'), (31, 30, 'repos'), (0, 0, 'repos'), (99, 100, 'dose')],
)
def test_the_first_dose(water, moisture, level, phase):
    assert decide(water, 'repos', moisture=moisture, level=level)[0] == phase


def test_the_first_dose_remembers_the_moisture(water):
    assert decide(water, 'repos', moisture=21) == ('dose', 1, 21)


@pytest.mark.parametrize('elapsed,phase', [(0, 'dose'), (2999, 'dose'), (3000, 'pause')])
def test_a_dose_lasts_three_seconds(water, elapsed, phase):
    assert decide(water, 'dose', elapsed, 1, 20) == (phase, 1, 20)


def test_a_dose_is_not_cut_by_the_level(water):
    assert decide(water, 'dose', 1000, 1, 20, moisture=50) == ('dose', 1, 20)


@pytest.mark.parametrize('moisture', [10, 50])
def test_the_pause_is_never_shortened(water, moisture):
    assert decide(water, 'pause', 19999, 1, 20, moisture=moisture) == ('pause', 1, 20)


def test_after_the_pause_the_soil_is_wet_enough(water):
    assert decide(water, 'pause', 20000, 5, 20, moisture=30)[:2] == ('repos', 0)


def test_after_the_pause_another_dose(water):
    assert decide(water, 'pause', 20000, 1, 20, moisture=22) == ('dose', 2, 20)


@pytest.mark.parametrize(
    'moisture,expected',
    [
        (22.9, ('alerte', 5, 20)),  # less than 3 points after 5 doses
        (23, ('dose', 1, 23)),  # 3 points: a new series
        (12, ('alerte', 5, 20)),
    ],
)
def test_the_empty_tank(water, moisture, expected):
    assert decide(water, 'pause', 20000, 5, 20, moisture=moisture) == expected


def test_five_doses_then_the_alert(water):
    phase, doses, start, pumped = 'repos', 0, 0, 0
    for _ in range(20):
        elapsed = {'dose': 3000, 'pause': 20000}.get(phase, 0)
        phase, doses, start = decide(water, phase, elapsed, doses, start)
        pumped += phase == 'dose'
    assert (phase, pumped) == ('alerte', 5)


@pytest.mark.parametrize('moisture', [NAN, 5, 80])
def test_the_alert_waits_for_a_press(water, moisture):
    assert decide(water, 'alerte', 10**6, 5, 20, moisture=moisture)[0] == 'alerte'
    assert decide(water, 'alerte', 0, 5, 20, moisture=moisture, press=True)[:2] == ('repos', 0)


def test_a_press_outside_the_alert_changes_nothing(water):
    assert decide(water, 'pause', 100, 2, 20, press=True) == ('pause', 2, 20)


def test_no_sensor_never_waters(water):
    assert decide(water, 'repos', moisture=NAN) == ('repos', 0, 0)
    assert decide(water, 'pause', 10**6, 2, 20, moisture=NAN) == ('pause', 2, 20)


def test_no_sensor_stops_a_dose_and_keeps_the_count(water):
    assert decide(water, 'dose', 100, 3, 20, moisture=NAN) == ('pause', 3, 20)


@pytest.mark.parametrize(
    'level,clicks,expected', [(30, 1, 32), (30, -2, 26), (0, -1, 0), (100, 4, 100), (99, 1, 100)]
)
def test_the_dial(water, level, clicks, expected):
    assert water['regler'](level, clicks) == expected


@pytest.mark.parametrize(
    'phase,moisture,expected',
    [
        ('repos', 0, (0, (0, 0, 255))),
        ('repos', 100, (8, (0, 0, 255))),
        ('repos', 50, (4, (0, 0, 255))),
        ('repos', 30, (2, (0, 0, 255))),  # at the level: blue
        ('repos', 29, (2, (255, 100, 0))),
        ('repos', NAN, (0, (0, 0, 255))),
        ('alerte', 50, (8, (255, 0, 0))),
        ('alerte', NAN, (8, (255, 0, 0))),
    ],
)
def test_the_ring(water, phase, moisture, expected):
    nb, colour = water['image'](phase, moisture, 30)
    assert nb == expected[0]
    if nb:
        assert colour == expected[1]


@pytest.mark.parametrize(
    'mark,position,expected',
    [
        (4, 6, 34),
        (4, 1, 24),
        (0, 10, 50),
        (0, 11, 30),  # too fast for a hand: the module restarted
        (25, 0, 30),
        (-15, 0, 30),
        (None, 7, 30),  # first position known
        (3, NAN, 30),
    ],
)
def test_a_dial_that_restarts_keeps_the_threshold(water, mark, position, expected):
    assert water['suivre'](30, mark, position) == expected
