# SPDX-License-Identifier: GPL-3.0-or-later
"""The paddles of jacdac-pong-moities must reach every angle of the round screen."""

import ast
from pathlib import Path

import pytest

MAIN = Path(__file__).parents[2] / 'examples/communication/jacdac-pong-moities/main.py'
CONSTANTS = {'VERT', 'CASES', 'LONGUEUR', 'MARGE'}
FUNCTIONS = {'cases_arc', 'placer'}


@pytest.fixture(scope='module')
def game():
    """The constants and the functions that place the paddles, without the board."""
    body = []
    for node in ast.parse(MAIN.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.FunctionDef) and node.name in FUNCTIONS:
            body.append(node)
        elif isinstance(node, ast.Assign):
            names = {n.id for t in node.targets for n in ast.walk(t) if isinstance(n, ast.Name)}
            if names & CONSTANTS:
                body.append(node)
    space = {}
    exec(compile(ast.Module(body, []), str(MAIN), 'exec'), space)  # noqa: S102
    return space


def middles(game, player):
    """The cells where a paddle can be, for the 256 positions of a slider (99.6 at its end)."""
    return {game['placer'](player, step * 100 / 256) for step in range(256)}


@pytest.mark.parametrize('player,first', ((0, 60), (1, 0)))
def test_a_paddle_reaches_its_whole_half(game, player, first):
    reach = game['LONGUEUR'] / 2 + 1  # as in jouer_balle()
    places = middles(game, player)
    for tenth in range(601):
        angle = first + tenth / 10  # in cells
        assert any(abs(angle - middle) <= reach for middle in places), angle


def test_a_paddle_stays_in_its_half(game):
    half = game['CASES'] // 2
    for player, cells in ((0, range(half + 1, 2 * half)), (1, range(1, half))):
        for middle in middles(game, player):
            assert set(game['cases_arc'](middle)) <= set(cells)
