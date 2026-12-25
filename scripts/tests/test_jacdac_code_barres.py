# SPDX-License-Identifier: GPL-3.0-or-later
"""The computations of the Jacdac barcode reader, without the board."""

import pytest
from test_jacdac_kit_b import NAN, load

N, W = 300, 900  # ms spent on a narrow and on a wide bar, at a steady speed


@pytest.fixture(scope='module')
def reader():
    return load('jacdac-code-barres')


def code(number):
    """The bars of a number: narrow start, 4 bits from the heaviest, even parity, wide end."""
    bits = [number >> shift & 1 for shift in (3, 2, 1, 0)]
    return [W if bit else N for bit in [0, *bits, sum(bits) % 2, 1]]


@pytest.mark.parametrize('number', range(16))
def test_every_number(reader, number):
    assert reader['decoder'](code(number), [N] * 6) == number


@pytest.mark.parametrize('number', range(16))
def test_a_code_read_backwards_is_refused(reader, number):
    assert reader['decoder'](code(number)[::-1], [N] * 6) is None


def test_the_hand_slows_down(reader):
    pace = [1, 1.5, 2, 2.5, 3, 3.5, 4]  # each bar slower than the one before
    bars = [round(d * p) for d, p in zip(code(5), pace)]
    whites = [round(N * (p + 0.25)) for p in pace[:6]]
    assert reader['decoder'](bars, whites) == 5


def test_twice_the_white_is_still_narrow(reader):
    assert reader['decoder']([600] * 6 + [W], [N] * 6) == 0
    assert reader['decoder']([N, 601, 601, N, N, N, W], [N] * 6) == 12


def test_the_neighbouring_whites_are_averaged(reader):
    # the second bar lies between whites of 200 and 400 ms: wide above 600 ms
    assert reader['decoder']([N, 601, 900, N, N, N, W], [200, 400, N, N, N, N]) == 12
    assert reader['decoder']([N, 600, 900, N, N, N, W], [200, 400, N, N, N, N]) is None


def test_the_last_bar_is_compared_to_the_white_before_it(reader):
    assert reader['decoder']([N, N, N, N, N, N, 500], [N, N, N, N, N, 200]) == 0
    assert reader['decoder']([N, N, N, N, N, N, 500], [N] * 6) is None  # a narrow end


def test_wrong_parity(reader):
    assert reader['decoder']([N, W, N, N, N, N, W], [N] * 6) is None


def test_wide_start_bar(reader):
    assert reader['decoder']([W, W, W, N, N, N, W], [N] * 6) is None


@pytest.mark.parametrize('count', [0, 1, 6, 8])
def test_missing_or_extra_bars(reader, count):
    assert reader['decoder']([N] * count, [N] * max(0, count - 1)) is None


@pytest.mark.parametrize(
    'dark,light,expected',
    [
        (False, 100, False),
        (False, 40, False),  # the bound itself does not change anything
        (False, 39.9, True),
        (False, 0, True),
        (True, 0, True),
        (True, 60, True),
        (True, 60.1, False),
        (True, 100, False),
        (False, 50, False),  # between the bounds: as before
        (True, 50, True),
        (False, NAN, False),
        (True, NAN, True),
    ],
)
def test_hysteresis(reader, dark, light, expected):
    assert reader['est_sombre'](dark, light) is expected
